#!/usr/bin/env python3
"""dev:map 산출물 검사기 (읽기 전용).

docs_root 아래 .md의 mermaid 블록과 .drawio 파일을 검사한다.
  - mermaid 블록이 비어 있지 않은지, 순서도(flowchart·graph)의 노드 수가 범위 안인지
  - 같은 노드 id에 서로 다른 라벨이 붙지 않았는지
  - 시퀀스 그림(sequenceDiagram)은 참여자가 둘 이상인지. 그 밖의 종류는 비었는지만 본다
  - 라벨의 <small>함수() · 경로[:줄]</small> 에 적은 경로가 저장소에 있는지, 함수 이름이 그 파일에 있는지
  - .drawio: XML 파싱, id 중복, edge source/target 존재

종료 코드: 0 통과, 1 오류 있음, 2 사용법 오류.
"""
from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

FENCE = re.compile(r"```mermaid[^\n]*\n(.*?)```", re.S)
# 노드 정의: id 다음에 여는 괄호류가 오는 형태  A["..."], A(["..."]), A{"..."}, A[("...")]
NODE = re.compile(r'(?<![\w-])([A-Za-z_][\w-]*)\s*(\(\[|\[\(|\(\(|\[\[|\[|\(|\{\{|\{|>)\s*(?:"([^"]*)"|([^"\[\](){}]*))\s*(\]\)|\)\]|\)\)|\]\]|\]|\)|\}\}|\})')
SMALL = re.compile(r"<small>(.*?)</small>", re.S)
KEYWORDS = {"flowchart", "graph", "subgraph", "end", "classDef", "class", "style", "linkStyle", "click", "direction"}
# 시퀀스 그림: 참여자 선언과 화살표 양 끝  A->>B: …, A-->>B: …, A-xB: …, A-)B: …
PARTICIPANT = re.compile(r"^(?:participant|actor)\s+(\S+)")
SEQ_ARROW = re.compile(r"^(.+?)\s*(?:<<)?--?(?:>>|>|x|\))\s*[+-]?\s*(.+?)\s*:")


def diagram_kind(body: str) -> str:
    """첫 줄의 종류: flow(순서도·구조도), sequence(시퀀스 그림), other(그 밖)."""
    for line in body.splitlines():
        s = line.strip()
        if not s or s.startswith("%%"):
            continue
        head = s.split()[0]
        if head in ("flowchart", "graph"):
            return "flow"
        if head == "sequenceDiagram":
            return "sequence"
        return "other"
    return "other"


def sequence_participants(body: str) -> set[str]:
    names: set[str] = set()
    for line in body.splitlines():
        s = line.strip()
        if not s or s.startswith("%%"):
            continue
        m = PARTICIPANT.match(s)
        if m:
            names.add(m.group(1))
            continue
        m = SEQ_ARROW.match(s)
        if m:
            names.update((m.group(1).strip(), m.group(2).strip()))
    return names


def check_mermaid(md: Path, repo: Path, min_nodes: int, max_nodes: int, errors: list[str], warns: list[str]) -> int:
    text = md.read_text(encoding="utf-8", errors="replace")
    count = 0
    for i, m in enumerate(FENCE.finditer(text), 1):
        count += 1
        body = m.group(1)
        where = f"{md}: mermaid #{i}"
        if not body.strip():
            errors.append(f"{where}: 빈 블록")
            continue
        kind = diagram_kind(body)
        if kind == "sequence":
            n = len(sequence_participants(body))
            if n < 2:
                warns.append(f"{where}: 시퀀스 그림의 참여자 {n}개 (2개 이상이어야 주고받는 순서가 보임)")
            continue
        if kind == "other":
            continue
        labels: dict[str, str] = {}
        for line in body.splitlines():
            s = line.strip()
            if not s or s.startswith("%%") or s.split()[0] in KEYWORDS:
                continue
            for nid, _o, qlabel, plabel, _c in NODE.findall(s):
                label = (qlabel or plabel).strip()
                if nid in KEYWORDS:
                    continue
                if nid in labels and label and labels[nid] and labels[nid] != label:
                    errors.append(f"{where}: 노드 id '{nid}'에 라벨이 둘 — '{labels[nid]}' / '{label}'")
                if label or nid not in labels:
                    labels[nid] = label or labels.get(nid, "")
        n = len(labels)
        if n < min_nodes:
            warns.append(f"{where}: 노드 {n}개 (권장 {min_nodes}개 이상)")
        if n > max_nodes:
            warns.append(f"{where}: 노드 {n}개 (권장 {max_nodes}개 이하 — 하위 그림으로 나누기)")
        for label in labels.values():
            for small in SMALL.findall(label):
                check_ref(small, repo, where, errors, warns)
    return count


def check_ref(small: str, repo: Path, where: str, errors: list[str], warns: list[str]) -> None:
    parts = [p.strip() for p in re.split(r"[·•|]", small) if p.strip()]
    func = None
    path = None
    for p in parts:
        if re.fullmatch(r"[\w.]+\(\)", p):
            func = p[:-2].split(".")[-1]
        elif "/" in p or "\\" in p or re.search(r"\.\w{1,6}(:\d+)?$", p):
            path = re.sub(r":\d+(-\d+)?$", "", p).rstrip("/")
    if not path:
        return
    target = (repo / path)
    if not target.exists():
        hits = [h for h in repo.rglob(Path(path).name) if ".git" not in h.parts][:3] if "/" not in path and "\\" not in path else []
        if len(hits) == 1:
            target = hits[0]
        elif hits:
            warns.append(f"{where}: '{path}' 이름이 여러 곳에 있음 — 경로를 더 구체적으로")
            return
        else:
            errors.append(f"{where}: 경로 없음 '{path}'")
            return
    if func and target.is_file():
        src = target.read_text(encoding="utf-8", errors="replace")
        if not re.search(rf"\b{re.escape(func)}\b", src):
            errors.append(f"{where}: '{func}' 가 {path} 에 없음")


def check_drawio(f: Path, errors: list[str]) -> None:
    try:
        root = ET.parse(f).getroot()
    except ET.ParseError as e:
        errors.append(f"{f}: XML 파싱 실패 — {e}")
        return
    cells = root.findall(".//mxCell")
    ids = [c.get("id") for c in cells]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        errors.append(f"{f}: id 중복 {sorted(dup)}")
    vertices = {c.get("id") for c in cells if c.get("vertex") == "1"}
    for c in cells:
        if c.get("edge") == "1":
            for k in ("source", "target"):
                v = c.get(k)
                if v and v not in vertices:
                    errors.append(f"{f}: edge {c.get('id')} 의 {k} '{v}' 없음")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("docs_root")
    ap.add_argument("--repo", default=".", help="코드 경로 검사 기준 (기본: 현재 폴더)")
    ap.add_argument("--min-nodes", type=int, default=3)
    ap.add_argument("--max-nodes", type=int, default=40)
    a = ap.parse_args()
    docs, repo = Path(a.docs_root), Path(a.repo)
    if not docs.is_dir():
        print(f"docs_root 없음: {docs}", file=sys.stderr)
        return 2
    errors: list[str] = []
    warns: list[str] = []
    blocks = sum(check_mermaid(p, repo, a.min_nodes, a.max_nodes, errors, warns) for p in sorted(docs.rglob("*.md")))
    drawios = sorted(docs.rglob("*.drawio"))
    for f in drawios:
        check_drawio(f, errors)
    for w in warns:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    print(f"mermaid 블록 {blocks}개, drawio {len(drawios)}개 — 오류 {len(errors)}, 경고 {len(warns)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
