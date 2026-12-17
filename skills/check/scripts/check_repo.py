#!/usr/bin/env python3
"""dev:check 저장소 점검기 (읽기 전용, 표준 라이브러리만).

저장소가 개발 체계의 기본 구성을 갖췄는지 항목별로 판정한다.
  점검 기준(브랜치·커밋) / 기본 파일 / AI 안내 / 문서 표준(DOC-CONFIG·프로필 필수 문서) / 릴리즈(태그·CHANGELOG) / 커밋 규칙 / CI·훅 / 테스트

결과는 점검한 순간의 브랜치와 작업 트리를 본 것이다. 브랜치를 바꿨으면 다시 돌린다.

출력: 마크다운 표(기본) 또는 --json.
종료 코드: 0 MISSING 없음, 1 MISSING 있음, 2 사용법 오류(git 저장소 아님 등).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CONVENTIONAL = re.compile(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([^)]*\))?!?: ")
SEMVER_TAG = re.compile(r"^v?\d+\.\d+\.\d+([-+].*)?$")
CL_HEAD = re.compile(r"^##\s*\[?v?(\d+\.\d+\.\d+[^\]\s]*)\]?", re.M)
PROFILE_DOCS = {
    "light": [("DEV-10", "file"), ("DEV-30", "file")],
    "full": [("DEV-10", "file"), ("DEV-30", "file"), ("DEV-20", "file"), ("DEV-50", "dir"), ("DEV-90", "dir")],
}
TEST_MARKERS = ["tests", "test", "__tests__", "spec"]
CONSTITUTION_VERSION = re.compile(r"상태:\s*\*\*v([\d.]+)")


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


def basis(repo: Path) -> dict[str, str]:
    """점검한 순간의 브랜치·커밋·커밋 안 된 변경 수."""
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() or "브랜치 없음"
    head = git(repo, "rev-parse", "--short=12", "HEAD").strip() or "커밋 없음"
    dirty = sum(1 for line in git(repo, "status", "--porcelain").splitlines() if line.strip())
    return {"branch": branch, "head": head, "dirty": str(dirty)}


def first(repo: Path, names: list[str]) -> Path | None:
    for n in names:
        hits = list(repo.glob(n))
        if hits:
            return hits[0]
    return None


def read_config(cfg: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^-\s*\*\*([\w_]+):\*\*\s*(.+?)\s*$", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def find_doc(root: Path, code: str, kind: str) -> Path | None:
    for p in sorted(root.glob(f"{code}-*")):
        if kind == "file" and p.is_file() and p.suffix == ".md":
            return p
        if kind == "dir" and p.is_dir():
            return p
    return None


SKIP_DIRS = {".git", "node_modules", "bin", "obj", "dist", "build", "out", "target", ".venv", "venv", "__pycache__", "packages", ".vs", ".idea"}


def find_test_dirs(repo: Path, max_depth: int = 3, limit: int = 50) -> list[Path]:
    """얕게(기본 3단계) 훑는다. 데이터 폴더가 큰 저장소에서도 빨리 끝나게."""
    found: list[Path] = []
    stack = [(repo, 0)]
    while stack and len(found) < limit:
        d, depth = stack.pop()
        try:
            children = [c for c in d.iterdir() if c.is_dir() and c.name not in SKIP_DIRS and not c.name.startswith(".")]
        except OSError:
            continue
        for c in children:
            n = c.name
            if n.lower() in TEST_MARKERS or n.endswith((".Tests", ".Test", "Tests", ".UnitTests")):
                found.append(c)
            elif depth + 1 < max_depth:
                stack.append((c, depth + 1))
    return found


def run(repo: Path, commits: int) -> list[dict]:
    rows: list[dict] = []

    def add(area: str, item: str, status: str, evidence: str, fix: str = "") -> None:
        rows.append({"area": area, "item": item, "status": status, "evidence": evidence, "fix": fix})

    # 0. 점검 기준
    b = basis(repo)
    add("기준", "점검 기준", "INFO", f"브랜치 {b['branch']}, 커밋 {b['head']}, 커밋 안 된 변경 {b['dirty']}개",
        "브랜치를 바꿨으면 다시 점검")

    # 1. 기본 파일
    readme = first(repo, ["README.md", "README*", "readme*"])
    add("기본", "README", "OK" if readme else "MISSING", readme.name if readme else "없음", "" if readme else "한 줄 소개·실행 방법")
    lic = first(repo, ["LICENSE*", "LICENCE*", "COPYING*"])
    add("기본", "LICENSE", "OK" if lic else "WARN", lic.name if lic else "없음 (사내 전용이면 무시)", "" if lic else "공개 예정이면 추가")
    gi = repo / ".gitignore"
    add("기본", ".gitignore", "OK" if gi.exists() else "MISSING", ".gitignore" if gi.exists() else "없음", "" if gi.exists() else "빌드 산출물 제외")

    # 2. AI 안내
    ai = [n for n in ("CLAUDE.md", "AGENTS.md", ".github/copilot-instructions.md", ".cursorrules") if (repo / n).exists()]
    add("AI 안내", "CLAUDE.md / AGENTS.md", "OK" if ai else "MISSING", ", ".join(ai) or "없음",
        "" if ai else "빌드·테스트·배포 명령과 함정을 적는다 (여러 AI 도구면 AGENTS.md도)")

    # 3. 문서 표준
    cfg = first(repo, ["DOC-CONFIG.md", "docs/DOC-CONFIG.md", "*/DOC-CONFIG.md"])
    if cfg:
        conf = read_config(cfg)
        docs_root = (repo / conf.get("docs_root", str(cfg.parent.relative_to(repo)))).resolve()
        profile = conf.get("required_profile", "light")
        add("문서 표준", "DOC-CONFIG", "OK", f"{cfg.relative_to(repo)} (profile={profile}, docs_root={conf.get('docs_root', '?')})")
    else:
        docs_root = repo / "docs"
        profile = "light"
        add("문서 표준", "DOC-CONFIG", "MISSING", "없음 — light 프로필로 가정", "docs/DOC-CONFIG.md 생성")
    constitution = docs_root / "DEV-CONSTITUTION.md"
    if constitution.exists():
        head_lines = "\n".join(constitution.read_text(encoding="utf-8", errors="replace").splitlines()[:10])
        version = CONSTITUTION_VERSION.search(head_lines)
        add("문서 표준", "DEV-CONSTITUTION", "OK", f"있음 (v{version.group(1)})" if version else "있음 (판 표시 없음)")
    else:
        add("문서 표준", "DEV-CONSTITUTION", "WARN", "없음", "문서 헌법 복사")
    for code, kind in PROFILE_DOCS.get(profile, PROFILE_DOCS["light"]):
        p = find_doc(docs_root, code, kind) if docs_root.exists() else None
        rel = str(p.relative_to(repo)) if p else "없음"
        add("문서 표준", f"{code} ({profile} 필수)", "OK" if p else "MISSING", rel, "" if p else ("dev:map" if code in ("DEV-10", "DEV-30") else "dev:docs"))
    if docs_root.exists():
        others = sorted({m.group(0) for p in docs_root.glob("DEV-*") for m in [re.match(r"DEV-\d+", p.name)] if m})
        add("문서 표준", "작성된 DEV 유형", "INFO", ", ".join(others) or "없음")

    # 4. 릴리즈
    tags = [t for t in git(repo, "tag").split() if t]
    sem = [t for t in tags if SEMVER_TAG.match(t)]
    cl = first(repo, ["CHANGELOG.md", "CHANGELOG*", "docs/CHANGELOG.md"])
    if not tags:
        add("릴리즈", "버전 태그", "WARN", "태그 없음", "첫 릴리즈 때 dev:release")
    else:
        bad = len(tags) - len(sem)
        add("릴리즈", "버전 태그 형식", "OK" if bad == 0 else "WARN", f"{len(tags)}개 중 SemVer 아님 {bad}개")
    if cl:
        vers = {v.lstrip("v") for v in CL_HEAD.findall(cl.read_text(encoding="utf-8", errors="replace"))}
        tagv = {t.lstrip("v") for t in sem}
        miss = sorted(tagv - vers, key=lambda s: [int(x) if x.isdigit() else 0 for x in re.split(r"[.\-+]", s)])
        extra = sorted(vers - tagv)
        add("릴리즈", "CHANGELOG", "OK", f"{cl.name} 버전 {len(vers)}개")
        if sem:
            add("릴리즈", "태그 ↔ CHANGELOG", "OK" if not miss else "WARN",
                f"CHANGELOG에 없는 태그 {len(miss)}개" + (f": {', '.join('v' + m for m in miss[:10])}" + (" …" if len(miss) > 10 else "") if miss else ""),
                "" if not miss else "dev:release로 누락 보충")
            if extra:
                add("릴리즈", "태그 없는 CHANGELOG 버전", "INFO", ", ".join(extra[:10]))
    else:
        add("릴리즈", "CHANGELOG", "MISSING" if sem else "WARN", "없음", "dev:release")
    rules = [p.name for p in repo.glob("*") if p.is_file() and re.search(r"(release|릴리즈|릴리스).*(rule|guide|규정|규칙|가이드)", p.name, re.I)]
    rules += [str(p.relative_to(repo)) for p in repo.glob("*/GUIDE.md") if re.search(r"release", p.parent.name, re.I)]
    if len(rules) > 1:
        add("릴리즈", "릴리즈 규정 문서", "WARN", f"{len(rules)}벌: {', '.join(rules)}", "하나로 합친다")

    # 5. 커밋 규칙
    subj = [s for s in git(repo, "log", f"-{commits}", "--no-merges", "--format=%s").splitlines() if s]
    if subj:
        ok = sum(1 for s in subj if CONVENTIONAL.match(s))
        pct = round(100 * ok / len(subj))
        add("커밋", "Conventional Commits", "OK" if pct >= 80 else "WARN", f"최근 {len(subj)}개 중 {ok}개 ({pct}%)",
            "" if pct >= 80 else "commit-msg 훅으로 강제")

    # 6. CI·훅
    wf = list((repo / ".github" / "workflows").glob("*.y*ml")) if (repo / ".github" / "workflows").exists() else []
    other_ci = [n for n in (".gitlab-ci.yml", "azure-pipelines.yml", "Jenkinsfile", ".circleci") if (repo / n).exists()]
    add("CI·훅", "CI", "OK" if wf or other_ci else "MISSING", f"workflows {len(wf)}개" + (f", {', '.join(other_ci)}" if other_ci else ""),
        "" if wf or other_ci else "빌드·테스트 자동 실행")
    hooks = [n for n in (".pre-commit-config.yaml", ".husky", "lefthook.yml", ".githooks") if (repo / n).exists()]
    add("CI·훅", "커밋 훅", "OK" if hooks else "WARN", ", ".join(hooks) or "없음")
    if wf:
        text = "\n".join(w.read_text(encoding="utf-8", errors="replace") for w in wf)
        lint = bool(re.search(r"docs_lint|dev-docs-rules", text))
        add("CI·훅", "문서 검사 CI", "OK" if lint else "INFO", "있음" if lint else "없음 (문서 표준 도입 후 추가)")

    # 7. 테스트
    test_dirs = find_test_dirs(repo)
    add("테스트", "테스트 코드", "OK" if test_dirs else "MISSING", f"테스트 폴더·프로젝트 {len(test_dirs)}개" + ("+" if len(test_dirs) == 50 else ""))
    return rows


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--commits", type=int, default=300, help="커밋 규칙 판정에 볼 최근 커밋 수")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    if not git(repo, "rev-parse", "--git-dir"):
        print(f"git 저장소가 아님: {repo}", file=sys.stderr)
        return 2
    rows = run(repo, a.commits)
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        print("| 영역 | 항목 | 상태 | 근거 | 할 일 |\n|---|---|---|---|---|")
        for r in rows:
            print(f"| {r['area']} | {r['item']} | {r['status']} | {r['evidence']} | {r['fix']} |")
        c = {k: sum(1 for r in rows if r["status"] == k) for k in ("OK", "WARN", "MISSING", "INFO")}
        b = basis(repo)
        print(f"\nSUMMARY repo={repo.name} branch={b['branch']} head={b['head']} OK={c['OK']} WARN={c['WARN']} MISSING={c['MISSING']} INFO={c['INFO']}")
    return 1 if any(r["status"] == "MISSING" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
