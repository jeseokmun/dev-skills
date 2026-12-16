---
name: map
description: "DEV 지도: 코드를 읽어 프로젝트 구조도·기능 흐름도를 Mermaid로 그리고 DEV-10 개요서·DEV-30 구조명세서에 채운다. '프로젝트 지도', '구조도 그려줘', '전체 구조 정리', 'OO 기능 흐름 보여줘', '어디까지 됐어' 같은 요청에 쓴다. 언어·프레임워크 무관(.NET·JS/TS·Python·Java·Flutter 등)."
---

# DEV 지도 (dev:map)

코드를 읽어 **구조도**와 **기능 흐름도**를 만들고, 그 결과를 프로젝트 문서 표준(dev-docs-rules)의 **DEV-10 개요서**와 **DEV-30 구조명세서**에 넣는다. 별도의 상태 문서를 따로 만들지 않는다. 답변과 문서는 사용자 언어(기본 한국어)로 쓴다.

이 스킬은 어느 프로젝트에서나 쓴다. 본문에 특정 프로젝트의 경로·포트·제품명을 넣지 않는다. 프로젝트별 사실은 그 저장소의 `CLAUDE.md`·`AGENTS.md`·`DOC-CONFIG.md`·기존 DEV 문서에서 읽는다.

## 모드

| 요청 | 모드 | 결과 |
|---|---|---|
| "구조 정리해줘", "프로젝트 지도 뽑아줘" | 전체 | DEV-30 구조도·모듈표·실행 흐름, DEV-10 핵심 기능·실행 |
| "OO 기능 흐름 보여줘" | 기능 | DEV-30 `○ 핵심 실행 흐름` 또는 흐름 문서 1개 |
| 이미 문서가 있는데 다시 요청 | 갱신 | 기준 커밋 이후 바뀐 모듈의 칸만 교체 |
| "어디까지 됐어?" | 전체(읽기 위주) | 문서는 건드리지 않고 답변에 진행 상태 요약. 문서 반영은 물어본 뒤 |

둘 이상이면 전체 → 기능 순서로 한다. 범위가 너무 넓은 기능("전투", "검증")은 한 번만 짧게 묻고, 사용자가 없으면 가장 좁은 핵심 흐름을 고른 뒤 그 선택을 보고에 적는다.

## 1. 문서 자리 정하기

1. `DOC-CONFIG.md`를 찾는다(보통 `docs/DOC-CONFIG.md`). 있으면 `- **docs_root:**`, `- **language:**`, `- **required_profile:**` 줄을 읽는다.
2. 없으면 `docs_root`는 `docs`로 가정하고, 보고에 "DOC-CONFIG 없음 — `dev:check`로 도입 권장"을 적는다. DOC-CONFIG를 이 스킬이 임의로 만들지 않는다.
3. 대상 파일:
   - `{docs_root}/DEV-30-구조명세서.md` — 구조도와 흐름의 주인
   - `{docs_root}/DEV-10-개요서.md` — 한 줄 소개, 핵심 기능, 실행·설치, 시스템 경계
   - 기능 흐름이 30노드를 넘거나 여러 개면 `{docs_root}/DEV-30-구조명세서/flows/<슬러그>.md`로 나누고 DEV-30 `○ 관련 문서`에 링크한다. 슬러그는 영문 소문자·숫자·하이픈.
4. 파일 이름에 날짜·버전을 붙이지 않는다. 같은 문서는 같은 파일을 갱신하고, 이력은 git이 맡는다.

## 2. 재료 모으기 (추측 금지)

### 공통

- `README*`, `CLAUDE.md`, `AGENTS.md`, 기존 `{docs_root}` 문서
- `git log --oneline -30`, `git status --short` (커밋 안 된 변경은 진행 중 후보)
- 테스트 목록. 실행할 수 있으면 실행해 통과/실패 수를 적고, 못 하면 "실행 안 함"
- 코드의 `TODO`·`FIXME`·`NotImplemented`·`throw new NotImplementedException`·`not yet`

### 프로젝트 종류 판별 — 무엇부터 읽나

루트에서 아래 표식 파일을 찾고, 해당 줄의 순서대로 읽는다. 여러 개면 모두(예: .NET 백엔드 + JS 프론트).

| 표식 | 종류 | 읽는 순서 |
|---|---|---|
| `*.sln`, `*.slnx`, `*.csproj` | .NET | sln의 프로젝트 목록 → 각 csproj의 `ProjectReference`(의존 방향) → `Program.cs`/`Startup.cs`(진입점·DI 등록) → Controllers·Endpoints·Pages(Blazor `@page`)·Hosted 서비스 → `*.Tests` 프로젝트 |
| `package.json` | JS/TS | `scripts`·`main`·`workspaces` → 진입점(`src/main.*`, `index.*`, `app/`·`pages/` 라우트) → 상태/스토어 → API 호출부 |
| `pyproject.toml`, `setup.py`, `requirements*.txt` | Python | `[project.scripts]`·`__main__.py` → 패키지 구조 → 라우터(FastAPI/Flask/Django `urls.py`) → `tests/` |
| `pom.xml`, `build.gradle*` | JVM | 모듈 목록 → `@SpringBootApplication`·`main` → `@RestController`·서비스 계층 |
| `go.mod` | Go | `cmd/*/main.go` → `internal/` 패키지 의존 |
| `Cargo.toml` | Rust | workspace members → `main.rs`/`lib.rs` |
| `pubspec.yaml` | Flutter | `lib/main.dart` → 라우팅 → 상태관리 |
| `CMakeLists.txt`, `*.vcxproj` | C/C++ | 타깃 목록 → `main` → 라이브러리 경계 |
| `Dockerfile`, `docker-compose*.yml`, `.github/workflows` | 배포·운영 | 서비스·포트·환경 경계(구조도의 바깥 상자로) |

