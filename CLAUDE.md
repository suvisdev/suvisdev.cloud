# Working rules

Loaded automatically every session. Keep **only rules that always apply** here — past work goes to work logs and ADRs, operational facts
(env vars, infra, VRAM) to [`_docs/OPERATIONS.md`](_docs/OPERATIONS.md), path-specific rules to `.claude/rules/`. Stay under 150 lines.

## Reply language

**Always reply to the user in Korean only.** Do not reply in English or any other language. (Docs and code comments may be English.)

## 1. Karpathy principles (everywhere)

[Karpathy's observation](https://x.com/karpathy/status/2015883857489522876): models push wrong assumptions without checking, over-grow code,
and touch code unrelated to the task. Care comes before speed (obvious typos and one-line fixes use judgment).

- **Think before implementing**: state assumptions, ask when unsure, offer alternatives when there are several readings, suggest a simpler path if one exists. Stop when unclear.
- **Simplicity first**: no unrequested features, abstractions or settings. No handling for scenarios that cannot happen.
- **Precise edits**: don't "improve" adjacent code. Follow existing style. Remove only imports/variables your change made unused.
- **Goal-driven execution**: turn vague instructions into a `[step] → verify: [check]` list.

## 2. Working basics (user instructions, always on)

- **Fix model judgment mistakes with training data, not code rules (11-08).** Details in `.claude/rules/model-training.md`.
- **Real-use errors: root cause first** (`systematic-debugging`). Don't patch the one sentence — show with tests that the whole class is fixed.
- **Claim done only from results you actually ran** (`verification-before-completion`). List what you could not run.
- **Problems outside model judgment (infra, config, data wiring): look at code and config first.** If the user must act, state expected effect, evidence and effort.

## 3. The laptop is the production server (resource safety)

One laptop runs the whole site (k3s apps, DB, Redis, Ollama, lora-server, reranker, CD runner). If it stalls, the site stalls. Details in `_docs/OPERATIONS.md`.

- **Protect memory (12-10, ADR-0045)**: heavy work (build, tests, eval, temp servers, browsers) runs one at a time with a memory cap —
  `systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 <cmd>`, docker `--memory=3g --memory-swap=3g`.
  On exit 137 (cap exceeded) or twice the expected time, stop and report instead of continuing. Leave the frontend production build (`next build`) to CI.
  If the `mem_guard.py` hook blocks, rerun as it says; if it says to stop, kill the heavy job and report to the user.
- **Run experiments through the queue (12-09)**: eval/embedding/reranker/collection jobs longer than a few minutes go through
  `python3 .claude/scripts/exp_queue.py add --res <resource> -- <cmd>`. Same resource runs one at a time; jobs on different resources run together. Names and steps: `.claude/rules/experiment-queue.md`.
- Never run commands that delete the production DB/Redis volumes (`docker compose down -v`, etc.).
- VRAM is nearly full with production models. Train and bulk-generate on Colab; read `_docs/OPERATIONS.md` "VRAM" before using the laptop GPU.

## 4. Repository layout and where docs go

```text
suvisdev/ (repo root)
├── _docs/          shared docs — infra/workspace, state files, work logs, ADRs (decisions/)
├── suvisdev/       backend (FastAPI, Clean Architecture) — CLAUDE.md (SSOT), _docs/, apps/<app>/_docs/
└── suvis/          frontend (Next.js) — CLAUDE.md (SSOT), _docs/
```

- Moved to other repos: kumoniji → `suvisdev/kumoniji` (ADR-0030, work in a `~/projects/kumoniji` session), gildle/deolmi → `suvisdev/gildle`·`deolmi` (ADR-0031).

| Kind of doc | Location |
|-------------|----------|
| Shared, infra, workspace setup | `_docs/` |
| Decision records (ADR): why, and what was rejected | `_docs/decisions/` (format and numbering in its `README.md`) |
| Backend architecture, API, ERD, FastAPI rules | `suvisdev/_docs/` |
| Per-app ERD and domain design | `suvisdev/apps/<app>/_docs/` |
| Frontend screens, components, Next.js rules | `suvis/_docs/` |

Put new docs in the matching folder above, never in the root or an ad-hoc path.

## 5. State files and records (ADR-0021)

@_docs/SPEC.md
@_docs/STATE.md

| File | Content | Update |
|------|---------|--------|
| `_docs/SPEC.md` | per-app goals and done criteria | when goals change (user decision) |
| `_docs/STATE.md` | current state and what waits on the user | **overwrite** at every finished step (~30 lines). **A PR that changes any non-`.md` file must also change this file to merge** (`codex_gate.py`) |
| `_docs/WORK_LOG_<app>.md` | that day's work in detail (template at top, newest date first, extend the day's entry if present) | end of a session with meaningful work |
| `_docs/LESSONS.md` | one line per failure → fix (same incident: update the existing row's status) | sessions that fixed a failure or settled it as open |
| `_docs/INTERVIEW_QUESTIONS.md` | 5–10 interview questions from the day's work (ask "why that way", answers in `<details>`) | with the work log |
| `_docs/decisions/` | hard-to-reverse decisions, rejected alternatives, user-set operating policies | when a decision is made |

- Work logs are per app (ADR-0020): `WORK_LOG_MOVA.md` (mova), `WORK_LOG_MAINPAGE.md` (anything not owned by one app — main page, admin, auth, infra).
  A new app gets `WORK_LOG_<app>.md` on its first day. Touching several apps: write each app's share in its own file. Read-only research sessions skip this.
  Work logs, LESSONS, interview questions and ADRs are written in Korean.
- The auto-loaded copy is the main folder's file, so it can be stale when main moved ahead. Then follow the `origin/main` version as the drift hook says.

## 6. Branches and auto-finish

- `main` is the default and PR target (no `develop`). Keep the main folder (`~/projects/suvisdev`) **on main**; work in a worktree created from `origin/main`.
- **Auto-finish (11-06 user decision).** Work that changed code or config goes all the way to merge without asking about a PR. Excluded: questions/research only, or the user did not want a commit.
  1. Verify for real with `verification-before-completion`. Fix failures.
  2. Update the work log (and ADR if a decision was made), `git add`, then `python3 .claude/scripts/codex_gate.py review` (slow — run in background).
     With no risky-path change it ends with "리뷰할 위험 경로 변경이 없다" → go to step 4. If Codex does not answer (limits etc.), review that change with a subagent,
     fix its findings, then approve with `codex_gate.py approve-fallback` (only for the exact change Codex did not answer; note it in the work log).
  3. Verify each finding in code, fix, review again. Repeat without asking until the gate approves (exit 0). From round 10 only security/bug (`kind` security·bug)
     block; approve when only rare cases remain and note skipped findings in the work log (ADR-0040). **Report only when the change is done.**
  4. Commit, push, `gh pr create`, then `gh pr checks <n> --watch`. If CI fails, fix and restart from step 2.
  5. Merge with `gh pr merge <n> --merge --admin --match-head-commit <SHA>` (never chained with other commands) and report the result briefly.
     `--admin` because the main ruleset needs a review that my pushes (user's account) cannot give (12-16 user); bot PRs (autofix) stay for the user.
- **Hold the merge.** A main merge auto-deploys the backend to production (`backend-deploy` after `backend-ci` passes), so **PRs that need user action first are not merged —
  tell the user**: new env vars (`.env`, Secret), DB migrations, any other manual prerequisite. GitHub auto-merge and branch protection are not used.
- **Codex reviews risky paths only (12-10 user, ADR-0046)** — security/auth/payment, DB migrations/ORM, deploy/infra (`k8s/`, workflows, Dockerfile, `.env.example`),
  hooks/gates (`.claude/scripts`, `githooks`, `settings.json`) and a few more; the exact list is `RISKY_PATHS` in `codex_gate.py`. Everything else merges on verification + CI.
- `codex_gate.py` enforces this as a hook. Unblock a prerequisite PR with `codex_gate.py confirm-prereq <n>` only after the user confirms the prerequisite is done.
- **Commit messages**: Conventional Commits (`feat:`·`fix:`·`docs:`·`refactor:`), subject ≤ 50 chars, **in Korean**. e.g. `feat: 사용자 로그인 기능 추가`.

## 7. Commands and tests

Two stacks share one repo, so **which directory you run in** matters.

```bash
# frontend (suvis/) — pnpm, not npm. No test code; verification is type-check + lint
pnpm dev | pnpm build | pnpm lint | pnpm type-check | pnpm format

# backend (suvisdev/) — the laptop .venv has no pytest/ruff: run tests in the app image, ruff via uvx (CI runs the same checks)
python main.py                               # uvicorn 127.0.0.1:8000, reload
docker run --rm --memory=3g --memory-swap=3g -v "$PWD":/suvisdev -w /suvisdev suvisdev-app:latest \
  sh -c 'PYTHONPATH=/suvisdev:/suvisdev/apps python -m pytest -m "not gpu and not ollama" -q'
uvx ruff@0.16.9 check . && uvx ruff@0.16.9 format --check .
PYTHONPATH="$PWD:$PWD/apps" uvx --from import-linter lint-imports   # clean-architecture dependency rules
alembic upgrade head | alembic history
python scripts/check_env_drift.py            # every .env.example key exists in .env

# infra (root) — details in k8s/README.md, _docs/OPERATIONS.md
./k8s/deploy.sh --external-db [--build]
kubectl -n suvisdev get pods
```

## 8. Harness (`.claude/`)

- When a hook blocks or warns, follow it. If the skill router rejects the first edit/commit, **read the skill and call the same tool again** — otherwise no file is written (12-10).
- Edit skill wiring only in `.claude/skill-routes.json`. Turn off forced pstack session entry with `session hook: off` in `~/.claude/pstack-models.md`.
- Path-scoped rules belong in `.claude/rules/`, not here. `paths:` frontmatter is required; write only conventions measured in this repo.
- Cross-session memory lives only in `~/.claude/projects/-home-suteagy-projects-suvisdev/memory/` (one fact per file). Don't duplicate CLAUDE.md content there.
