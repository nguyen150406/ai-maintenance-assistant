# Contributing

Jira is the single source of truth for work items. GitHub Issues are disabled to avoid tracking the same work in two places.

## Workflow

1. Pick a Jira Task assigned to you (project `AMA`).
2. Branch from the latest `main`:
   ```bash
   git switch main
   git pull --ff-only origin main
   git switch -c feat/AMA-36-error-code-extraction
   ```
3. Commit small, meaningful changes with the Jira key first.
4. Push and open a Pull Request; fill in the PR template.
5. CI must pass and at least one teammate must approve.
6. Squash-merge; the branch is deleted automatically.
7. The Task owner moves the Jira issue to **Done** only when the Definition of Done is met (merge alone is not Done).

## Naming

| Item | Format | Example |
|---|---|---|
| Branch | `<type>/AMA-<n>-<short-kebab-name>` | `feat/AMA-36-error-code-extraction` |
| Commit | `AMA-<n> <type>(<scope>): <summary>` | `AMA-36 feat(ocr): add seven-segment preprocessing` |
| PR title | `AMA-<n> <type>(<scope>): <summary>` | `AMA-36 feat(ocr): implement error code extraction` |

Types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`, `exp` (experiment).
Scopes: `ocr`, `kb`, `retrieval`, `rag`, `agent`, `safety`, `llm`, `api`, `web`, `db`, `data`, `eval`, `infra`, `docs`.

The Jira key must appear in the branch name **and** the PR title so GitHub activity shows up in the Jira issue's Development panel.

## Jira ↔ GitHub automation

The repository is connected to Jira through the *GitHub for Atlassian* app. Jira workflow: **To Do → In Progress → In Review → Done**. Active Jira automation rules (project AMA, enabled 2026-11-25):

| Rule | GitHub event | Jira condition | Jira action |
|---|---|---|---|
| AMA: Branch created → In Progress | Branch created with `AMA-<n>` in its name | Issue is **To Do** | Move to **In Progress** |
| AMA: PR opened → In Review | Pull request opened referencing `AMA-<n>` | Issue is not **Done** and not already **In Review** | Move to **In Review** |
| AMA: PR merged → comment (Done stays manual) | Pull request merged | Issue is not **Done** | Add a comment linking the PR; status unchanged |

The PR-opened rule moves **every** issue key written in the PR title or body, not only the PR's own Task (seen 2026-12-06: a key mentioned in a PR body moved an untouched Task to In Review). Name other Tasks in words, not by key.

Rules only fire for events that happen after they were enabled. Branches created earlier (e.g. the Sprint 0 `docs/AMA-*` branches) need a manual move to In Progress.

Merging does **not** move an issue to Done. The Task owner moves it to **Done** after checking the Definition of Done (integration tests, evaluation results, docs).

## Rules

- Never push directly to `main`.
- Never commit secrets (`.env`, API keys) or copyrighted raw documents (`data/raw/`).
- Contract changes (`contracts/`, `docs/03-api/`) need review from every affected module owner.
- Experiment results must be reproducible from committed configs; never report numbers that cannot be regenerated.
- Significant technical decisions are recorded as ADRs in `docs/adr/` (copy `0000-template.md`).

## CI

`.github/workflows/ci.yml` runs on every pull request, on pushes to `main`, and on pushes to `scratch/**` throwaway branches (CI without opening a PR).

| Job | Checks | Runs when |
|---|---|---|
| `backend (ruff, pytest, pip-audit)` | `ruff check`, `ruff format --check`, `pytest` with `LLM_PROVIDER=mock` and `LLM_CACHE=read_only` (no network, no key), known-vulnerability audit of `backend/uv.lock` | `backend/pyproject.toml` exists |
| `contracts (JSON Schemas, fixtures, OpenAPI)` | `contracts/validate.py` on the fixtures (and on `data/` once it has vocabularies), `contracts/check_openapi.py`, Redocly lint (`.github/redocly.yaml`) | `contracts/validate.py` or `docs/03-api/openapi.yaml` exists |
| `frontend (typecheck, test, build)` | `tsc --noEmit`, `vitest run`, `next build` | `frontend/package.json` exists |
| `secret scan (gitleaks)` | committed secrets in the PR's commits | always |

A job whose code is not on the branch yet is skipped, and GitHub counts a skipped job as passed, so all jobs can be required from the start.

`.github/workflows/data.yml` (AMA-40, AMA-71) runs separately: `data` pytest, KB validation, schemas and benchmark checks when `data/`, `eval/` or `contracts/` change, summed up by the always-on `data gate` job.

Run the same checks locally before pushing:

```bash
cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest
cd frontend && npm ci && npm run typecheck && npm test && npm run build
python contracts/validate.py && python contracts/check_openapi.py docs/03-api/openapi.yaml
```

**Branch protection on `main`** (repository admin, once): Settings → Branches → Add rule for `main` → require a pull request with 1 approval, require status checks `backend (ruff, pytest, pip-audit)`, `contracts (JSON Schemas, fixtures, OpenAPI)`, `frontend (typecheck, test, build)`, `secret scan (gitleaks)`, `data gate`, require branches to be up to date, do not allow bypassing. On a private repository this needs GitHub Pro / Team (free with the GitHub Student Developer Pack).

## Definition of Done

- Acceptance criteria in the Jira Task are met.
- Code or document completed and merged through a reviewed PR.
- Relevant tests pass in CI.
- Related documentation updated.
- Experimental tasks: results reproducible and stored under `eval/results/`.
