#!/usr/bin/env bash
# mova 야간 백필 3종(2026-12-07, 옛 crontab 03:00·03:30·03:45를 옮김) + 검색 기록 사본 정리(12-09) + 홈 AI 채팅 프로젝트 문서 색인(12-08).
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
  # 대기 30분 + 9단계 × 50분 + 휴식 1분 = 8시간 1분 — 서비스 상한 9시간 안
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
# 주연 배우 인기도·성별·생년(2026-12-15): 외모를 묻는 추천의 대체 기준. 값 없거나 7일 지난 주연만 TMDB에서 다시 받는다
# (처음 약 6,100명 — 한 명 약 0.6초라 첫날은 45분 상한에 걸려 다음 날 이어 받는다, 그 뒤로는 하루 약 900명·10분 안팎)
run backfill_lead_popularity.log scripts/backfill_lead_popularity_cli.py || rc=1
# 회원 탈퇴·대화 삭제로 지워진 검색 기록의 사본을 학습 파일(datasets/query_rewrite, hostPath)에서도 지운다(ADR-0043)
run export_query_training.log scripts/export_query_training.py --prune || rc=1
# 용어 사전 후보(ADR-0049): 최근 채팅의 모르는 말 → 공개 자료 근거와 함께 기록. 사전에는 어드민이 승인한 것만 들어간다
run collect_glossary_candidates.log scripts/collect_glossary_candidates_cli.py || rc=1

# 홈 AI 채팅 프로필·개발일지·ARDA 문서(datasets 사본, 원본에서 손으로 복사): 바뀐 청크만 다시 임베딩한다.
# 색인 거르기(주석·코드 블록)가 바뀌면 여기서 원문부터 다시 잘라 옛 청크가 바뀌고, 지우거나 이름을 바꾼 글은 빠진다(--sync)
# 프로필은 배포(backend-deploy)가 머지된 판을 datasets/portfolio_profile(무시 대상 사본)로 맞춘다 — 없으면 이 줄은 지우지 않고 멈춘다.
# 배포의 폴더 교체가 옮긴 직후 끊겼으면 옛 폴더를 되돌린다
profile="$HOME/projects/suvisdev/suvisdev/datasets/portfolio_profile"
[ -e "$profile" ] || [ ! -d "$profile.old" ] || mv -T "$profile.old" "$profile" || rc=1
run ingest_portfolio_corpus.log scripts/ingest_portfolio_docs.py datasets/portfolio_profile datasets/suvisjk_jekyll --sync || rc=1
run ingest_portfolio_arda.log scripts/ingest_portfolio_docs.py datasets/arda_jekyll --ref-prefix arda --sync || rc=1