모듈 수가 많은 저장소(제품·채널이 여럿)는 **최상위 구조도 1장 + 하위 시스템별 구조도**로 나눈다. 한 그림의 노드는 20~40개 안쪽.

## 3. 그리기 — Mermaid가 원본

그림의 원본은 문서 안의 ```` ```mermaid ```` 블록이다(GitHub에서 바로 보이고 diff가 된다). PNG만 남기지 않는다.

### 구조도 (DEV-30 `＊ 구조도 (Mermaid)`)

```mermaid
flowchart LR
  subgraph 진입점
    Web["웹 UI<br/><small>Web/Program.cs</small>"]
    Api["REST API<br/><small>Api/Program.cs</small>"]
  end
  subgraph 핵심
    Core["검증 엔진<br/><small>Core/</small>"]
  end
  Db[("저장소<br/><small>DB/파일</small>")]
  Web --> Api --> Core --> Db
  Plan["미구현: 배치 처리"]:::plan
  Core -.-> Plan
  classDef plan stroke-dasharray:5 5,color:#888
```

### 기능 흐름 (DEV-30 `○ 핵심 실행 흐름` 또는 `flows/<슬러그>.md`)

입력(키·클릭·요청·이벤트) → 처리 함수 → 상태 변화 → 결과(화면·응답·저장) 순서로 코드를 따라가며 함수 이름과 `파일:줄`을 메모한 뒤 그린다. 노드 8~30개.

```mermaid
flowchart TD
  S(["파일 업로드"]) --> A["형식 판별<br/><small>DetectFormat() · Upload.cs:42</small>"]
  A --> Q{"지원 형식인가?"}
  Q -- 예 --> B["검증 실행"]
  Q -- 아니오 --> E(["오류 응답"])
```

### 표기 규칙

| 대상 | 모양 |
|---|---|
| 시작/끝 | `(["…"])` |
| 처리 | `["이름<br/><small>함수() · 파일:줄</small>"]` |
| 판단 | `{"…?"}`, 나가는 선에 `예`/`아니오` |
| 저장·데이터 | `[("…")]` |
| 외부 시스템 | `subgraph 외부` 안에 둔다 |
| 미구현·계획 | `:::plan` (점선·회색). 코드에 없는 단계는 반드시 이것으로 구분 |

- 라벨은 문서 언어로 쓰고, 코드 이름·경로는 `<small>`로 병기한다.
- 노드 id는 영문(`A`, `Core`), 라벨에 `"`를 넣지 않는다. 괄호·콜론이 든 라벨은 반드시 큰따옴표로 감싼다.

### draw.io가 필요할 때 (선택)

사용자가 손으로 배치를 다듬겠다고 하면 같은 그림을 `{docs_root}/DEV-30-구조명세서/drawio/<슬러그>.drawio`(압축 안 한 XML)로도 낸다. 원본은 여전히 Mermaid이고, drawio는 보조 출력이라 DEV-30에 "보조 그림" 링크만 단다. 사용자가 drawio에서 고친 파일은 다시 덮어쓰지 않는다.

## 4. 문서에 쓰기

### dev-docs-rules CLI가 있으면 그것으로

