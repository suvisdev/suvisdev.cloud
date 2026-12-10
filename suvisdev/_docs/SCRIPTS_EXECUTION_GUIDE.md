# backfill·수동 스크립트 실행 가이드

`suvisdev/scripts/` 하위 CLI(대부분 `backfill_*_cli.py`)를 EC2 프로덕션에
돌릴 때의 표준 실행 형태. **로그 리다이렉트 없이 그냥 돌리면 stderr/stdout
이 EC2 어디에도 남지 않는다**(2026-08-11 실측 발견 — `docker compose exec`
가 컨테이너 stdout에 안 붙는 구조라, 세션 콘솔이 흐르면 사라진다).
아래 형식으로만 실행할 것.

## 표준 형태

```bash
cd ~/suvisdev.cloud
docker compose exec -T backend \
  python scripts/<스크립트_이름>.py [옵션] \
  >> ~/<스크립트_이름>.log 2>&1
```

핵심:
- **`-T`** — TTY 없이 실행. cron/nohup 환경 필수.
- **`>> ...log 2>&1`** — stdout·stderr 모두 append. 파일명은 스크립트명과
  같게 맞춰 여러 로그가 섞이지 않게.
- **`--env-file suvisdev/.env`** — 원래 필수인 상황(compose `up`)과 달리
  `exec`은 컨테이너 안에 이미 env가 실려 있어 생략 가능.

## 현재 자동화된 것

노트북 systemd 사용자 타이머 `nightly-backfill.timer`(03:00, `Persistent=true` — 꺼져 있던 날은 켜질 때)가
`k8s/backfill/nightly_backfill.sh`로 아래 세 개를 차례로 돈다(2026-12-07, 그전 crontab은 노트북이 꺼진 날 건너뜀). 설치는 `k8s/README.md` "야간 백필".

| 스크립트 | 순서 | 로그 |
|---------|------|------|
| `backfill_movie_embeddings_cli.py --limit 950` | 1 | `~/backfill_embeddings.log` |
| `backfill_review_embeddings_cli.py` | 2 | `~/backfill_review_embeddings.log` |
| `backfill_taste_vectors_cli.py` | 3 | `~/backfill_taste_vectors.log` |
| `collect_glossary_candidates_cli.py` | 4 | `~/collect_glossary_candidates.log` |

- **용어 사전 후보 수집(2026-12-10, ADR-0049)**: 최근 2일 채팅 발화에서 모르는 말을 찾아 공개 자료 근거와 함께
  `mova_glossary_candidates`에 넣는다. 사전에는 어드민(`/admin/glossary`)이 승인한 것만 들어간다.
  자료 파일 둘이 노트북 `suvisdev/datasets/mova_glossary/`(git 무시, 파드에 마운트)에 있어야 하고 없으면 그 단계만 실패한다.
  만드는 스크립트는 저장소 밖 `~/data/mova_glossary/`(원자료가 200MB라 저장소에 두지 않는다):
  `words.txt` — `raw/`에서 `uv run --no-project --with pyarrow python ../build_words.py ../words.txt`(우리말샘에서 속어·줄임말을 뺀 58만 낱말),
  `sources.jsonl` — `python3 build_sources.py sources.jsonl`(우리말샘·위키낱말사전·위키백과·최신 유행어 6,259줄). 만든 뒤 그 폴더로 복사한다.
  자료에 없는 말은 풀이 사이트 한 곳에 1초 간격으로 묻는다(`--no-web`으로 끔, 한 번에 최대 `--limit` 50개).

- movies와 reviews 백필은 **차례로** 돈다 — 같은 Gemini 무료 티어
  쿼터(임베딩 하루 1000건, 프로젝트 단위)를 공유하기 때문.
- **백필 쿼터는 실시간 채팅과 분리(2026-08-28)**: 백필이 일일 쿼터를 소진해
  오후마다 채팅 RAG가 429로 죽던 실사고 대응으로, 임베딩 백필 3종
  (movies·reviews·ingest_hub_knowledge)은 `.env`의 `GEMINI_BACKFILL_API_KEY`
  (두 번째 Google 프로젝트에서 발급한 키)를 쓴다. 미설정이면 기존
  `GEMINI_API_KEY` 하나로 동작하지만 채팅 쿼터를 다시 갉아먹는다 — EC2에
  반드시 설정할 것.
- reviews는 신규 저장 시 BackgroundTasks가 이미 잡음 → 크론은 **안전망**
  (BG 실패·서버 재시작 유실 잡기)이라 `--limit` 없이 잔여 전량 시도.
- taste_vectors는 순수 SQL 가중 평균이라 Gemini 쿼터와 무관 — reviews
  뒤에 도는 이유는 그 단계가 채운 신규 embedding을 곧바로 반영하기
  위함(순서 종속, 쿼터 경합 아님). 이것도 BG 체이닝의 안전망이라 `--limit`
  없이 잔여 전량.

`systemctl --user list-timers | grep backfill`로 확인. 스크립트에 단계를 더할 때도 로그를 파일로
남길 것(리다이렉트 빼면 조용한 실패가 감지 안 됨).

## 수동 실행이 정상인 것 (참고)

일회성·특정 상황에서만 도는 스크립트라 자동화하지 않는다. 아래 목록은
"돌릴 일이 생기면 위 표준 형태 그대로 쓸 것"이라는 뜻일 뿐이고, 지금 당장
돌려야 하는 건 아니다.

- `backfill_synopsis_cli.py`
- `backfill_credits_cli.py`
- `backfill_age_rating_platforms_cli.py`
- `backfill_trailer_cli.py`
- `backfill_original_language_cli.py`
- `backfill_origin_country_cli.py`
- `ingest_hub_knowledge.py` (재임베딩 등 특수 실행 시)

## 왜 이 문서가 필요한가

2026-08-10 movies.embedding 백필이 Gemini 무료 티어 일일 쿼터로 중단됐을
때, 다음 세션에서 "왜 중단됐는지"를 찾으려 했는데 실행 로그가 어디에도
남아 있지 않았다(`~/*.log` 없음, `docker logs backend`에도 흔적 0). WORK_LOG
2026-08-10 기록은 실행 당시 세션 콘솔에서 옮긴 것뿐이었다. 이후 세션이
"코드 문제 아니냐" 재확인하려면 다시 `--limit 10` 실증까지 해야 했다.
같은 상황을 다른 스크립트에서 반복하지 않기 위해 이 표준을 문서로 남긴다.

## 참고
- 이번 문서를 만든 사이클의 근거·경위: 루트 `_docs/WORK_LOG_MOVA.md` 2026-08-11.
- 자동화 상태 추적: 루트 `_docs/SUVIS_ADMIN_MULTIAGENT_PROGRESS.md` 1-b순위.
