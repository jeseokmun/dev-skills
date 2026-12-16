---
name: docs
description: "DEV 문서: 개발 문서 표준(dev-docs-rules, DEV-10~DEV-90 유형)으로 문서를 고르고·초안 쓰고·갱신하고·검사한다. '요구사항명세서 써줘', 'DEV-80 만들어줘', '문서 검사', '문서 lint', 'draft를 active로', '어떤 문서를 써야 해' 같은 요청에 쓴다. 구조도·개요(DEV-10·30)는 dev:map이 맡는다."
---

# DEV 문서 (dev:docs)

프로젝트 개발 문서를 **dev-docs-rules** 표준으로 쓰고 지킨다. 규칙은 패키지가 정본이고, 이 스킬은 **어느 레시피를 어떤 순서로 부를지**만 정한다. 패키지 문서의 규칙을 여기에 다시 풀어 쓰지 않는다.

## 0. 패키지 찾기

이 순서로 찾는다: 환경변수 `DEV_DOCS_RULES` → 저장소 안 `dev-docs-rules*` 폴더 → `CLAUDE.md`·`AGENTS.md`에 적힌 경로 → 사용자에게 묻는다.

찾은 패키지를 `{pkg}`라 한다. 처음 쓸 때 다음을 읽는다(전부 짧다).

| 파일 | 왜 |
|---|---|
| `{pkg}/README.md` | 프로필, 템플릿 복사법, 사실의 주인 |
| `{pkg}/_skills/docs-author.md` | 어떤 유형을 쓸지 고르는 순서 |
| 대상 유형의 `{pkg}/_templates/DEV-NN-*.md` | 섹션·표 열·필수(`＊`) 표시 |

패키지를 못 찾으면 멈추고 사용자에게 위치를 묻는다. 아직 없으면 `git clone https://github.com/jeseokmun/dev-docs-rules` 후 환경변수 `DEV_DOCS_RULES`에 그 경로를 두라고 안내한다(사용자 승인 없이 내려받지 않는다). 템플릿 없이 DEV 문서를 지어 쓰지 않는다(형식이 어긋나면 나중에 검사에 걸린다). `DOC-CONFIG.md`가 없으면 `dev:check`를 먼저 권한다.

Python 도구는 `-I` 없이 실행한다(같은 폴더 모듈을 import한다). `{docs_root}`는 `DOC-CONFIG.md`의 `- **docs_root:**` 값.

## 1. 무엇을 쓸지 고르기

`{pkg}/_skills/docs-author.md` 순서를 따른다. 요점만:

- 프로필 필수 문서부터(light: DEV-10·30 / full: +DEV-20·50·90).
- 나머지는 **트리거가 참일 때만**. 34종은 메뉴이지 할당량이 아니다. 파일을 많이 만드는 것은 완성도가 아니다.
- 사용자가 유형을 지정하지 않고 "문서 정리해줘"라고 하면, 빠진 필수 문서와 참인 트리거 목록을 표로 보여 주고 고르게 한다.
- 카탈로그에 없는 `DEV-숫자`는 만들지 않는다. 다건 유형은 항상 폴더(`DEV-90-릴리즈변경기록/DEV-90-v1.2.0.md`).

## 2. 초안

| 유형 | 방법 |
|---|---|
| DEV-10, DEV-30 | `dev:map`으로 넘긴다(코드를 읽어 구조도와 함께 채운다). 사용자가 내용을 직접 불러 주면 `{pkg}/_skills/docs-draft.md`의 CLI로 바로 만든다 |
| 그 밖의 유형 | `_templates/DEV-NN-*.md`의 **복사용 본문만** 가져와 확인된 사실로 채운다. 펜스 바깥 설명·펜스 표시는 넣지 않는다 |

채우는 규칙:
- 근거(코드 경로, 커밋, 설정 파일, 사용자 발언)가 있는 사실만 쓴다. 모르는 칸은 `미결`에 "없는 사실: … 다음 행동: …"으로 남긴다.
- 반복되는 사실(버전, 저장소 주소, 포트 등)은 주인 문서 하나에만 적고 다른 문서는 경로로 인용한다(`{pkg}/_schemas/fact-owners.json`).
- 비밀값(토큰, 비밀번호, 내부 IP의 접근 정보)은 쓰지 않는다. 위치나 이름만.
- 메타 표: 상태 `draft`, `마지막 갱신`은 오늘 날짜(`YYYY-MM-DD`, DOC-CONFIG의 timezone).

## 3. 갱신

- DEV-10·30: `{pkg}/_skills/docs-refresh.md`의 CLI(지정 섹션만 교체, 나머지 보존)
- 그 밖: 바뀐 섹션만 고친다. 사람이 쓴 메모·추가 열은 지우지 않는다. 바뀌는 범위가 크면 먼저 무엇이 바뀔지 보여 주고 묻는다.
- `마지막 갱신` 날짜를 올린다.

## 4. 검사 (보고 전에 반드시)

```bash
python {pkg}/_tools/docs_lint.py "{docs_root}" --package "{pkg}" --summary-only
python {pkg}/_tools/ideal_check_min.py "{docs_root}" --summary-only   # DEV-10·30 보강 힌트(advisory)
```

- lint 실패는 고친 뒤 다시 돌린다. 실패 이유를 숨기거나 `--skip-lint`로 넘기지 않는다.
- lint 통과는 첫째 관문일 뿐이다. 보고에 "형식 통과"라고 쓰고 "완성"이라고 쓰지 않는다.
- 링크가 많으면 `{pkg}/_tools/check_links.py`도 돌린다(사용법은 `{pkg}/_tools/README.md`).

## 5. draft → active

사용자가 올려 달라고 할 때만 한다. 조건(패키지 `docs-author.md` 「둘째 통과」):
- 그 문서의 핵심 미결이 닫혔고
- 적힌 사실을 근거로 확인할 수 있다.

남은 미결을 표로 보여 주고, 사용자가 답할 수 있는 것만 묻는다. 닫히지 않으면 draft로 둔다.

## 6. CI에 걸기 (제안)

저장소 CI에 문서 검사가 없으면(`dev:check`의 「문서 검사 CI」 INFO), docs 경로가 바뀔 때 `docs_lint.py`를 실행하는 작업을 제안한다. 패키지를 CI에서 어떻게 가져올지(서브모듈, 체크아웃, 사본)는 사용자가 정한다.

## 보고

- 만든·고친 문서 목록과 각 상태(draft/active)
- lint·ideal 결과 SUMMARY 줄 그대로
- 남은 미결 상위 3개와 누가 답해야 하는지
- 커밋하지 않았다는 것
