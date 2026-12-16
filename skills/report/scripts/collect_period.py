#!/usr/bin/env python3
"""dev:report 기간 실적 수집기 (읽기 전용, 표준 라이브러리만).

한 기간의 git 실적을 모은다: 커밋 수(작성자·유형·영역별), 그 기간에 나온 태그와 CHANGELOG 항목,
바뀐 문서(DEV-*), 기간 끝의 미결 수.

기간 지정: --month 2026-08 | --from 2026-07-01 --to 2026-08-31 (to 포함)
종료 코드: 0 정상, 2 사용법 오류.
"""
from __future__ import annotations

import argparse
import calendar
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

SEMVER = re.compile(r"^v?\d+\.\d+\.\d+$")
CONV = re.compile(r"^(\w+)(\([^)]*\))?!?: ")
CL_SPLIT = re.compile(r"^##\s*\[?v?(\d+\.\d+\.\d+)[^\n]*\n", re.M)


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "core.quotepath=off", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip() if r.returncode == 0 else ""


def period(a: argparse.Namespace) -> tuple[str, str]:
    if a.month:
        y, m = map(int, a.month.split("-"))
        return f"{y:04d}-{m:02d}-01", f"{y:04d}-{m:02d}-{calendar.monthrange(y, m)[1]:02d}"
    if a.date_from and a.date_to:
        return a.date_from, a.date_to
    print("기간을 --month 또는 --from/--to 로 지정", file=sys.stderr)
    raise SystemExit(2)


def changelog_sections(repo: Path) -> dict[str, str]:
    cl = next((p for p in (repo / "CHANGELOG.md", repo / "docs" / "CHANGELOG.md") if p.exists()), None)
    if not cl:
        return {}
    text = cl.read_text(encoding="utf-8", errors="replace")
    parts = CL_SPLIT.split(text)
    # parts: [머리, ver1, body1, ver2, body2, ...]
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--month")
    ap.add_argument("--from", dest="date_from")
    ap.add_argument("--to", dest="date_to")
    ap.add_argument("--author", help="이 작성자(이름·메일 일부)만")
    ap.add_argument("--all-branches", action="store_true", help="모든 브랜치 커밋 포함(기본: HEAD에서 닿는 것)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    if not git(repo, "rev-parse", "--git-dir"):
        print(f"git 저장소가 아님: {repo}", file=sys.stderr)
        return 2
    start, end = period(a)
    rng = ["--all"] if a.all_branches else []
    flt = [f"--since={start} 00:00", f"--until={end} 23:59:59", "--no-merges"] + ([f"--author={a.author}"] if a.author else [])

    log = git(repo, "log", *rng, *flt, "--format=%x1e%h%x1f%an%x1f%as%x1f%s", "--name-only")
    commits = []
    for rec in log.split("\x1e"):
        rec = rec.strip()
        if not rec:
            continue
        head, *files = rec.split("\n")
        h, an, d, s = (head.split("\x1f") + ["", "", "", ""])[:4]
        commits.append({"hash": h, "author": an, "date": d, "subject": s, "files": [f for f in files if f.strip()]})

    by_author = Counter(c["author"] for c in commits)
    by_type = Counter((CONV.match(c["subject"]).group(1).lower() if CONV.match(c["subject"]) else "(규칙 없음)") for c in commits)
    areas = Counter()
    for c in commits:
        for top in {f.split("/")[0] for f in c["files"]}:
            areas[top] += 1
    docs_changed = sorted({f for c in commits for f in c["files"] if re.search(r"(^|/)DEV-\d+", f)})

    # 기간 안에 만든 태그
    tags = []
    for line in git(repo, "for-each-ref", "refs/tags", "--format=%(refname:short)\x1f%(creatordate:short)").splitlines():
        t, d = (line.split("\x1f") + [""])[:2]
        if SEMVER.match(t) and start <= d <= end:
            tags.append({"tag": t, "date": d})
    tags.sort(key=lambda x: (x["date"], x["tag"]))
    cl = changelog_sections(repo)
    for t in tags:
        t["changelog"] = cl.get(t["tag"].lstrip("v"))

    res = {
        "repo": repo.name, "from": start, "to": end, "commits": len(commits), "active_days": len({c["date"] for c in commits}),
        "by_author": by_author.most_common(), "by_type": by_type.most_common(), "top_areas": areas.most_common(12),
        "releases": tags, "dev_docs_changed": docs_changed,
        "subjects": [f"{c['date']} {c['subject']} [{c['hash']}]" for c in commits],
    }
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    print(f"# {repo.name} 실적 {start} ~ {end}\n")
    print(f"- 커밋 {len(commits)}개, 작업한 날 {res['active_days']}일, 릴리즈 {len(tags)}개")
    print(f"- 작성자: " + ", ".join(f"{n} {k}" for n, k in res["by_author"]))
    print(f"- 유형: " + ", ".join(f"{n} {k}" for n, k in res["by_type"]))
    print(f"- 많이 바뀐 영역: " + ", ".join(f"{n}({k})" for n, k in res["top_areas"]))
    if docs_changed:
        print(f"- 바뀐 DEV 문서: " + ", ".join(docs_changed))
    if tags:
        print("\n## 릴리즈")
        for t in tags:
            print(f"\n### {t['tag']} ({t['date']})")
            print(t["changelog"] or "(CHANGELOG 항목 없음)")
    print("\n## 커밋 제목")
    for s in res["subjects"]:
        print(f"- {s}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
