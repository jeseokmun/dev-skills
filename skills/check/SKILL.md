---
name: check
description: "DEV 점검: 저장소가 개발 체계의 기본 구성(README·AI 안내 파일·문서 표준 DOC-CONFIG와 필수 DEV 문서·버전 태그와 CHANGELOG·커밋 규칙·CI·테스트)을 갖췄는지 표로 점검하고, 사용자가 고르면 빠진 뼈대를 깐다. '저장소 점검', '표준 맞나 봐줘', '새 프로젝트 세팅', '체계 도입', '뭐가 빠졌어' 같은 요청에 쓴다."
---

# DEV 점검 (dev:check)

저장소 하나를 개발 체계 기준과 대조해 **무엇이 있고 무엇이 빠졌는지** 표로 보여 주고, 사용자가 고른 항목만 뼈대를 만든다. 어느 언어·프로젝트에나 쓴다. 답변은 사용자 언어(기본 한국어).

## 1. 점검 (읽기 전용)

```bash
python "<이 스킬 폴더>/scripts/check_repo.py" <저장소 경로> [--commits 300] [--json]
```

표준 라이브러리만 쓰고 아무것도 고치지 않는다. 항목별 상태는 `OK` / `WARN`(권장) / `MISSING`(필수) / `INFO`.

| 영역 | 보는 것 |
|---|---|
| 기준 | 점검한 순간의 브랜치, 커밋, 커밋 안 된 변경 수. 결과가 어느 시점의 것인지 알려 준다 |
| 기본 | README, LICENSE, .gitignore |
| AI 안내 | `CLAUDE.md`·`AGENTS.md` 등 — 사람·AI가 처음 읽을 명령과 함정 |
| 문서 표준 | `DOC-CONFIG.md`, 문서 헌법과 그 판(예: v1.1), 프로필 필수 문서(light: DEV-10·30 / full: +DEV-20·50·90) |
| 릴리즈 | 태그 SemVer 여부, CHANGELOG, 태그↔CHANGELOG 누락, 릴리즈 규정 문서 중복 |
| 커밋 | 최근 커밋의 Conventional Commits 준수율(80% 미만이면 WARN) |
| CI·훅 | CI 설정, 커밋 훅, 문서 검사 CI |
| 테스트 | 테스트 폴더·프로젝트 존재(얕게 3단계만 훑음) |

스크립트 결과를 그대로 옮기지 말고, 사람이 판단할 것을 덧붙여 보고한다.

- 사내 전용이면 LICENSE WARN은 무시해도 된다고 적는다.
- 숫자(누락 태그, 준수율)는 스크립트 출력 그대로 쓰고 지어내지 않는다.
- 여러 저장소를 점검하면 저장소별 SUMMARY 한 줄씩 모아 비교표를 만든다.

## 2. 우선순위 매기기

MISSING을 이 순서로 제안한다. 앞의 것이 뒤의 것을 쉽게 만든다.

1. **AI 안내 파일** — 이후 모든 작업(사람·AI)이 이 파일을 읽는다
2. **DOC-CONFIG + 문서 헌법** — 문서 자리와 프로필이 정해져야 DEV 문서를 쓸 수 있다
3. **DEV-10·DEV-30** → `dev:map`
4. **CHANGELOG·태그 정리** → `dev:release`
5. **커밋 훅·CI** — 사람이 지키기 어려운 규칙은 기계로 강제한다
6. 그 밖의 DEV 문서 → `dev:docs` (트리거가 참인 것만)

## 3. 뼈대 깔기 (사용자가 고른 것만)

사용자에게 고를 항목을 묻고, 고른 것만 만든다. 기존 파일은 덮어쓰지 않는다. 커밋하지 않는다.

### 쓰기 전에 (덮어쓰기 방지)

점검 결과는 점검한 순간의 브랜치와 작업 트리를 본 것이다. 한 브랜치에서 MISSING이던 파일이 다른 브랜치에는 있을 수 있다.

1. 점검한 뒤에 브랜치를 만들거나 바꿨으면, 뼈대를 깔기 전에 `check_repo.py`를 다시 돌린다. 표의 「점검 기준」 행과 SUMMARY의 `branch`·`head`가 지금 작업하는 브랜치와 같아야 한다. 새 결과로 만들 항목을 다시 정한다.
2. 새 파일은 아래 스크립트로만 만든다. 내용은 스크래치 폴더의 임시 파일에 먼저 쓰고 `--src`로 넘긴다. 그대로 복사할 파일(문서 헌법)은 `--src`에 원본 경로를 준다.

   ```bash
   python "<이 스킬 폴더>/scripts/put_new.py" --dst "<만들 파일>" --src "<내용이 든 파일>"
   ```

   대상이 이미 있으면 쓰지 않고 `EXISTS <경로>`와 종료 코드 3으로 끝난다. 있는지 확인하는 일과 쓰는 일이 한 동작이라, 1번을 놓쳤어도 덮어쓰지 않는다.