# 홈 AI 채팅 프로젝트 문서(2026-12-08): 각 프로젝트의 PORTFOLIO.md를 파드에 마운트된 datasets/portfolio_docs/<이름>.md로
# 모으고 허브 색인이 다시 넣는다. 이 저장소 문서는 git에 올리지 않으므로(상세 문서, 사용자) 이미지에 없다 — 메인 폴더 것이 원본:
# 사이트 suvisdev/_docs → suvisdev, 앱 suvisdev/apps/<앱>/_docs → <앱>, 다른 저장소 ~/projects/<이름>/{_docs,docs} → <이름>.
# 새 프로젝트는 그 자리에 PORTFOLIO.md만 두면 된다. 저장소 전체를 파드에 마운트하지 않는다 — 다른 저장소의 .env가 보이게 된다.
# git에 없는 문서라 같은 묶음을 ~/backups/portfolio_docs/에도 남긴다(날마다 덮어씀).
datasets=$(kubectl -n suvisdev get deploy backend -o jsonpath='{.spec.template.spec.volumes[?(@.name=="datasets")].hostPath.path}')
if [[ -n "$datasets" ]] && mkdir -p "$datasets/portfolio_docs"; then
  copied=1  # 하나라도 못 읽거나 옛 사본을 못 지우면 색인하지 않는다 — 빠진·내린 프로젝트가 잘못 반영되므로
  # 손으로 돌린 색인(--discover)이 읽는 도중에 사본을 지우지 않게 폴더에 잠금을 건다(색인도 같은 잠금)
  # 못 잡으면 사본을 건드리지 않고 끝낸다(문서 색인이 마지막 단계)
  { exec 8<"$datasets/portfolio_docs" && flock -w 600 8; } || { echo "문서 폴더 잠금 실패 — 프로젝트 문서 색인을 건너뜀" >&2; exit 1; }
  # 완료 표시부터 지운다 — 사본을 지우다 끊겨도 반쯤 빈 묶음이 "다 모았다"로 읽히지 않게
  rm -f "$datasets/portfolio_docs/.complete" && [[ ! -e "$datasets/portfolio_docs/.complete" ]] \
    || { echo "완료 표시를 지우지 못함 — 프로젝트 문서 색인을 건너뜀" >&2; exit 1; }
  rm -f "$datasets/portfolio_docs/"*.md || copied=0
  compgen -G "$datasets/portfolio_docs/*.md" >/dev/null && copied=0  # 지웠는데도 남은 사본(권한 등)
  repo="$HOME/projects/suvisdev/suvisdev"
  # 원본 자리가 아예 없으면(저장소를 옮김 등) 아무것도 못 읽고도 "다 모았다"가 되므로 멈춘다
  for need in "$repo/_docs" "$repo/apps" "$HOME/projects"; do
    [[ -d "$need" ]] || { echo "원본 폴더 없음: $need" >&2; copied=0; }
  done
  # 열 수 없는 폴더의 문서는 glob이 조용히 건너뛴다 — 그 프로젝트 근거가 지워지지 않게 그날 색인을 멈춘다
  # 상위 폴더(apps/, ~/projects/)를 못 열면 아래 */ 가 비어 검사 자체가 사라지므로 그 둘도 본다. "$repo"/는 사이트 소개
  for dir in "$repo"/ "$repo"/apps/ "$HOME"/projects/ "$repo"/apps/*/ "$HOME"/projects/*/; do
    name=$(basename "$dir")  # 수집에서 빼는 메인 폴더·작업 폴더는 검사에서도 뺀다(아래 수집 조건과 같게)
    [[ "$(dirname "$dir")" == "$HOME/projects" && ( "$name" == suvisdev || "$name" == *-wt-* ) ]] && continue
    for sub in "" _docs docs; do
      [[ -e "$dir$sub" && ! ( -r "$dir$sub" && -x "$dir$sub" ) ]] || continue
      echo "열 수 없는 폴더: $dir$sub" >&2
      copied=0
    done
  done
  home=$(realpath -e "$HOME") || copied=0
  copy_doc() {  # $1 원본, $2 프로젝트 이름
    # 파일이나 상위 폴더가 심볼릭 링크면 문서 자리 밖(비공개 파일 등)을 가리킬 수 있다 — 익명 채팅 근거로 색인되지 않게
    # 복사하지 않고 그날 색인을 멈춘다(건너뛰면 그 프로젝트 근거가 조용히 지워진다)
    if [[ "$(realpath -e -- "$1")" != "${1/#"$HOME"/$home}" ]]; then
      echo "심볼릭 링크라 복사하지 않음: $1" >&2
      return 1
    fi
    cp -- "$1" "$datasets/portfolio_docs/$2.md"
  }
  if [[ -f "$repo/_docs/PORTFOLIO.md" || -L "$repo/_docs/PORTFOLIO.md" ]]; then
    copy_doc "$repo/_docs/PORTFOLIO.md" suvisdev || copied=0
  fi
  for doc in "$repo"/apps/*/_docs/PORTFOLIO.md "$HOME"/projects/*/{_docs,docs}/PORTFOLIO.md; do
    [[ -f "$doc" || -L "$doc" ]] || continue  # 끊어진 링크도 copy_doc까지 보내 그날 색인을 멈춘다(건너뛰면 철회로 읽힌다)
    name=$(basename "$(dirname "$(dirname "$doc")")")
    # 다른 저장소 쪽에서만 이 저장소 메인 폴더(suvisdev)와 작업 폴더(<저장소>-wt-<이름>, 원본의 사본)를 뺀다.
    # 앱 이름과 suvisdev-labs 같은 별도 프로젝트에는 적용하지 않는다.
    [[ "$doc" != "$repo"/apps/* && ( "$name" == suvisdev || "$name" == *-wt-* ) ]] && continue
    if [[ -e "$datasets/portfolio_docs/$name.md" ]]; then  # 앱과 다른 저장소 이름이 겹치면 한쪽이 조용히 사라진다
      echo "프로젝트 이름 겹침: $name ($doc) — 한쪽 이름을 바꿔야 함" >&2
      copied=0
      continue
    fi
    copy_doc "$doc" "$name" || copied=0
  done
  # git에 없는 원본의 유일한 사본이라 실패하면 그날 결과를 실패로 남긴다. 복사가 하나라도 실패한 날은
  # 잘린 파일로 어제 사본을 덮지 않게 백업도 건너뛴다.
  # 새 폴더에 다 복사한 뒤에만 이름을 바꿔 끼운다 — 복사 중 실패(디스크 가득 등)해도 어제 사본이 그대로 남는다.
  bak="$HOME/backups/portfolio_docs"
  if (( copied )) && compgen -G "$datasets/portfolio_docs/*.md" >/dev/null; then
    # 지난번 바꿔 끼우다 끊겨 .old만 남았으면 그것이 마지막 정상 사본 — 지우기 전에 제자리로 돌린다
    [[ -e "$bak" || ! -e "$bak.old" ]] || mv "$bak.old" "$bak" || { echo "이전 백업 복구 실패" >&2; rc=1; }
    rm -rf "$bak.new"
    [[ -e "$bak" ]] && rm -rf "$bak.old"
    if mkdir -p "$bak.new" && cp "$datasets/portfolio_docs/"*.md "$bak.new/" \
       && { [[ ! -e "$bak" ]] || mv "$bak" "$bak.old"; } && mv "$bak.new" "$bak"; then
      rm -rf "$bak.old"
    else
      [[ -e "$bak" || ! -e "$bak.old" ]] || mv "$bak.old" "$bak"  # 바꿔 끼우다 실패하면 어제 사본을 되돌린다
      echo "PORTFOLIO.md 백업 사본을 남기지 못함" >&2
      rc=1
    fi
  fi
  if (( copied )); then
    touch "$datasets/portfolio_docs/.complete"  # 색인이 "다 모았다"를 알 수 있게(문서 0개도 정상)
    flock -u 8  # 아래 색인이 같은 잠금을 잡을 수 있게
    run ingest_portfolio_docs.log scripts/ingest_portfolio_docs.py --discover || rc=1
  else
    echo "PORTFOLIO.md 복사 실패 — 기존 색인을 지키려고 프로젝트 문서 색인을 건너뜀" >&2
    rc=1
  fi
else
  echo "datasets 경로를 못 찾아 프로젝트 문서 색인을 건너뜀" >&2
  rc=1
fi
exit $rc
