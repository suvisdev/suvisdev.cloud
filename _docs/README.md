# `_docs/` index (shared and infra docs)

This folder holds only **shared, infra and workspace** docs. Stack rules live in each stack's own `_docs/`; the placement table in
[`../CLAUDE.md`](../CLAUDE.md) §4 is the single source.

## Living docs (read often)

| Doc | Content |
|-----|---------|
| [`STATE.md`](STATE.md) | current state and what waits on the user (auto-loaded, overwritten each step) |
| [`SPEC.md`](SPEC.md) | per-app goals and done criteria (auto-loaded) |
| [`OPERATIONS.md`](OPERATIONS.md) | production facts: laptop server, VRAM, env vars |
| [`LESSONS.md`](LESSONS.md) | one line per failure → fix |
| [`decisions/`](decisions/) | ADRs — why a decision was made and what was rejected |

## Records (append-only, Korean)

| Doc | Content |
|-----|---------|
| [`WORK_LOG_MOVA.md`](WORK_LOG_MOVA.md) | mova work log by date |
| [`WORK_LOG_MAINPAGE.md`](WORK_LOG_MAINPAGE.md) | everything not owned by one app (main page, admin, auth, infra) |
| [`INTERVIEW_QUESTIONS.md`](INTERVIEW_QUESTIONS.md) | interview questions from each day's work |

## Plans and references

| Doc | Content |
|-----|---------|
| [`SERVICE_STRUCTURE_PLAN.md`](SERVICE_STRUCTURE_PLAN.md) | hub/spoke direction and order (12-08, decisions in ADR-0036·0053) |
| [`SUVIS_ADMIN_MULTIAGENT_PROGRESS.md`](SUVIS_ADMIN_MULTIAGENT_PROGRESS.md) | long backlog that doesn't fit in STATE |
| [`EXAONE_LOCAL_AI_SETUP.md`](EXAONE_LOCAL_AI_SETUP.md) | local EXAONE/Ollama install and QLoRA training notes (serving moved — see OPERATIONS) |
| [`ARCHITECTURE_BLUEPRINT.md`](ARCHITECTURE_BLUEPRINT.md) | reference template for new projects, based on this repo as of 2026-08 |

Finished plans were deleted on 12-15 (git history keeps them): `NOTEBOOK_ONLY_PLAN.md` (→ ADR-0008), `SUBDOMAIN_MIGRATION_PLAN.md`,
`ARDA_AWS_DEPLOY_GUIDE.md` (Arda now runs on the laptop via `k8s/ops-agent`).

## Elsewhere

| Stack | SSOT | Detailed rules |
|-------|------|----------------|
| Backend (FastAPI, Clean Architecture) | [`suvisdev/CLAUDE.md`](../suvisdev/CLAUDE.md) | `suvisdev/_docs/`, per-app `suvisdev/apps/<app>/_docs/` (mova deep dives and portfolio docs live there) |
| Frontend (Next.js) | [`suvis/CLAUDE.md`](../suvis/CLAUDE.md) | `suvis/_docs/` |
| Path-scoped rules | [`../.claude/rules/`](../.claude/rules/) | applied automatically when matching files are touched |
| Deploy and infra procedures | [`../k8s/README.md`](../k8s/README.md) | `k8s/ops-agent/README.md` (server on/off) |

`.obsidian/` is local Obsidian vault settings.
