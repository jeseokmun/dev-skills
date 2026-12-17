#!/usr/bin/env python3
"""dev:check 새 파일 쓰기 (이미 있는 파일은 덮어쓰지 않는다, 표준 라이브러리만).

  python put_new.py --dst <만들 파일> --src <내용이 든 파일>
  python put_new.py --dst <만들 파일> < 내용          (표준 입력)

있는지 확인하는 일과 쓰는 일이 한 동작이다. 점검한 뒤에 브랜치가 바뀌어 그 파일이 생겼어도 덮어쓰지 않는다.

출력: CREATED <경로> 또는 EXISTS <경로>.
종료 코드: 0 만들었음, 3 이미 있어서 쓰지 않음, 2 사용법 오류(내용 없음, 원본 없음 등).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dst", required=True, help="만들 파일 경로")
    ap.add_argument("--src", help="내용이 든 파일. 없으면 표준 입력을 읽는다")
    a = ap.parse_args()
    dst = Path(a.dst)
    if a.src:
        src = Path(a.src)
        if not src.is_file():
            print(f"원본 파일이 없음: {src}", file=sys.stderr)
            return 2
        data = src.read_bytes()
    else:
        data = sys.stdin.buffer.read()
    if not data.strip():
        print("내용이 비어 있어 만들지 않음", file=sys.stderr)
        return 2
    if dst.exists() or dst.is_symlink():
        print(f"EXISTS {dst}")
        return 3
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        # "x": 그 사이에 파일이 생겼으면 여기서 실패한다.
        with open(dst, "xb") as f:
            f.write(data)
    except FileExistsError:
        print(f"EXISTS {dst}")
        return 3
    print(f"CREATED {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
