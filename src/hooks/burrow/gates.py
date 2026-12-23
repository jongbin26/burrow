"""커밋·PR 시점에 필요한 스킬이 돌았는지 판정하고, 막을 때 실행할 호출을 알려 준다."""
from __future__ import annotations

from commands import COMMIT, PR_BODY, PR_CREATE
from state import Session

REVIEWER = "burrow-reviewer"

_HOW = {
    "dev-index": "Skill(skill: \"dev-index\") — 이번 변경이 한 행동(가르기·새 타입·경계 이동·버그 수정)마다 짚힌 스킬 본문을 열어 diff에 판정",
    "readability-pass": "Skill(skill: \"readability-pass\") — 이번에 건드린 파일마다 책임 한 문장·바뀌는 이유를 판정",
    "pr-slicing": "Skill(skill: \"pr-slicing\") — 이 조각이 PR 문턱을 넘는지, 스택·병렬 중 무엇인지 판정",
    "pr-writing": "Skill(skill: \"pr-writing\") — 원인·하지 않은 선택·확인 못 한 것을 본문에 남기는지 판정",
    REVIEWER: "git diff <base>...HEAD > <scratchpad>/review.diff 를 만든 뒤 Agent(subagent_type: \"burrow-reviewer\", prompt: \"diff: <그 경로>, 사용자와 합의·거부한 설계(사용자 원문 인용): ..., 작성자가 혼자 정한 결정(이유 없이 한 줄씩): ...\") — 끝날 때까지 기다린 뒤 지적을 반영",
}


def _missing_for(session: Session, action: str) -> list[str]:
    fresh = session.done_since_last_edit
    missing = []
    if action in (COMMIT, PR_CREATE) and not session.has("skill", "dev-index"):
        missing.append("dev-index")
    if action in (COMMIT, PR_CREATE) and not fresh("skill", "readability-pass"):
        missing.append("readability-pass")
    if action == PR_CREATE and not session.has("skill", "pr-slicing"):
        missing.append("pr-slicing")
    if action in (PR_CREATE, PR_BODY) and not session.has("skill", "pr-writing"):
        missing.append("pr-writing")
    if action == PR_CREATE and not session.done_since("agent", REVIEWER, "command", PR_CREATE):
        missing.append(REVIEWER)
    return missing


def _message(title: str, missing: list[str]) -> str:
    lines = [f"[burrow] {title}. 아래를 순서대로 실행한 뒤 같은 명령을 다시 실행하라."]
    lines += [f"  {i}. {_HOW[name]}" for i, name in enumerate(missing, 1)]
    lines.append("소스를 다시 고치면 readability-pass 는 다시 필요하다. burrow-reviewer 는 PR마다 한 번이고, 지적 반영은 테스트·타입 검사로 확인한다.")
    lines.append("사용자만 끌 수 있다: 세션을 BURROW_GATES=off 로 띄우는 경우.")
    return "\n".join(lines)


_TITLES = {COMMIT: "커밋 전 점검이 빠졌다", PR_CREATE: "PR 게시 전 점검이 빠졌다", PR_BODY: "PR 본문 수정 전 점검이 빠졌다"}


def check_command(session: Session, actions: set[str]) -> str | None:
    """막아야 하면 차단 문구, 아니면 None."""
    for action in (PR_CREATE, PR_BODY, COMMIT):
        if action in actions:
            missing = _missing_for(session, action)
            if missing:
                return _message(_TITLES[action], missing)
    return None
