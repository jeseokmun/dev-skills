# dev-skills

[English](README.en.md) · 한국어

**DEV 시리즈** — 어느 프로젝트에서나 쓰는 Claude Code 개발 체계 스킬 묶음입니다. 언어·프레임워크를 가리지 않고, 프로젝트마다 다른 사실(경로·명령·배포 방법)은 스킬이 아니라 각 저장소의 `CLAUDE.md`·`AGENTS.md`·문서에서 읽습니다.

| 스킬 | 하는 일 | 이렇게 부르면 |
|---|---|---|
| `dev:help` | 시리즈 안내, 지금 저장소 상태를 보고 다음에 쓸 스킬 추천 | "dev 스킬 뭐부터 써?", `/dev:help` |
| `dev:map` | 코드를 읽어 Mermaid 구조도·기능 흐름도를 그리고 DEV-10 개요서·DEV-30 구조명세서에 채운다 | "프로젝트 구조도 그려줘", "업로드 기능 흐름 보여줘" |
| `dev:check` | 저장소가 기본 구성(README·AI 안내·문서 표준·태그/CHANGELOG·커밋 규칙·CI·테스트)을 갖췄는지 표로 점검하고, 고른 것만 뼈대를 깐다 | "이 저장소 점검해줘", "새 프로젝트 세팅" |
| `dev:docs` | [dev-docs-rules](https://github.com/jeseokmun/dev-docs-rules) 표준으로 문서를 고르고·쓰고·검사한다 | "요구사항명세서 써줘", "문서 검사" |
| `dev:release` | 다음 버전(SemVer)을 제안하고 CHANGELOG·릴리즈 기록을 쓰고 태그 전에 점검한다 | "릴리즈 준비", "CHANGELOG 써줘" |
| `dev:report` | 한 기간의 실적을 git·CHANGELOG·문서에서 모아 월간·주간보고 초안을 만든다 | "이번 달 월간보고 써줘" |

## 설치

Claude Code에서:

```
/plugin marketplace add jeseokmun/dev-skills
/plugin install dev@dev-skills
```

설치하면 `/dev:map`처럼 직접 부르거나, 위 표의 말로 요청하면 Claude가 알맞은 스킬을 고릅니다. 무엇부터 할지 모르겠으면 `/dev:help`.

## 필요한 것

| 무엇 | 왜 | 없으면 |
|---|---|---|
| git | 모든 스킬이 커밋·태그를 읽음 | 동작 안 함 |
| Python 3.9+ | 각 스킬의 검사 스크립트(표준 라이브러리만 사용) | 스크립트 없이 절차만 따름 — 검사 결과 없음 |
| [dev-docs-rules](https://github.com/jeseokmun/dev-docs-rules) 1.5.0 이상 (도구는 Python 3.10+) | `dev:docs`의 템플릿·검사 도구, `dev:map`·`dev:check`의 문서 양식 | `dev:docs`는 위치를 묻고 멈춤, `dev:map`·`dev:check`는 최소 양식으로 동작 |

dev-docs-rules 위치는 이 순서로 찾습니다: 환경변수 `DEV_DOCS_RULES` → 저장소 안 `dev-docs-rules*` 폴더 → `CLAUDE.md`·`AGENTS.md`에 적힌 경로 → 저장소의 위쪽 폴더(세 단계까지) 바로 아래의 `dev-docs-rules*` 폴더.

```bash
git clone https://github.com/jeseokmun/dev-docs-rules
# 셸 설정에: export DEV_DOCS_RULES=/경로/dev-docs-rules
```

## 스크립트만 따로 쓰기

검사 스크립트는 Claude 없이도 돌릴 수 있습니다(읽기 전용).

```bash
python skills/check/scripts/check_repo.py <저장소>                 # 기본 구성 점검표
python skills/map/scripts/check_map.py <docs 폴더> --repo <저장소>   # 그림 속 함수·경로 존재 확인
python skills/release/scripts/release_prep.py <저장소>               # 다음 버전·커밋 묶음·누락 태그
python skills/report/scripts/collect_period.py <저장소> --month 2026-11   # 기간 실적
```

모두 `--json`을 지원합니다. 종료 코드: `0` 정상, `1` 문제 발견(check·map), `2` 사용법 오류.

쓰는 스크립트는 하나뿐입니다. `skills/check/scripts/put_new.py --dst <만들 파일> --src <내용 파일>`은 새 파일만 만들고, 이미 있는 파일은 쓰지 않습니다(`EXISTS`, 종료 코드 `3`).

## 원칙

- **추측하지 않는다.** 코드·커밋·문서에서 확인한 것만 쓰고, 모르는 것은 `미결`로 남긴다.
- **덮어쓰지 않는다.** 사람이 고친 문서·그림은 보존하고, 바뀔 내용을 먼저 보여 준다.
- **커밋·태그·푸시는 사용자가 요청할 때만.** 태그 푸시가 배포를 일으키는 저장소면 먼저 경고한다.
- **강제는 기계에.** 사람이 지키기 어려운 규칙(커밋 형식, 문서 형식)은 훅·CI로 걸도록 제안한다.

## 라이선스

[MIT](LICENSE)
