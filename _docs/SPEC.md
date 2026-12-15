# SPEC — goals and done criteria

Loaded every session by CLAUDE.md. Change it **only when a goal or done criterion changes** (a user decision is the source).
Progress goes in `STATE.md`, past work in `WORK_LOG_<app>.md`. Keep it short (about 5 lines per app).
Projects moved to other repos (kumoniji, gildle, deolmi) keep their goals there — see CLAUDE.md §4.

## Shared
- Free and simple first: no paid APIs or infra, no over-engineering.

## mova (movie recommendation chat, web only, non-commercial)
- Goal: the portfolio topic is RAG — improve retrieval only (indexing, search, augmentation); the rest (orchestrator, lora recommender) gets little attention
  (12-07 user, ADR-0033). Structure: `suvisdev/apps/mova/_docs/MOVA_RAG_ARCHITECTURE.md`.
- Done when: the retrieval eval set (`scripts/eval_movie_retrieval.py` — plot MRR@8, mood P@8) goes up and the chat regression harnesses
  `scripts/eval_chat_queries.py` and `scripts/eval_chat_multiturn.py` do not get worse.

## news (AI news, morning mail)
- Next goal: collect wrong explanations and unneeded articles into a gold set and evaluate against it.
