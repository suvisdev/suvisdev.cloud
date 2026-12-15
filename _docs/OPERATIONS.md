# 운영 환경 참고 (환경 변수·노트북 배포·VRAM)

루트 `CLAUDE.md`에서 옮긴 운영 세부(2026-12-10, CLAUDE.md 정리). 늘 지킬 규칙은 CLAUDE.md, 여기는 필요할 때 찾아보는 사실이다.
배포 절차는 `k8s/README.md`, 노트북 단독 운영 결정은 ADR-0008·`_docs/NOTEBOOK_ONLY_PLAN.md`.

## 노트북 단독 운영 (2026-11-08~, ADR-0008)

- **노트북 `teagy` 한 대가 전부 맡는다** — k3s 앱(backend·auth·cloudflared 파드) · 도커 DB·Redis · lora-server · Ollama · CD 러너 · 이미지 빌드.
  **노트북이 꺼지거나 덮이거나 집 밖이면 사이트 전체가 꺼진다**(예비 서버 없음).
- 배포: `./k8s/deploy.sh --external-db [--build]`. `suvisdev/.env`를 매번 Secret(`suvisdev-env`)으로 바꿔 넣는다(.env 없으면 즉시 실패).
- 운영 DB·Redis(`suvisdev-db-1`·`suvisdev-redis-1`)는 노트북의 untracked `docker-compose.yaml`(프로젝트 `suvisdev`)이 띄운다.
  `docker compose down -v`처럼 볼륨을 지우는 명령은 쓰지 않는다. 구 `docker-compose.yaml`(저장소)은 2026-09-07 삭제됐다.
- CI/CD(2026-10-01): PR·main push마다 GitHub Actions가 3스택 검사. main에 백엔드가 머지되고 backend-ci가 통과하면 노트북 셀프호스티드 러너가
  `deploy.sh --external-db --build`로 빌드·배포한다. 수동 배포는 Secret(.env)만 바꿀 때.
- 끄기는 어드민 "서버 끄기", 켜기는 노트북 바탕화면 `서버 켜기`(`k8s/ops-agent/server_on.py`).
- 집컴 `DESKTOP-T89E5ID`는 완전히 내렸다(k3s·도커·WSL 자동 시작 해제, 11-08 Postgres 크래시 3회·HDD 복구 지연).
  DB 볼륨 `suvisdev_db_data`와 덤프 `~/backups/suvisdev_20261108_final.dump`는 보존. 다시 쓰려면 WSL을 켜고 `docker start suvisdev-db-1`.
  집컴에서 SSH로 `journalctl`·`systemctl --user status`는 멈춘다(저널 3.4GB) — 원격 timeout 필수.
- Tailscale: 노트북 100.118.78.100, 집컴 100.91.129.31. 구 개인 EC2는 중지 보관(Arda는 별도 `arda-api`).

- **클러스터 DNS는 고정 파일을 쓴다**(12-15): k3s `resolv-conf: /etc/rancher/k3s/resolv.conf`(WSL DNS·Tailscale DNS, IPv4만). 노트북 `/etc/resolv.conf`는
  WSL·Tailscale이 바꿔 쓰고 파드가 못 닿는 IPv6 DNS가 섞인다 — 바깥 API가 가끔 이름 조회로 죽으면 `k8s/README.md` "클러스터 DNS".

## VRAM (노트북 RTX 4060 8GB)

- Ollama `exaone3.5:7.8b`(mova·홈 AI·뉴스 공용, ADR-0044)와 `lora-server`(EXAONE-3.5-2.4B, llama.cpp GGUF Q5_K_M, `~/llama.cpp` sm_89 빌드,
  모델 경로 `~/lora_adapters/LATEST_GGUF`)가 함께 올라가 거의 꽉 찬다(11-08 실측 약 7.9/8.2GB).