패키지([dev-docs-rules](https://github.com/jeseokmun/dev-docs-rules)) 위치를 이 순서로 찾는다: 환경변수 `DEV_DOCS_RULES` → 저장소 안 `dev-docs-rules*` 폴더 → `CLAUDE.md`에 적힌 경로. 찾으면:

- 새 문서: `python {pkg}/_tools/docs_draft_cli.py --docs-root "{docs_root}" --type DEV-30 --values "{임시 JSON}" --package "{pkg}"`
- 기존 문서 갱신: `python {pkg}/_tools/docs_refresh_cli.py --docs-root "{docs_root}" --type DEV-30 --patch "{임시 JSON}" --package "{pkg}"` — 지정 섹션만 바뀌고 나머지는 보존된다
- 값 키 — DEV-30: `summary`, `modules`, `mermaid`, `deps`, `danger`, `flow`, `data`, `related`, `open` / DEV-10: `one_liner`, `why`, `audience`, `features`, `run`, `boundary`, `success`, `related`, `open`
- 임시 JSON은 스크래치 폴더에 두고 끝나면 지운다. `docs_root`에 JSON을 남기지 않는다.
- Python은 `-I` 없이 실행한다(도구가 같은 폴더 모듈을 import한다).

### CLI가 없으면 직접

DEV-30·DEV-10의 섹션 제목과 표 열을 그대로 쓴다. `＊`는 필수, `○`는 선택.

- DEV-30: `＊ 한 줄 구조 요약` · `＊ 모듈/레이어`(모듈|책임|비고) · `＊ 구조도 (Mermaid)` · `＊ 의존 규칙`(방향|허용?|설명) · `＊ 건드리기 위험 구역`(모듈|이유|경로) · `○ 핵심 실행 흐름`(단계|행위자|행동) · `○ 데이터 위치`(데이터|위치) · `○ 관련 문서` · `미결`(ID|내용)
- DEV-10: `＊ 한 줄 소개` · `＊ 누구를 위한가` · `＊ 핵심 기능` · `＊ 실행·설치`(개발|사용자|환경) · `＊ 시스템 경계`(하지 않는 것|이유) · `미결`
- 맨 위 메타 표: 상태 `draft` · 코드 · 마지막 갱신 `YYYY-MM-DD` · 범위 · 비범위
- 확인하지 못한 사실로 필수 칸을 채우지 않는다. `미결`에 "없는 사실: … 다음 행동: …"으로 남긴다.

### 덮어쓰기 규칙

- 쓰기 전에 기존 파일을 읽는다. 사람이 쓴 메모·직접 다듬은 그림이 있으면 그 섹션은 건드리지 않거나, 무엇이 바뀔지 먼저 묻는다.
- 문서 맨 아래(또는 `미결` 위)에 기준 커밋을 남긴다: `<!-- dev:map base=<커밋 해시 12자리> date=YYYY-MM-DD -->`. 갱신 모드의 출발점이다.
- 커밋은 사용자가 요청할 때만 한다.

## 5. 갱신 모드

1. 문서의 `dev:map base=` 주석에서 기준 커밋을 읽는다. 없으면 전체 모드로 간다.
2. `git diff --stat <base>..HEAD`와 `git status --short`로 바뀐 경로를 모은다.
3. 바뀐 경로가 속한 모듈만 다시 읽어, 해당 행·노드·흐름만 고친다. 새 모듈이 생기거나 의존 방향이 바뀌었으면 구조도 전체를 다시 그린다.
4. 기준 커밋 주석을 HEAD로 올린다.
5. 보고에 "갱신한 섹션 / 그대로 둔 섹션"을 나눠 적는다.

## 6. 진행 상태 표기

모듈표 `비고`와 DEV-10 `핵심 기능`에 상태를 적을 때는 확인 수준을 같이 쓴다.

| 상태 | 근거 |
|---|---|
| 완료 | 코드 + 테스트 통과 또는 빌드 확인 (테스트 이름·커밋을 적는다) |
| 진행 중 | 커밋 안 된 변경, 반쯤 된 코드, `NotImplemented` |
| 계획 | 문서·이슈에만 있고 코드에 없음 → 그림에서는 `:::plan` |
| 막힘 | 실패 테스트, 알려진 버그, 결정 대기 → `미결`에 |

확인 수준: `테스트 통과` · `빌드 확인` · `코드만 있음` · `실행 안 해 봄`. 프로젝트에 완료 기준 문서(예: `DEFINITION_OF_DONE.md`, CLAUDE.md에 적힌 기준)가 있으면 그 기준을 따른다.

## 7. 검증 (보고 전에 반드시)

번들 스크립트로 검사한다:

```bash
python "<이 스킬 폴더>/scripts/check_map.py" "{docs_root}" --repo .
```

- 모든 mermaid 블록이 비어 있지 않은지, 노드 수가 범위 안인지, 같은 id에 다른 라벨이 붙지 않았는지
- 라벨의 `<small>…</small>` 안에 적은 `파일` 경로가 실제로 있는지, `함수()`가 그 파일에 있는지
- `.drawio`가 있으면 XML 파싱, id 중복, edge의 source/target 존재
- dev-docs-rules가 있으면 이어서 `python {pkg}/_tools/docs_lint.py "{docs_root}" --package "{pkg}" --summary-only`

모듈표·기능표의 숫자(모듈 수, 프로젝트 수, 테스트 수)는 코드에서 다시 세어 맞춘다. Mermaid 렌더링(문법 오류)은 가능하면 `npx -y @mermaid-js/mermaid-cli -i 파일 -o out.svg`나 브라우저 미리보기로 확인하고, 못 했으면 못 했다고 적는다.

## 8. 보고

짧게:
- 만든·고친 파일 목록 (갱신 모드면 바꾼 섹션과 그대로 둔 섹션)
- 구조 요약 3~5줄과 진행 상태(완료/진행 중/계획/막힘 개수와 가장 중요한 것)
- 검사 결과(check_map, docs_lint 통과 여부)
- 확인하지 못한 것(실행 안 함, 렌더링 안 함, DOC-CONFIG 없음 등)
- 커밋하지 않았다는 것
