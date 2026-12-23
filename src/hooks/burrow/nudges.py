"""편집 대상·요청 문장에 맞는 스킬을 열라는 문맥을 고른다. 세션당 스킬 하나에 한 번만 주입한다."""
from __future__ import annotations

import os
import re

from branch import is_fix_branch
from paths import is_contract, is_source, is_test
from state import Session

LINE_LIMIT = 200

_WHY = {
    "module-boundaries": "이 코드를 어느 모듈·레이어에 둘지, 의존 방향을 판정한다",
    "abstraction": "새 레이어가 지금 필요한지, 이름이 하는 일을 말하는지 판정한다",
    "type-modeling": "공개 계약의 상태·결과·실패 모양을 판정한다",
    "change-scope": "계약 변경을 additive하게, 되돌릴 수 있게 넣는지 판정한다",
    "design-fidelity": "최신 합의와 거부한 구조가 계약에 남았는지 확인한다",
    "write-test-code": "계약 중심 케이스와 목 수준을 정한다",
    "cohesion": f"{LINE_LIMIT}줄을 넘었다. 바뀌는 이유가 둘 이상인지 판정한다",
    "typescript": "판별 유니온·경계 parse·단언 기준을 본다",
    "react": "상태 위치·리렌더 범위·useEffect 무게를 본다",
    "effect": "실행 경계·에러 채널·Layer 주입을 본다",
    "rxjs": "구독 해제 책임·고차 연산자의 동시성 정책을 본다",
    "root-cause": "버그 수정 브랜치다. 수정안이 원인을 없애는지, 회귀인지 판정한다",
}

_EFFECT = re.compile(r"""from\s+['"]effect(/[^'"]*)?['"]""")
_RXJS = re.compile(r"""from\s+['"]rxjs(/[^'"]*)?['"]""")


def _seen(session: Session, skill: str) -> bool:
    return session.has("skill", skill) or session.has("nudge", skill)


def _candidates_before(session: Session, path: str, written: str, scratchpad: str) -> list[str]:
    skills = []
    if is_contract(path):
        skills += ["type-modeling", "change-scope", "design-fidelity"]
    if not is_source(path, scratchpad):
        return skills
    if is_test(path):
        skills.append("write-test-code")
    elif not os.path.exists(path):
        skills += ["module-boundaries", "abstraction"]
    if re.search(r"\.tsx?$", path):
        skills.append("typescript")
    if path.endswith(".tsx"):
        skills.append("react")
    if _EFFECT.search(written):
        skills.append("effect")
    if _RXJS.search(written):
        skills.append("rxjs")
    if not _seen(session, "root-cause") and is_fix_branch(path):
        skills.append("root-cause")
    return skills


def _line_count(path: str) -> int:
    try:
        with open(path, "rb") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def _render(session: Session, skills: list[str], path: str) -> str | None:
    fresh = [s for s in dict.fromkeys(skills) if not _seen(session, s)]
    if not fresh:
        return None
    for s in fresh:
        session.add("nudge", s)
    lines = [f"[burrow] {os.path.basename(path)} 편집 전에 아래 스킬 본문을 Skill 도구로 열고 판정 질문에 답하라."]
    lines += [f"  - Skill(skill: \"{s}\") — {_WHY[s]}" for s in fresh]
    return "\n".join(lines)


_READ_ONLY_AGENTS = {"burrow-reviewer", "Explore", "web-fetch", "claude-code-guide"}
DELEGATE_NUDGE = "delegate"


def before_delegate(session: Session, subagent_type: str) -> str | None:
    """코드를 맡기는 위임에 완료 조건을 넣었는지 세션당 한 번 묻는다. 읽기 전용 에이전트는 건너뜀"""
    if subagent_type in _READ_ONLY_AGENTS or session.has("nudge", DELEGATE_NUDGE):
        return None
    session.add("nudge", DELEGATE_NUDGE)
    return ("[burrow] 위임 지시문에 '끝'의 조건이 있는지 보고 보낸다: 합의한 설계와 거부한 대안, "
            "명세(디자인 노트·정책 문서)에서 뽑은 체크리스트, 확인 방법(실행할 테스트, UI면 브라우저 확인). "
            "없으면 지시문에 더한다. design-fidelity 1(최신 합의와 거부한 대안을 함께 고정)")


def before_edit(session: Session, path: str, written: str, scratchpad: str = "") -> str | None:
    return _render(session, _candidates_before(session, path, written, scratchpad), path)


def after_edit(session: Session, path: str, scratchpad: str = "") -> str | None:
    if not is_source(path, scratchpad) or session.has("nudge", f"lines:{path}"):
        return None
    if _line_count(path) <= LINE_LIMIT:
        return None
    session.add("nudge", f"lines:{path}")
    if session.has("skill", "cohesion"):
        return f"[burrow] {os.path.basename(path)} 가 {LINE_LIMIT}줄을 넘었다. cohesion 판정 질문으로 다시 가른다."
    return _render(session, ["cohesion"], path)


_BUG_WORDS = re.compile(r"버그|원인|에러|오류|장애|회귀|재현|\b(bug|regression|crash)\b", re.I)


def on_prompt(session: Session, prompt: str) -> str | None:
    """버그 이야기가 나오면 고치기 전에 root-cause 를 열라고 세션당 한 번 알린다"""
    if _seen(session, "root-cause") or not _BUG_WORDS.search(prompt or ""):
        return None
    session.add("nudge", "root-cause")
    return ("[burrow] 버그를 다루는 요청이다. 고치기 전에 Skill(skill: \"root-cause\") 를 열고 "
            "'이전엔 왜 안 났나'로 가설을 반증한다.")