- 12-15부터 mova 리랭커(`mova-reranker`, 약 0.7GB)도 GPU에 있다. 자리는 7.8B KV 캐시를 8비트로 줄여 만들었다
  (`OLLAMA_KV_CACHE_TYPE=q8_0`, 1,024 → 544MB, ADR-0054). 셋이 올라가면 약 7.8/8.2GB — GPU를 쓰는 것을 더 올리기 전에 다시 잰다.
- 임베딩은 그래서 CPU 변형 `bge-m3-cpu`(`num_gpu 0`, `OLLAMA_EMBED_MODEL`)다.
- 모델 학습 전 `systemctl --user stop lora-server`, 학습 후 `start` + `:8200/health` 확인. 재학습 후엔 `export_mova_gguf.py`로 GGUF 변환 필수.
- `nvidia-smi`의 free 수치는 WSL2에서 불안정하니 그것만 믿지 말 것.

## 환경 변수

- 파일은 **`suvisdev/.env` 하나**다(`.env.local` 아님). `suvis/`에는 `.env`가 없고, 백엔드 주소는 `NEXT_PUBLIC_API_URL` 미설정 시
  `http://127.0.0.1:8000`으로 폴백한다. `.env.example` 키가 `.env`에 다 있는지: `python scripts/check_env_drift.py`(suvisdev/에서).
- 필수: `DATABASE_URL`, `MOVA_DATABASE_URL`, `JWT_SECRET`
- 외부 API: `GEMINI_API_KEY`, `TMDB_API_KEY`, `KOFIC_API_KEY`, `OPENWEATHERMAP_API_KEY`
- OAuth: `{GOOGLE,KAKAO,NAVER}_CLIENT_ID` / `_CLIENT_SECRET` / `_REDIRECT_URI`
- **S3는 연결돼 있다**(2026-08-10 실측): `AWS_ACCESS_KEY_ID`·`AWS_SECRET_ACCESS_KEY`·`AWS_REGION`·`VISION_S3_BUCKET`.
  버킷은 **비공개**라 객체 공개 URL은 403이다. 표시에는 `Tank.generate_presigned_url()`(기본 1시간)을 쓴다.
- **`RECOMMENDATION_BACKEND`(mova 추천, 기본 `lora`)**: `LORA_SERVER_URL=http://host.docker.internal:8200` — 노트북 유저 서비스 lora-server(GPU, `:8200`)
  (k3s hostAliases가 `host.docker.internal`→`10.42.0.1`). lora 호출 실패 시 Gemini 자동 폴백. 수동 전환은 `.env`에서 `RECOMMENDATION_BACKEND=gemini`로
  바꾸고 `./k8s/deploy.sh --external-db` + `kubectl -n suvisdev rollout restart deploy/backend`.
  확인: `kubectl -n suvisdev exec deploy/backend -- printenv | grep -E 'RECOMMENDATION_BACKEND|LORA_SERVER_URL'`.
- **`MOVA_CHAT_AGENT`(기본 0)**: 운영은 0(ADR-0010). 1이면 학습한 판단 모델(`MOVA_AGENT_MODEL`, 기본 `mova-agent-v9`, Ollama CPU)이 도구를 골라 답한다.
  설명 `suvisdev/apps/mova/_docs/MOVA_CHAT_ORCHESTRATOR.md` §8.
- **`MOVA_ORCHESTRATOR_SHADOW_MODEL`**: 학습한 이해 모델을 응답에 영향 없이 백그라운드로 비교해
  `suvisdev/datasets/understanding/shadow_log.jsonl`에 쌓는다. 비우면 꺼짐. **운영은 10-02부터 꺼져 있다**(값 빈 문자열, 12-12 확인 —
  Ollama에는 `mova-understand-v7`만 있다). 설명 같은 문서 §7.
- **리뷰 감성 분석은 운영에서 안 돈다**(GPU 없는 파드, 10-05부터 — 스케줄러·리뷰 작성 경로 모두). 감성 값이 빈 리뷰가 쌓인다
  (12-12 778건 중 266건). 채울 때는 GPU가 빈 때 `suvisdev/scripts/backfill_review_sentiment_cli.py`를 손으로 돌린다.
