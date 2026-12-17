# dev-skills

English · [한국어](README.md)

**The DEV series** — Claude Code skills for running development with structure, in any project. They are language- and framework-agnostic: project-specific facts (paths, commands, deployment) are read from each repository's `CLAUDE.md`, `AGENTS.md` and docs, never baked into the skills.

The skills answer in the user's language. Their instructions are written in Korean, which Claude follows regardless of the conversation language.

| Skill | What it does | Ask like |
|---|---|---|
| `dev:help` | Guide to the series; checks the current repo and recommends which skill to use next | "Which dev skill should I use?", `/dev:help` |
| `dev:map` | Reads the code, draws Mermaid architecture and feature-flow diagrams, and fills the DEV-10 overview and DEV-30 architecture docs | "Draw the project architecture", "Show the upload flow" |
| `dev:check` | Audits a repo's baseline (README, AI guide files, doc standard, tags/CHANGELOG, commit convention, CI, tests) as a table, then scaffolds only what you pick | "Check this repo", "Set up a new project" |
| `dev:docs` | Chooses, drafts, updates and lints docs with the [dev-docs-rules](https://github.com/jeseokmun/dev-docs-rules) standard | "Write the requirements spec", "Lint the docs" |
| `dev:release` | Proposes the next SemVer, writes CHANGELOG and release records, and runs pre-tag checks | "Prepare a release", "Write the CHANGELOG" |
| `dev:report` | Collects a period's work from git, CHANGELOG and docs into a monthly/weekly report draft | "Write this month's report" |

## Install

In Claude Code:

```
/plugin marketplace add jeseokmun/dev-skills
/plugin install dev@dev-skills
```

Then call `/dev:map` directly, or just ask in your own words and Claude picks the skill. Not sure where to start? `/dev:help`.

## Requirements

| What | Why | Without it |
|---|---|---|
| git | Every skill reads commits and tags | Does not work |
| Python 3.9+ | The bundled check scripts (standard library only) | Procedures still run, without script checks |
| [dev-docs-rules](https://github.com/jeseokmun/dev-docs-rules) 1.5.0 or later (its tools need Python 3.10+) | Templates and linters for `dev:docs`; doc layout for `dev:map` and `dev:check` | `dev:docs` asks for its location and stops; `dev:map`/`dev:check` fall back to a minimal layout |

The package is located via `DEV_DOCS_RULES` env var → a `dev-docs-rules*` folder in the repo → a path written in `CLAUDE.md` or `AGENTS.md` → a `dev-docs-rules*` folder directly under one of the repo's parent folders (up to three levels up).

## Use the scripts on their own

The check scripts are read-only and work without Claude:

```bash
python skills/check/scripts/check_repo.py <repo>
python skills/map/scripts/check_map.py <docs dir> --repo <repo>
python skills/release/scripts/release_prep.py <repo>
python skills/report/scripts/collect_period.py <repo> --month 2026-11
```

All accept `--json`. Exit codes: `0` ok, `1` problems found (check, map), `2` usage error. Output text is Korean.

One script writes: `skills/check/scripts/put_new.py --dst <new file> --src <content file>` creates a new file and never overwrites an existing one (`EXISTS`, exit code `3`).

## Principles

- **No guessing.** Only facts verified in code, commits or docs; unknowns go to an open-questions table.
- **No overwriting.** Human edits to docs and diagrams are preserved; changes are shown first.
- **Commit, tag and push only when asked.** If pushing a tag triggers a deployment, the skill warns first.
- **Enforce with machines.** Rules people forget (commit format, doc format) are proposed as hooks and CI.

## License

[MIT](LICENSE)
