# STATE — current state

Loaded every session by CLAUDE.md. **Overwrite at every finished step (PR merge)** — don't accumulate. Finished work leaves this file
(details in `WORK_LOG_<app>.md`, lessons in `LESSONS.md`). Keep it around 30 lines. A PR that changes any non-`.md` file must also change this file (`codex_gate.py`).

Last updated: 2026-12-16

## Waiting on the user
- **PRs held for prerequisites**, merge order #398 → #409 → #434 (each re-points `down_revision` to the head left by the previous one):
  #398 query traces — merged; run its migration `20261209_0001` (head after it) in the backend pod and reinstall `nightly-backfill.service`
  (8 steps, TimeoutStartSec 8h). Then point #409's `down_revision` at `20261209_0001`. #409 glossary (migration, reinstall backfill unit) and #434 visitor tracking (migration +
  `BFF_SHARED_SECRET` in `.env` and Vercel) still point to `20261212_0001` and are 38+ commits behind — sync after #398 merges.
- news gold set (`feat/news-gold-set`, not committed): 42 rows of titles/summaries/links — OK to keep in the public repo? Label 6 `needs_review` rows
  and the "알비서" pair (new product = tech or industry?).
- mova `origin_country`: only 1 new movie lacks it (6158, box-office path stores JSON `null` from TMDB search; backfill query misses JSON null).
  Fix at the source (fetch details on that path / `none_as_null`) or widen the backfill query?
- Arda `/health` returns 503 (`llm` fail, Anthropic key 401). The Arda-repo PR that drops the llm check is not deployed on the laptop yet (user merges in that repo).
- mova looks questions: add a lead-actor birthplace column (TMDB `place_of_birth`, migration) so "Korean film + looks" stops ranking foreign co-production leads first? (ADR-0055)
- Code audit 12-15 left decisions for the user: local review averages overwrite the TMDB-based `movies.rating` (one 0.5-star review sinks a 20k-vote film);
  public `POST /mova/rankings/views` and game scores trust the client. Rotating the TMDB/KOFIC keys is optional (they were in local pod logs only).
- Open questions with no owner yet: rate-limit counts Vercel IPs (fix method), offsite backup copy (deferred until there is a second machine, 11-28).

## Open work (Claude)
- mova reranker measured 12-16 (same corpus, off → on): plot MRR@8 0.894 → 0.973, mood P@8 0.562 → 0.637, ~0.43 s/question; harnesses 36/36, 18/20.
  4 mood cells (m01, s12, s17 ×2) are unjudged and counted as not relevant — judge them. Known chat failures outside RAG scope: "인셉션 봤어 4점" read as
  a question, the generator sometimes skips a correct candidate (10 of 46) — fix with training data, not code.
- news gold set baseline (7.8B, 36 rows): sends the right articles 10/10 but drops only 7–8 of 20 unneeded ones — improve via prompt/training data, re-measure.
- docs-sync timer: skips (exit 0) when the server is off (`~/.config/ops-agent/server_state`), waits up to 2 min for `claude` during auto-update.
  12-14 portfolio failure (agent's compound Bash command stuck on approval) is not fixed.
- Code audit leftovers: news 4xx/duplicate digest and dead torch admin routes fixed (12-16). mova prompt fencing (refined query, keywords,
  nickname, past intents) is on `fix/mova-prompt-fence` — held until the chat harnesses confirm LoRA v5 quality does not drop.
- Admin project metrics: kumoniji reports reach the DB since 12-16 (Cloudflare blocked the Python-urllib User-Agent until kumoniji #161).
  The chart fills days with no row as 0 between the first and last received day. New reporters must send a User-Agent.
- Ollama prompt cache capped at 512 MiB (`LLAMA_ARG_CACHE_RAM`): not yet measured whether it stops there or how latency changed.

## Fixed state (change when it changes)
- Sentry error reporting is on since 12-16 (#450): errors only, PII stripped, `service` tag, release baked into the image.
- The laptop server stays **off by default** (12-15 user — gaming GPU, boot speed). Turn on only with the desktop shortcut `서버 켜기.cmd`; turn off with
  `서버 끄기.cmd` or the admin button (the admin is down while off). Off survives reboot. Arda lie detection is kept off (ops-agent AI mode `off`, #446).
- One shared Ollama `exaone3.5:7.8b` for mova/home AI/news (ADR-0044), KV cache q8_0 to fit the reranker (ADR-0054).
