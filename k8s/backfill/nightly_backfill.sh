#!/usr/bin/env bash
# mova 야간 백필 3종(2026-12-07, 옛 crontab 03:00·03:30·03:45를 옮김).
# 노트북이 03:00에 꺼져 있으면 crontab은 그날을 건너뛴다 — 타이머 Persistent=true로 다음에 켜질 때 한 번 돈다.
# 켜진 직후에는 k3s·백엔드 파드가 아직 없으니 뜰 때까지 기다린 뒤 돈다. 로그는 예전 crontab과 같은 파일.
# 순서: 영화 임베딩 → 리뷰 임베딩(같은 Gemini 쿼터라 차례로) → 취향 벡터(앞에서 채운 리뷰 임베딩을 반영).
set -uo pipefail
export KUBECONFIG=${KUBECONFIG:-/etc/rancher/k3s/k3s.yaml}
exec 9>"$HOME/.nightly_backfill.lock" || { echo "잠금 파일을 열 수 없음" >&2; exit 1; }
flock -n 9 || { echo "이미 백필 중" >&2; exit 0; }

# 백엔드가 준비될 때까지 최대 30분(켜자마자 도는 경우). 30분이 지나면 그날은 건너뛴다
deadline=$((SECONDS + 1800))
# Deployment 상태(재부팅 직후엔 꺼지기 전 값일 수 있다)가 아니라 백엔드 컨테이너 안에서 /healthz(mova DB에 SELECT 1)가
# 200인지 본다 — 앱과 DB가 둘 다 받을 준비가 됐다는 뜻. 부팅 중 API가 연결만 받고 답하지 않을 수 있어 60초에 끊는다
HEALTH='import urllib.request as u; u.urlopen("http://127.0.0.1:8000/healthz", timeout=10)'
until timeout 60 kubectl -n suvisdev exec deploy/backend -c backend --request-timeout=20s -- python -c "$HEALTH" >/dev/null 2>&1; do
  if (( SECONDS >= deadline )); then
    echo "백엔드가 30분 안에 준비되지 않아 오늘 백필을 건너뜀" >&2
    exit 1
  fi
  sleep 10  # API 서버가 아직 없으면 wait가 바로 끝나므로
done

run() {  # $1 = 로그 파일 이름, 나머지 = 스크립트와 인자
  # 임베딩 CLI는 일부(예: Gemini 한도 429)가 실패해도 0으로 끝나고 "완료 ... failed=N"만 찍는다 — 그 줄로 실패를 가린다.
  # 출력은 로그에 바로 흘려 쓴다(중간에 꺼져도 그때까지는 남게) — 판정용 사본은 임시 파일에.
  local log="$HOME/$1" out; shift
  out=$(mktemp) || return 1
  echo "=== $(date '+%F %T') $*" >> "$log" || { rm -f "$out"; return 1; }
  # 한 단계가 멈춰도 다음 단계는 돌게 45분에 끊는다(평소 수십 초). 파드 안의 timeout이 python 자체를 끝낸다 —
  # 바깥 kubectl만 끊으면 연결이 끊긴 뒤에도 파드에서 계속 돌아 다음 단계와 겹친다. 바깥 50분은 kubectl이 멈출 때 대비.
  # 대기 30분 + 3단계 × 50분 + 휴식 1분 = 서비스 상한 4시간 안
  timeout 3000 kubectl -n suvisdev exec deploy/backend -c backend -- timeout 2700 python "$@" 2>&1 | tee -a "$log" > "$out"
  local codes=("${PIPESTATUS[@]}")  # [0] 백필, [1] 로그 기록(디스크 가득 등이면 성공으로 치지 않는다)
  local ok=0
  (( codes[0] == 0 && codes[1] == 0 )) && ! grep -qE 'failed=[1-9]' "$out" || ok=1
  rm -f "$out"
  return $ok
}

rc=0
run backfill_embeddings.log scripts/backfill_movie_embeddings_cli.py --limit 950 || rc=1
sleep 60  # 영화·리뷰 임베딩은 같은 Gemini 분당 한도를 쓴다 — 예전 crontab의 30분 간격 대신 1분 회복
run backfill_review_embeddings.log scripts/backfill_review_embeddings_cli.py || rc=1
run backfill_taste_vectors.log scripts/backfill_taste_vectors_cli.py || rc=1
exit $rc
