#!/usr/bin/env python3
"""템플릿에 공통 CSS·JS를 펼쳐 넣어 파일 하나짜리 HTML을 만든다.

사용:
  new.py deck    <출력.html> "제목"
  new.py article <출력.html> "제목"

출력 파일이 이미 있으면 덮어쓰지 않고 exit 2.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INCLUDE = re.compile(r"/\* @include ([\w.-]+) \*/")


def build(mode: str, title: str) -> str:
    html = (ROOT / "templates" / f"{mode}.html").read_text()
    html = INCLUDE.sub(lambda m: (ROOT / "assets" / m.group(1)).read_text().rstrip(), html)
    escaped = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return html.replace("{{title}}", escaped)


def main() -> int:
    if len(sys.argv) != 4 or sys.argv[1] not in ("deck", "article"):
        print(__doc__.strip(), file=sys.stderr)
        return 1
    mode, out, title = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    if out.exists():
        print(f"{out} 이 이미 있음. 덮어쓰지 않음", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(mode, title))
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
