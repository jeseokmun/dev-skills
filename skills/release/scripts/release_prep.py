#!/usr/bin/env python3
"""dev:release 준비 점검기 (읽기 전용, 표준 라이브러리만).

  - 마지막 SemVer 태그와 그 뒤 커밋을 유형별로 묶는다(Conventional Commits, 아니면 한/영 낱말 추정)
  - 다음 버전을 제안한다(BREAKING → MAJOR, feat → MINOR, 나머지 → PATCH; 0.x는 한 단계 낮춤)
  - 태그 ↔ CHANGELOG 누락, 작업 트리 상태, 태그가 배포를 일으키는 CI가 있는지 알린다

종료 코드: 0 정상, 2 사용법 오류.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SEMVER = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
CONV = re.compile(r"^(?P<type>\w+)(\((?P<scope>[^)]*)\))?(?P<bang>!)?: (?P<desc>.+)$")
CL_HEAD = re.compile(r"^##\s*\[?v?(\d+\.\d+\.\d+[^\]\s]*)\]?", re.M)
# 규칙 없는 커밋 제목의 추정용 낱말 (앞에서부터 먼저 맞는 것)
GUESS = [
    ("fix", re.compile(r"\b(fix|bug|hotfix|error)\b|수정|오류|버그|해결|고침|고친다|안\s*되는|안되는", re.I)),
    ("perf", re.compile(r"\b(perf|optimi[sz]e|speed)\b|최적화|성능|속도", re.I)),
    ("docs", re.compile(r"\b(docs?|readme|changelog)\b|문서|가이드", re.I)),
    ("test", re.compile(r"\btests?\b|테스트", re.I)),
    ("feat", re.compile(r"\b(add|feat|feature|support|implement|new)\b|추가|지원|구현|도입|신규", re.I)),
    ("refactor", re.compile(r"\b(refactor|cleanup|rename)\b|정리|분리|리팩", re.I)),
]
SECTION = {"feat": "Added", "fix": "Fixed", "perf": "Performance", "refactor": "Changed", "style": "Changed",
           "docs": "Docs", "test": "Internal", "build": "Internal", "ci": "Internal", "chore": "Internal", "revert": "Changed"}


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip() if r.returncode == 0 else ""


def classify(subject: str, body: str) -> tuple[str, bool, bool]:
    """(유형, breaking 여부, 규칙 준수 여부)"""
    m = CONV.match(subject)
    breaking = "BREAKING CHANGE" in body or "BREAKING-CHANGE" in body
    if m:
        return m.group("type").lower(), breaking or bool(m.group("bang")), True
    for t, rx in GUESS:
        if rx.search(subject):
            return t, breaking, False
    return "chore", breaking, False


def bump(cur: tuple[int, int, int], level: str) -> str:
    ma, mi, pa = cur
    if ma == 0 and level == "major":
        level = "minor"  # 0.x에서는 호환성 변경도 MINOR
    if level == "major":
        return f"{ma + 1}.0.0"
    if level == "minor":
        return f"{ma}.{mi + 1}.0"
    return f"{ma}.{mi}.{pa + 1}"


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--since", help="기준 태그(기본: HEAD에서 닿는 마지막 SemVer 태그)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    if not git(repo, "rev-parse", "--git-dir"):
        print(f"git 저장소가 아님: {repo}", file=sys.stderr)
        return 2

    merged = git(repo, "tag", "--merged", "HEAD").split()
    sem = sorted([t for t in merged if SEMVER.match(t)], key=lambda t: tuple(int(x) for x in SEMVER.match(t).groups()))
    base = a.since or (sem[-1] if sem else None)
    rng = f"{base}..HEAD" if base else "HEAD"
    raw = git(repo, "log", rng, "--no-merges", "--format=%h%x1f%s%x1f%b%x1e")
    commits = []
    for rec in raw.split("\x1e"):
        rec = rec.strip()
        if not rec:
            continue
        h, s, b = (rec.split("\x1f") + ["", ""])[:3]
        t, br, conv = classify(s, b)
        commits.append({"hash": h, "subject": s, "type": t, "breaking": br, "conventional": conv, "section": "Breaking" if br else SECTION.get(t, "Changed")})

    level = "major" if any(c["breaking"] for c in commits) else "minor" if any(c["type"] == "feat" for c in commits) else "patch"
    cur = tuple(int(x) for x in SEMVER.match(base).groups()) if base and SEMVER.match(base) else (0, 0, 0)
    prefix = "v" if (base or "v").startswith("v") else ""
    if cur[0] == 0 and level == "major":
        level = "minor (0.x라 major 대신)"
    nxt = prefix + (bump(cur, level.split()[0]) if base else "0.1.0")

    # CHANGELOG 대조
    cl = next((p for p in (repo / "CHANGELOG.md", repo / "docs" / "CHANGELOG.md") if p.exists()), None)
    missing: list[str] = []
    if cl:
        vers = {v.lstrip("v") for v in CL_HEAD.findall(cl.read_text(encoding="utf-8", errors="replace"))}
        all_sem = [t for t in git(repo, "tag").split() if SEMVER.match(t)]
        missing = sorted({t for t in all_sem if t.lstrip("v") not in vers}, key=lambda t: tuple(int(x) for x in SEMVER.match(t).groups()))

    # 태그가 배포를 일으키는가
    deploy_on_tag = []
    wf = repo / ".github" / "workflows"
    if wf.exists():
        for f in wf.glob("*.y*ml"):
            txt = f.read_text(encoding="utf-8", errors="replace")
            if re.search(r"^\s*tags\s*:", txt, re.M) and re.search(r"deploy|release|publish|배포", txt, re.I):
                deploy_on_tag.append(f.name)

    dirty = git(repo, "status", "--porcelain", "--untracked-files=no")
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    default = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").replace("origin/", "") or "main"
    on_default_line = bool(git(repo, "rev-parse", "--verify", f"origin/{default}")) and subprocess.run(
        ["git", "-C", str(repo), "merge-base", "--is-ancestor", "HEAD", f"origin/{default}"], capture_output=True).returncode == 0

    result = {
        "base_tag": base, "commits": len(commits), "next_version": nxt, "bump": level,
        "conventional_ratio": f"{sum(c['conventional'] for c in commits)}/{len(commits)}",
        "branch": branch, "default_branch": default, "head_in_origin_default": on_default_line,
        "tracked_changes": len(dirty.splitlines()) if dirty else 0,
        "changelog": str(cl.relative_to(repo)) if cl else None, "tags_missing_in_changelog": missing,
        "deploy_on_tag_workflows": deploy_on_tag, "groups": {},
    }
    for c in commits:
        result["groups"].setdefault(c["section"], []).append(c)

    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0
    print(f"기준 태그: {base or '(없음)'}  →  제안 버전: {nxt}  ({level}, 커밋 {len(commits)}개, 규칙 준수 {result['conventional_ratio']})")
    print(f"브랜치: {branch} (기본 {default}, origin/{default}에 포함: {'예' if on_default_line else '아니오'}), 커밋 안 된 추적 파일 변경: {result['tracked_changes']}개")
    if deploy_on_tag:
        print(f"주의: 태그 푸시가 배포를 일으킬 수 있는 워크플로 — {', '.join(deploy_on_tag)}")
    if missing:
        print(f"CHANGELOG에 없는 태그 {len(missing)}개: {', '.join(missing)}")
    order = ["Breaking", "Added", "Changed", "Fixed", "Performance", "Docs", "Internal"]
    for sec in order:
        items = result["groups"].get(sec)
        if not items:
            continue
        print(f"\n### {sec}")
        for c in items:
            mark = "" if c["conventional"] else "  (추정)"
            print(f"- {c['subject']}  [{c['hash']}]{mark}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