3. `EXISTS`가 나오면 그 파일을 읽고, 만들려던 내용과 무엇이 다른지 보고한다. 편집 도구나 셸 리다이렉트(`>`)로 다시 쓰지 않는다. 있는 파일을 고치는 일은 사용자가 그 파일을 지정해 요청했을 때만 한다.

### AI 안내 파일 (`CLAUDE.md`, 여러 AI 도구를 쓰면 `AGENTS.md`도)

코드와 README에서 **확인한 것만** 적는다. 모르는 칸은 `확인 필요`로 둔다.

```markdown
# <제품명>

<한 줄 소개>

## 명령
| 할 일 | 명령 |
|---|---|
| 빌드 | … |
| 테스트 | … |
| 실행 | … |
| 배포 | … (자세한 절차는 DEV-80) |

## 구조
DEV-30 구조명세서 참고: docs/DEV-30-구조명세서.md

## 규칙
- 커밋: Conventional Commits (`feat:`, `fix:` …)
- 릴리즈: CHANGELOG.md가 원본, 태그 `vX.Y.Z`
- 문서: docs/DOC-CONFIG.md 의 표준을 따른다

## 함정
- …
```

두 파일을 다 만들면 한쪽을 정본으로 하고 다른 쪽은 "AGENTS.md를 따른다" 한 줄 + 도구별 차이만 둔다(같은 내용 복붙 금지).

### 문서 표준

dev-docs-rules 패키지를 이 순서로 찾는다: 환경변수 `DEV_DOCS_RULES` → 저장소 안 `dev-docs-rules*` 폴더(이름이 `.`으로 시작하는 폴더와 git이 무시하는 폴더 안은 제외) → `CLAUDE.md`·`AGENTS.md`에 적힌 경로(`@AGENTS.md`처럼 다른 파일을 가져오는 줄은 그 파일을 따라가 읽는다) → 저장소의 위쪽 폴더를 세 단계까지 올라가며 각 폴더 바로 아래의 `dev-docs-rules*` 폴더 → 사용자에게 물어본다. `_tools/docs_lint.py`가 들어 있는 폴더만 패키지로 본다.

- 찾으면: 패키지의 `DEV-CONSTITUTION.md`를 `{docs_root}/DEV-CONSTITUTION.md`로 그대로 복사하고, `_templates/DOC-CONFIG.md`의 **복사용 본문만** `{docs_root}/DOC-CONFIG.md`로 옮긴다.
- 헌법 사본이 이미 있으면 패키지의 것과 내용이 같은지 비교한다. 점검 표의 DEV-CONSTITUTION 행에 사본의 판이 나온다. 패키지보다 옛 판이면 그렇게 보고하고, 바꿀지는 사용자가 정한다. 옛 판 표기(제목의 `＊`·`○`)로 쓴 문서는 새 검사에서 그대로 통과한다.
- 못 찾으면: 아래 최소 DOC-CONFIG만 만들고 "문서 헌법·검사 도구 없음 — https://github.com/jeseokmun/dev-docs-rules 에서 받을 수 있음"을 보고한다.

```markdown
# DOC-CONFIG

- **language:** ko
- **docs_root:** docs
- **required_profile:** light
- **timezone:** Asia/Seoul
- **statuses:** draft, active, deprecated
```

키는 반드시 `- **키:** 값` 줄 형식이다(표·YAML이면 검사 도구가 읽지 못한다). 프로필은 기본 `light`, 외부 납품·장기 운영 제품이면 `full`을 제안한다.

### 커밋 훅 (Conventional Commits)

이미 `.pre-commit-config.yaml`이 있으면 거기에 `commit-msg` 단계 훅을 추가하는 안을 보여 주고, 없으면 `.githooks/commit-msg` 스크립트 + `git config core.hooksPath .githooks` 안내를 낸다. `core.hooksPath` 변경은 사용자의 로컬 설정을 바꾸므로 명령만 보여 주고 실행은 묻는다.

## 4. 다시 점검

뼈대를 깐 뒤 `check_repo.py`를 다시 돌려 전후 SUMMARY를 나란히 보고한다.

## 보고

- 점검 표(또는 여러 저장소 비교표)와 SUMMARY
- 우선순위 3개와 각각 이어 쓸 스킬(`dev:map`·`dev:docs`·`dev:release`)
- 만든 파일 목록(만들었다면), 이미 있어서 쓰지 않은 파일(`EXISTS`), 커밋하지 않았다는 것
- 점검이 보지 못하는 것: 문서 내용의 사실성, CI가 실제로 통과하는지, 테스트가 통과하는지
