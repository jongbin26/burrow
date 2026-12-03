"""편집 대상이 속한 저장소의 브랜치가 버그 수정 브랜치인지 본다."""
from __future__ import annotations

import os
import re
import subprocess

_FIX = re.compile(r"(^|/)(bug|hot)?fix([/_-]|$)")


def is_fix_branch(path: str) -> bool:
    """git 이 없거나 느리거나 저장소 밖이거나 detached HEAD 면 False"""
    try:
        r = subprocess.run(["git", "-C", os.path.dirname(path) or ".", "symbolic-ref", "--short", "-q", "HEAD"],
                           capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and bool(_FIX.search(r.stdout.strip()))
