# STATE — current state

Loaded every session by CLAUDE.md. **Overwrite at every finished step (PR merge)** — don't accumulate. Finished work leaves this file
(details in `WORK_LOG_<app>.md`, lessons in `LESSONS.md`). Keep it around 30 lines. A PR that changes any non-`.md` file must also change this file (`codex_gate.py`).

Last updated: 2026-12-18

## Waiting on the user
- Sentry autofix (ADR-0056) works end to end (12-16): the fde bot read a real Sentry error and the workflow opened a draft PR (#460, closed
  as a duplicate); the manual test fixed the mova games `exclude` 500 (#459, merged). Bot PRs wait for "Approve and run" before backend-ci.
- 12-15 audit leftovers closed 12-17: anonymous views capped per (IP, movie) 3/24 h; game scores need a server-issued one-use Redis session
  (chosung ≤ questions served, memory time clamped to wall time). Check a real game save after deploy. Rotating the TMDB/KOFIC keys is optional.
- Open questions with no owner yet: offsite backup copy (deferred until there is a second machine, 11-28).

## Open work (Claude)
- Admin cleanup (12-17) done: mock/harvester pages removed; home "확인할 것" card = laptop timers, morning mail, glossary queue,
  other repos' security-check results, per-app unresolved Sentry errors (24 h, `is:unresolved`, `tags[service]`, token `SENTRY_AUTH_TOKEN` org:read in `.env` + Secret;
  kumoniji's own Sentry project counted as one `kumoniji` row since 12-18, same token — Discord alerts/bots for it come later with the mova test);
  failed night jobs go on top of the morning mail. The user checked the real admin screens (12-17); not seen yet: a real mail with a failure.
- mova reranker measured 12-16 (same corpus, off → on): plot MRR@8 0.894 → 0.973, mood P@8 0.562 → 0.641 (12-17, every top-8 cell judged),
  ~0.43 s/question; harnesses 36/36, 18/20. Known chat failures outside RAG scope: "인셉션 봤어 4점" read as
  a question, the generator sometimes skips a correct candidate (10 of 46) — fix with training data, not code.
  Mood-line document expansion tried 12-18 (7.8B wrote a "분위기:" line for all 3,500 movies, re-embedded): mood P@8 0.641 → 0.617,
  plot same, actor 0.405 → 0.351 → not adopted (generic phrases, new word matches like "밤"/"위로"). 61 new cells judged into the mood set. The user
  dropped further mood work (12-18: that kind of RAG is rarely used) — no mood understanding step.
- news video/podcast insights (12-17, user request from 12-09): 12 YouTube channels in group `video`, transcript → 3–5 Korean insight
  lines in `summary_ko`, own box in the morning mail. YouTube blocked the laptop IP after 28 requests at once (12-17) → now 3 per cycle,
  blocked = retry next cycle, description summary after 1 day. The user saw the box with video insights in the mail (12-18).
- news classifier prompt v3 (12-17): gold set sends 9/12 (was 10/12; misses Samsung robot g34, Anthropic safety g35, Gemini agent g36)
  and drops 22/26 unneeded (was 11/26); on 149 held-out 12-16 candidates sends 83 → 63. Few-shot tried 12-18 and rejected: the 7.8B
  copies the last example's label (reordering alone sent 62 → 108 held-out). Prompt stays v3.
  Gold set grown 12-18 to 320 scored rows: all 296 12-16/17 candidates judged by Claude and Codex separately, 282 agree; 14 disagreements
  were settled 12-18. User rule: a big tech's or major lab's new feature on an existing AI product is sent (7 rows relabeled); the other 11
  follow Codex's verdict (user). v3 on all 334 rows: send 101/128, skip 146/168. A v4 prompt line for the feature rule sent 10 more wrong rows → kept v3.
- docs-sync timer: skips (exit 0) when the server is off (`~/.config/ops-agent/server_state`), waits up to 2 min for `claude` during auto-update.
  The prompt now names the only tools it has (Read·Glob·Grep·Edit·Write) so the agent stops trying shell commands (12-14 portfolio failure).
- Code audit leftovers: news 4xx/duplicate digest and dead torch admin routes fixed (12-16). mova prompt fencing (refined query, keywords,
  nickname, past intents) merged 12-17 after the chat harnesses showed no drop (36/36, 19/20 — same as main).
- Admin project metrics: kumoniji reports reach the DB since 12-16 (Cloudflare blocked the Python-urllib User-Agent until kumoniji #161).
  The chart fills days with no row as 0 between the first and last received day. New reporters must send a User-Agent.
- Ollama prompt cache 512 MiB cap holds (max 511.96 MiB in 2,046 log lines since 12-10; chat median 2.45 s, no pre-cap log to compare).
  The 9G service cap was hit only on model reloads, caused by off-pod scripts sending keep_alive 2m → all defaults now -1m (12-17).
  Optional (sudo): server default `OLLAMA_KEEP_ALIVE=-1` so requests without keep_alive stop unloading too.

## Fixed state (change when it changes)
- main ruleset "main 보호" (12-16): PR + 1 approval + code-owner review + last-push approval, admin bypass. Claude merges its own PRs with
  `--admin` (its pushes use the user's account, so the user's approval cannot count); bot PRs (autofix) are approved and merged by the user.
- Sentry error reporting is on since 12-16 (#450): errors only, PII stripped, `service` tag, release baked into the image.
- `BFF_SHARED_SECRET` set in `.env` and Vercel (12-16): rate limit and visitor events use the real client IP only when the BFF secret matches.
- The laptop server stays **off by default** (12-15 user — gaming GPU, boot speed). Turn on only with the desktop shortcut `서버 켜기.cmd`; turn off with
  `서버 끄기.cmd` or the admin button (the admin is down while off). Off survives reboot. Arda lie detection is kept off (ops-agent AI mode `off`, #446).
- One shared Ollama `exaone3.5:7.8b` for mova/home AI/news (ADR-0044), KV cache q8_0 to fit the reranker (ADR-0054).
