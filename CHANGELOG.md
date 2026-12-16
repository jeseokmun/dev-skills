# Changelog

## v0.2.0 (2026-12-16)

### ✨ Added
- `dev:help` — 시리즈 안내표와 상황별 추천표. 저장소에서 부르면 `dev:check` 점검 스크립트로 상태를 읽어 다음에 쓸 스킬 1~3개를 근거와 함께 추천한다.

## v0.1.0 (2026-12-16)

### ✨ Added
- `dev:map` — 코드를 읽어 Mermaid 구조도·기능 흐름도를 그리고 DEV-10 개요서·DEV-30 구조명세서에 채운다. 기준 커밋 이후 바뀐 부분만 고치는 갱신 모드, 그림 검사 스크립트 `check_map.py`.
- `dev:check` — 저장소의 기본 구성(README·AI 안내 파일·문서 표준·태그와 CHANGELOG·커밋 규칙·CI·테스트)을 표로 점검하는 `check_repo.py`와 뼈대 깔기 절차.
- `dev:docs` — dev-docs-rules 표준으로 문서를 고르고·쓰고·갱신하고·검사하는 절차.
- `dev:release` — 다음 SemVer 제안, 커밋 묶음, 태그↔CHANGELOG 누락, 태그가 배포를 일으키는 워크플로를 알리는 `release_prep.py`와 기록·태그 절차.
- `dev:report` — 기간 실적을 모으는 `collect_period.py`와 월간·주간보고 초안 절차.
