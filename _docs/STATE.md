# STATE — current state

Loaded every session by CLAUDE.md. **Overwrite at every finished step (PR merge)** — don't accumulate. Finished work leaves this file
(details in `WORK_LOG_<app>.md`, lessons in `LESSONS.md`). Keep it around 30 lines. A PR that changes any non-`.md` file must also change this file (`codex_gate.py`).

Last updated: 2026-12-16

## Waiting on the user
- **PRs held for prerequisites** (approved, CI green): #434 visitor tracking (migration `20261208_0001` + `BFF_SHARED_SECRET` in `.env` and Vercel),
  #409 mova term glossary (migration `20261210_0001`, then reinstall the nightly-backfill unit), #398 mova query traces (migration).
  Main's head is now `20261215_0001` — set each PR's `down_revision` to the head at merge time (two heads break `alembic upgrade head`).
- Arda `/health` returns 503 (`llm` fail, Anthropic key 401). The Arda-repo PR that drops the llm check is not deployed on the laptop yet (user merges in that repo).
- mova looks questions: add a lead-actor birthplace column (TMDB `place_of_birth`, migration) so "Korean film + looks" stops ranking foreign co-production leads first? (ADR-0055)
- Code audit 12-15 left decisions for the user: local review averages overwrite the TMDB-based `movies.rating` (one 0.5-star review sinks a 20k-vote film);
  public `POST /mova/rankings/views` and game scores trust the client. Rotating the TMDB/KOFIC keys is optional (they were in local pod logs only).
- Open questions with no owner yet: rate-limit counts Vercel IPs (fix method), offsite backup copy (deferred until there is a second machine, 11-28).

## Open work (Claude)
- Sentry (backend errors only, PII stripped): on once `SENTRY_DSN` is in `.env` and the backend is redeployed. Test message sent 12-16
  (event `23708d54…`) — user confirms it in Sentry Issues. `SENTRY_RELEASE` is baked into the image (Dockerfile `ARG GIT_SHA`, `deploy.sh --build`).
- mova: re-measure mood P@8 and latency with the reranker on (#395, merged 12-15). Known chat failures outside RAG scope: "인셉션 봤어 4점" read as a question,
  the generator sometimes skips a correct candidate (10 of 46) — fix with training data, not code.
- mova: new movies arrive with `origin_country` NULL — decide whether the nightly backfill should fill it.
- Home AI: production retrieval eval after project docs (`PORTFOLIO.md`) were indexed is not re-measured (pre-merge Hit@6 0.623).
- news: build a gold set from wrong explanations and unneeded articles (SPEC).
- docs-sync timer: skips (exit 0) when the server is off (`~/.config/ops-agent/server_state`), waits up to 2 min for `claude` during auto-update.
  12-14 portfolio failure (agent's compound Bash command stuck on approval) is not fixed.
- Code audit leftovers (no fix yet, see WORK_LOG_MOVA/MAINPAGE 12-15): news Ollama 4xx treated as bad output, possible duplicate digest mail if the
  Redis ledger write fails after sending, dead admin routes (nlp sentiment, semantic ask) loading torch at startup, mova prompt fields without fences.
- Admin project metrics: kumoniji reports reach the DB since 12-16 (Cloudflare blocked the Python-urllib User-Agent until kumoniji #161).
  The chart fills days with no row as 0 between the first and last received day. New reporters must send a User-Agent.
- Ollama prompt cache capped at 512 MiB (`LLAMA_ARG_CACHE_RAM`): not yet measured whether it stops there or how latency changed.

## Fixed state (change when it changes)
- The laptop server stays **off by default** (12-15 user — gaming GPU, boot speed). Turn on only with the desktop shortcut `서버 켜기.cmd`; turn off with
  `서버 끄기.cmd` or the admin button (the admin is down while off). Off survives reboot. Arda lie detection is kept off (ops-agent AI mode `off`, #446).
- One shared Ollama `exaone3.5:7.8b` for mova/home AI/news (ADR-0044), KV cache q8_0 to fit the reranker (ADR-0054).
