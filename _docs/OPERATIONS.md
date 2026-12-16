# Operations reference (laptop server, VRAM, env vars)

Facts to look up when needed; rules that always apply are in `CLAUDE.md`. Deploy and infra procedures are in `k8s/README.md`;
the laptop-only decision is ADR-0008.

## Laptop-only production (2026-11-08~, ADR-0008)

- **One laptop (`teagy`) runs everything** — k3s apps (backend, auth, cloudflared pods), docker DB and Redis, lora-server, Ollama,
  reranker, CD runner, image builds, and Arda on-prem (docker compose, controlled by `k8s/ops-agent`). **If the laptop is off, closed or away, the whole site is down**
  (no standby server).
- **Off by default (12-15 user).** Turn on with the desktop shortcut `서버 켜기.cmd`, off with `서버 끄기.cmd` (asks y/N) or the admin "서버 끄기" button.
  Off disables every service so it stays off across reboots; only the ops agent and Tailscale remain. Details: `k8s/ops-agent/README.md`.
  While off, the 03:00 nightly backfill and 04:30 DB backup cannot run, and merged PRs wait for the deploy runner (GitHub fails queued jobs after 24 h).
- Deploy: `./k8s/deploy.sh --external-db [--build]`. It loads `suvisdev/.env` into the Secret `suvisdev-env` every time (fails at once if `.env` is missing)
  and `.env.auth` too when present.
- Production DB and Redis (`suvisdev-db-1`, `suvisdev-redis-1`) come from the untracked `docker-compose.yaml` in the main folder (project `suvisdev`).
  Never use volume-deleting commands like `docker compose down -v`.
- CI/CD: GitHub Actions run backend and frontend checks by changed path. When `backend-ci` passes on a main push, the laptop self-hosted runner
  deploys with `deploy.sh --external-db --build`. Deploy by hand only to change the Secret (`.env`).
- Cluster DNS uses a fixed file (12-15): k3s `resolv-conf: /etc/rancher/k3s/resolv.conf` (WSL DNS and Tailscale DNS, IPv4 only). The laptop's
  `/etc/resolv.conf` is rewritten by WSL/Tailscale and can carry an IPv6 DNS pods cannot reach — see `k8s/README.md` "클러스터 DNS" if external API name lookups fail.
- The old home PC (`DESKTOP-T89E5ID`) is fully shut down. Its DB volume `suvisdev_db_data` and dump `~/backups/suvisdev_20261108_final.dump` are kept.

## VRAM (laptop RTX 4060, 8 GB)

- Resident on the GPU: Ollama `exaone3.5:7.8b` (shared by mova, home AI and news, ADR-0044), `lora-server` (EXAONE-3.5-2.4B, llama.cpp GGUF Q5_K_M,
  `~/llama.cpp` sm_89 build, model path `~/lora_adapters/LATEST_GGUF`) and the mova reranker (`mova-reranker`, bge-reranker-v2-m3 q8_0, about 0.7 GB).
  The reranker fits only because the 7.8B KV cache is 8-bit (`OLLAMA_KV_CACHE_TYPE=q8_0`, 1,024 → 544 MB, ADR-0054). All three: about 7.8 / 8.2 GB (12-15) —
  measure again before putting anything else on the GPU.
- Embeddings therefore use the CPU variant `bge-m3-cpu` (`num_gpu 0`, `OLLAMA_EMBED_MODEL`).
- Training runs on Colab. After retraining, convert with `export_mova_gguf.py`, then `systemctl --user restart lora-server` and check `:8200/health`.
- `nvidia-smi` free numbers are unreliable on WSL2; don't trust them alone.

## Environment variables

- One file: **`suvisdev/.env`** (not `.env.local`); `suvisdev/.env.example` lists most keys (not all — e.g. `MOVA_CHAT_AGENT`, `MOVA_AGENT_MODEL` are read from code only).
  `suvis/` has no `.env`; the frontend uses `BACKEND_URL`, then `NEXT_PUBLIC_API_URL`, then `http://127.0.0.1:8000`. Check drift with `python scripts/check_env_drift.py` (from `suvisdev/`).
- Required: `DATABASE_URL`, `JWT_SECRET`, and for deploy `REDIS_PASSWORD` (letters and digits; `deploy.sh` refuses without it).
  `MOVA_DATABASE_URL` falls back to `DATABASE_URL` in the app, but some eval scripts require it directly.
- External APIs: `GEMINI_API_KEY`, `TMDB_API_KEY`, `KOFIC_API_KEY`, `OPENWEATHERMAP_API_KEY`. OAuth: `{GOOGLE,KAKAO,NAVER}_CLIENT_ID` / `_CLIENT_SECRET` / `_REDIRECT_URI`.
- Feature keys: `PROJECT_REPORT_TOKEN` (project reports, ADR-0053), `RERANKER_URL` / `RERANKER_API_KEY` (mova reranker, key file `~/.config/mova-reranker.keys`).
- **S3 is connected**: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `VISION_S3_BUCKET`. The bucket is **private** (public object URLs return 403);
  display through `Tank.generate_presigned_url()` (default 1 h).
- **`RECOMMENDATION_BACKEND`** (mova recommender, default `lora`): `LORA_SERVER_URL=http://host.docker.internal:8200` — the laptop user service lora-server
  (k3s hostAliases map `host.docker.internal` → `10.42.0.1`). On lora failure it falls back to Gemini automatically. To switch by hand set
  `RECOMMENDATION_BACKEND=gemini` in `.env`, run `./k8s/deploy.sh --external-db` and `kubectl -n suvisdev rollout restart deploy/backend`.
- **`MOVA_CHAT_AGENT`** (default 0): production is 0 (ADR-0010). With 1 a trained judge model (`MOVA_AGENT_MODEL`, default `mova-agent-v9`, Ollama CPU)
  picks tools and answers. See `suvisdev/apps/mova/_docs/MOVA_CHAT_ORCHESTRATOR.md` §8.
- **`MOVA_ORCHESTRATOR_SHADOW_MODEL`**: compares a trained understanding model in the background and logs to
  `suvisdev/datasets/understanding/shadow_log.jsonl`. Empty = off. **Off in production since 10-02** (checked 12-12). Same doc §7.
- **Review sentiment analysis does not run in production** (pods have no GPU, since 10-05 — neither the scheduler nor the review write path), so reviews
  pile up with empty sentiment (266 of 778 on 12-12). Fill them by running `suvisdev/scripts/backfill_review_sentiment_cli.py` by hand when the GPU is free.
