# STATE — current state

Loaded every session by CLAUDE.md. **Overwrite at every finished step (PR merge)** — don't accumulate. Finished work leaves this file
(details in `WORK_LOG_<app>.md`, lessons in `LESSONS.md`). Keep it around 30 lines. A PR that changes any non-`.md` file must also change this file (`codex_gate.py`).

Last updated: 2026-12-17

## Waiting on the user
- Sentry autofix (ADR-0056) works end to end (12-16): the fde bot read a real Sentry error and the workflow opened a draft PR (#460, closed
  as a duplicate); the manual test fixed the mova games `exclude` 500 (#459, merged). Bot PRs wait for "Approve and run" before backend-ci.
- news gold set (`suvisdev/apps/news/_docs/digest_gold.jsonl`, `scripts/eval_news_gold.py`, public is fine — no secrets): label the 6 `needs_review`
  rows (37643, 197289, 200877, 209600 drop?; 201491, 202045 send?) and the "알비서" pair (new product = tech or industry?).
- Arda `/health` returns 503 (`llm` fail, Anthropic key 401). Fix is Arda PR #377 (CI green): user merges it, then on the laptop
  `cd ~/projects/arda && git pull && docker compose -f infra/onprem/docker-compose.yml up -d --build api`.
- mova ratings (12-17): user keeps local averages overwriting `movies.rating`. But all 9 ratings ≤ 1 come from the AI `Mova 에디터`
  (user 11) on reviews written from unrelated news, so e.g. 「듄: 파트 2」 shows 0.5. No malicious users. Decide: clear those ratings and/or
  stop the editor rating when articles don't match? Still open from the 12-15 audit: `POST /mova/rankings/views` and game scores trust the client.
  Rotating the TMDB/KOFIC keys is optional (they were in local pod logs only).
- Open questions with no owner yet: offsite backup copy (deferred until there is a second machine, 11-28).

## Open work (Claude)
- mova reranker measured 12-16 (same corpus, off → on): plot MRR@8 0.894 → 0.973, mood P@8 0.562 → 0.641 (12-17, every top-8 cell judged),
  ~0.43 s/question; harnesses 36/36, 18/20. Known chat failures outside RAG scope: "인셉션 봤어 4점" read as
  a question, the generator sometimes skips a correct candidate (10 of 46) — fix with training data, not code.
- news gold set baseline (7.8B, 36 rows): sends the right articles 10/10 but drops only 7–8 of 20 unneeded ones — improve via prompt/training data, re-measure.
- docs-sync timer: skips (exit 0) when the server is off (`~/.config/ops-agent/server_state`), waits up to 2 min for `claude` during auto-update.
  The prompt now names the only tools it has (Read·Glob·Grep·Edit·Write) so the agent stops trying shell commands (12-14 portfolio failure).
- Code audit leftovers: news 4xx/duplicate digest and dead torch admin routes fixed (12-16). mova prompt fencing (refined query, keywords,
  nickname, past intents) is on `fix/mova-prompt-fence` — held until the chat harnesses confirm LoRA v5 quality does not drop.
- Admin project metrics: kumoniji reports reach the DB since 12-16 (Cloudflare blocked the Python-urllib User-Agent until kumoniji #161).
  The chart fills days with no row as 0 between the first and last received day. New reporters must send a User-Agent.
- Ollama prompt cache capped at 512 MiB (`LLAMA_ARG_CACHE_RAM`): not yet measured whether it stops there or how latency changed.

## Fixed state (change when it changes)
- main ruleset "main 보호" (12-16): PR + 1 approval + code-owner review + last-push approval, admin bypass. Claude merges its own PRs with
  `--admin` (its pushes use the user's account, so the user's approval cannot count); bot PRs (autofix) are approved and merged by the user.
- Sentry error reporting is on since 12-16 (#450): errors only, PII stripped, `service` tag, release baked into the image.
- `BFF_SHARED_SECRET` set in `.env` and Vercel (12-16): rate limit and visitor events use the real client IP only when the BFF secret matches.
- The laptop server stays **off by default** (12-15 user — gaming GPU, boot speed). Turn on only with the desktop shortcut `서버 켜기.cmd`; turn off with
  `서버 끄기.cmd` or the admin button (the admin is down while off). Off survives reboot. Arda lie detection is kept off (ops-agent AI mode `off`, #446).
- One shared Ollama `exaone3.5:7.8b` for mova/home AI/news (ADR-0044), KV cache q8_0 to fit the reranker (ADR-0054).
