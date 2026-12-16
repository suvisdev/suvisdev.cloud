#!/usr/bin/env bash
# 문서 맞춤 에이전트(2026-12-12) — 하루 한 번, 그날 바뀐 사실을 바깥 문서에 반영한다.
# 대상마다 Claude Code 헤드리스를 따로 부른다(대상별 지시문 prompts/*.md). 한 대상이 실패해도 다음 대상은 돈다.
# 숫자(편수·테스트 수·커밋 수)는 이 스크립트가 읽기 전용으로 먼저 모아 파일로 넘긴다 — 에이전트에게는 DB 권한을 주지 않는다.
# 로그: ~/docs_sync.log. 끄려면 `systemctl --user disable --now docs-sync.timer`, 대상 하나만 빼려면 DOCS_SYNC_TARGETS.
set -uo pipefail
export PATH="$HOME/.npm-global/bin:$HOME/.local/bin:$PATH"
REPO="$HOME/projects/suvisdev"
HERE="$HOME/.local/share/suvisdev-docs-sync"   # 설치한 사본(지시문 포함)
LOG="$HOME/docs_sync.log"
TARGETS="${DOCS_SYNC_TARGETS:-jekyll portfolio repo resume}"
MODEL="${DOCS_SYNC_MODEL:-sonnet}"
exec 9>"$HOME/.docs_sync.lock" || exit 1
flock -n 9 || { echo "이미 도는 중" >&2; exit 0; }
exec >>"$LOG" 2>&1
echo "=== $(date '+%F %T') 시작 (대상: $TARGETS)"

NOW=$(date '+%F %T')
TMP=$(mktemp -d)
SUMMARY="$TMP/summary.md"
AUTO="$HOME/.cache/suvisdev-docsync"; mkdir -p "$AUTO"  # 에이전트 전용 작업 폴더(사람은 쓰지 않는다)
SRC="$AUTO/main"  # 에이전트가 근거를 읽는 origin/main 사본 — 메인 폴더는 main보다 뒤처져 있을 수 있다(pull을 하지 않는다)
KUMO="$HOME/projects/kumoniji"

# 먼저 원격을 가져오고 DB를 한 번 본다 — 하나라도 실패하면 옛 값으로 세지 않게 이번 실행은 아무것도 안 하고 실패로 끝낸다
# 성공 기록이 없는 대상은 처음 시도한 날 시작점(그로부터 이틀 전 커밋)을 남긴다 — 가져오기·DB 실패가 며칠 이어져도 범위가 밀리지 않게
for t in $TARGETS; do
  [ -s "$HOME/.docs_sync.last.$t" ] || [ -s "$HOME/.docs_sync.base.$t" ] || { printf '%s\n%s\n' \
    "$(git -C "$REPO" rev-list -1 --before='2 days ago' origin/main)" \
    "$(git -C "$KUMO" rev-list -1 --before='2 days ago' origin/main 2>/dev/null)" > "$HOME/.docs_sync.base.$t.tmp" \
    && mv "$HOME/.docs_sync.base.$t.tmp" "$HOME/.docs_sync.base.$t"; } \
    || { echo "--- $t: 시작점 기록 실패 — 이번 실행 중단"; exit 1; }   # 비어 있으면 없는 것으로, 한 번에 바꿔 쓴다
done
# 서버를 끈 날(어드민·바탕화면 "서버 끄기" → ops-agent가 off를 적는다, DB도 꺼짐)은 실패 대신 건너뛴다 — 30분 DB를 기다리다
# 실패로 끝나던 것. 다음 예약(또는 켜진 뒤 놓친 예약)에 같은 범위를 본다(성공 기록을 남기지 않으므로).
# 시작점 기록(위, git만 본다) 뒤에 둔다 — 첫 예약부터 며칠 꺼져 있어도 범위가 밀리지 않게
if [ "$(cat "$HOME/.config/ops-agent/server_state" 2>/dev/null)" = off ]; then
  echo "=== $(date '+%F %T') 서버 꺼짐 — 건너뜀"; exit 0
fi
git -C "$REPO" fetch -q origin || { echo "--- 모노레포 가져오기 실패 — 건너뜀"; exit 1; }
# 이번 실행이 보는 커밋을 고정한다 — 도는 동안 누가 fetch해 origin/main이 나아가도 보지 못한 커밋을 처리한 것으로 적지 않게
HEAD_REPO=$(git -C "$REPO" rev-parse origin/main)
git -C "$REPO" worktree remove --force "$SRC" 2>/dev/null; rm -rf "$SRC"; git -C "$REPO" worktree prune
git -C "$REPO" worktree add -q --detach "$SRC" "$HEAD_REPO" || { echo "--- 읽기용 사본 만들기 실패 — 건너뜀"; exit 1; }
trap 'rm -rf "$TMP"; git -C "$REPO" worktree remove --force "$SRC" 2>/dev/null' EXIT
if [ -d "$KUMO/.git" ]; then git -C "$KUMO" fetch -q origin || { echo "--- 쿠모니지 가져오기 실패 — 건너뜀"; exit 1; }; fi
HEAD_KUMO=$(git -C "$KUMO" rev-parse origin/main 2>/dev/null || true)
url=$(grep -m1 '^MOVA_DATABASE_URL=' "$REPO/suvisdev/.env" | cut -d= -f2- | tr -d '"')
user=$(sed -E 's#^[^:]+://([^:]+):.*#\1#' <<<"$url"); db=$(sed -E 's#.*/([A-Za-z0-9_]+)(\?.*)?$#\1#' <<<"$url")
unset url  # 비밀번호가 든 값 — 더 쓰지 않는다
q() { timeout 30 docker exec -e PGOPTIONS='-c default_transaction_read_only=on' suvisdev-db-1 psql -U "$user" -d "$db" -tAc "$1"; }
# 놓친 예약은 부팅 직후 돌 수 있다 — DB가 뜰 때까지 30분 기다린다
for _ in $(seq 60); do q 'select 1' >/dev/null 2>&1 && break; sleep 30; done
q 'select 1' >/dev/null 2>&1 || { echo "--- 운영 DB 조회 실패(30분 기다림) — 건너뜀"; exit 1; }
qn() { q "$1" 2>/dev/null || { : > "$TMP/db_failed"; echo "조회 실패"; }; }  # 집계 중 실패는 그 대상을 실패로

# 커밋 범위는 지난 성공 때 본 커밋부터 지금 origin/main까지 — 커밋 시각으로 거르면 늦게 머지된 옛 커밋이 빠진다
range_of() {  # $1 = 저장소, $2 = 지난번 커밋(없으면 최근 이틀), $3 = 이번에 고정한 커밋
  if [ -n "$2" ] && git -C "$1" cat-file -e "$2^{commit}" 2>/dev/null; then
    git -C "$1" log "$2..$3" --pretty='- %ad %s' --date=short
  else git -C "$1" log "$3" --since='2 days ago' --pretty='- %ad %s' --date=short; fi
}

facts() {  # $1 = 대상 이름. 실측 값과 지난 성공 뒤 커밋 목록
  local last_repo last_kumo
  { read -r last_repo; read -r last_kumo; } < "$HOME/.docs_sync.last.$1" 2>/dev/null \
    || { read -r last_repo; read -r last_kumo; } < "$HOME/.docs_sync.base.$1" 2>/dev/null || true
  echo "# 실측 값 ($NOW, 스크립트가 읽기 전용으로 모음)"
  echo; echo "## 운영 DB (mova)"
  echo "- 영화(movies): $(qn 'select count(*) from movies')"
  echo "- 배우(actors): $(qn 'select count(*) from actors')"
  echo "- 태그(tags): $(qn 'select count(*) from tags')"
  echo "- 리뷰(reviews): $(qn 'select count(*) from reviews')"
  echo "- 영화 검색 색인(hub_knowledge, mova_movie): $(qn "select count(*) from hub_knowledge where source='mova_movie'")"
  echo; echo "## 저장소 (정적 집계 — 테스트를 돌린 값이 아니라 함수 수)"
  echo "- 플랫폼 커밋 수(origin/main): $(git -C "$REPO" rev-list --count "$HEAD_REPO")"
  echo "- 플랫폼 테스트 함수 수: $(git -C "$REPO" grep -hE '^\s*(async )?def test_' "$HEAD_REPO" -- 'suvisdev/*.py' | wc -l)"
  echo "- mova 테스트 함수 수: $(git -C "$REPO" grep -hE '^\s*(async )?def test_' "$HEAD_REPO" -- 'suvisdev/apps/mova/*.py' | wc -l)"
  echo; echo "## 지난 실행 뒤 main 커밋"
  range_of "$REPO" "${last_repo:-}" "$HEAD_REPO"  # 자르지 않는다 — 잘린 커밋은 다음 실행 범위에서도 빠진다
  # 쿠모니지 커밋 제목에는 보안 세부가 있을 수 있다 — 공개되는 대상(지킬·PORTFOLIO·저장소 PR)에는 주지 않고 바탕화면 이력서에만
  if [ "$1" = resume ] && [ -d "$KUMO/.git" ]; then
    echo; echo "## 지난 실행 뒤 쿠모니지 main 커밋 (비공개 저장소)"
    range_of "$KUMO" "${last_kumo:-}" "$HEAD_KUMO"
  fi
}

# 지난 성공 지점은 대상마다 따로(두 저장소의 origin/main 커밋) — 한 대상만 손으로 돌리거나 건너뛰어도 다른 대상의 범위가 밀리지 않게
done_ok() {  # $1 = 대상, $2 = last(기본)·pending. 기록에 실패하면 그 실행은 실패로
  local f="$HOME/.docs_sync.${2:-last}.$1"
  printf '%s\n%s\n' "$HEAD_REPO" "$HEAD_KUMO" > "$f.tmp" && mv "$f.tmp" "$f" \
    || { echo "--- $1: 성공 지점 기록 실패"; fail=1; return 1; }
}

run() {  # $1 = 대상 이름, $2 = 작업 폴더, 나머지 = claude 추가 인자. 에이전트는 파일만 고친다 — 커밋·푸시·PR은 아래에서 스크립트가
  local name=$1 dir=$2; shift 2
  [ -d "$dir" ] || { echo "--- $name: 폴더 없음($dir), 건너뜀"; return 1; }
  echo "--- $(date '+%T') $name"
  # 대상 하나에 30분. 프롬프트는 공통 규칙 + 대상 지시문 + 실측 값. 마지막 답(고친 것 요약)은 커밋·PR 본문이 된다
  rm -f "$TMP/db_failed"; facts "$name" > "$TMP/facts.md" || { echo "--- $name: 실측 자료 쓰기 실패 — 건너뜀"; return 1; }
  [ -e "$TMP/db_failed" ] && { echo "--- $name: 집계 중 DB 조회 실패 — 건너뜀"; return 1; }
  # 프로젝트 훅은 읽지 않는다(--setting-sources user) — 저장소의 Stop 훅이 "머지까지 끝내라"며 마지막 답을 바꾸지 않게.
  # 메인 폴더 쓰기와 .env 읽기는 거부 규칙으로 막는다(거부가 acceptEdits보다 우선, 12-12 시험)
  # Claude Code 자동 업데이트가 실행 파일을 갈아 끼우는 몇 초 동안 claude가 없다(12-16 resume 127) — 2분까지 기다린다
  for _ in $(seq 24); do command -v claude >/dev/null && break; sleep 5; done
  ( cd "$dir" && cat "$HERE/prompts/common.md" "$HERE/prompts/$name.md" "$TMP/facts.md" \
      | timeout 1800 claude -p --model "$MODEL" --permission-mode acceptEdits --setting-sources user \
          --disallowedTools "$DENY${EXTRA_DENY:+,$EXTRA_DENY}" "$@" > "$SUMMARY" 2>&1 )
  local code=$?
  tail -40 "$SUMMARY"
  # 에이전트가 다 보지 못했다고 하면(또는 끝 줄 약속을 안 지키면) 성공으로 치지 않는다 — 다음 실행이 같은 범위를 다시 본다
  if (( code == 0 )) && [ "$(grep -v '^[[:space:]]*$' "$SUMMARY" | tail -1 | tr -d '`*[:space:]')" != "결과:완료" ]; then
    echo "--- $name: '결과: 완료'로 끝나지 않음 — 실패로 남김"; code=1
  fi
  echo "--- $name 종료 코드 $code"
  return "$code"
}
want() { [[ " $TARGETS " == *" $1 "* ]]; }
changed() { [ -n "$(git -C "$1" status --porcelain)" ]; }

fail=0
# 도구 목록은 쉼표로 이은 값 하나로 넘긴다(공백으로 나누면 claude가 프롬프트로 읽는다). git diff·log는 --output으로
# 아무 데나 쓸 수 있어 주지 않는다 — 커밋 목록은 facts에 있다
GIT='Bash(git status:*)'
READ='Read,Glob,Grep,Edit,Write'
# 읽기 전용으로 붙이는 메인 폴더는 쓰기 금지, .env·키는 읽기 금지. 작업 폴더가 메인 폴더 안이면 안 된다(아래 대상은 모두 밖)
DENY="Edit(/$REPO/**),Edit(/$SRC/**),Edit(/$KUMO/**),Read(**/.env*),Read(/$HOME/.config/**),Read(/$HOME/.ssh/**)"

# 공개 블로그에 나가기 전 결정적 검사 — 지시문만 믿지 않는다. 걸리면 푸시하지 않는다
# 추가 줄 표시를 '>'로 바꿔 파일 머리(+++)와 섞이지 않게 한다 — '++'로 시작하는 본문 줄도 검사에 들어간다. 없으면 빈 출력
added_lines() { git -C "$1" diff --cached --text -U0 --output-indicator-new='>' | { grep -a '^>' || true; }; }  # -a: NUL이 섞여도 줄을 버리지 않는다
leak_lines() {  # 표준 입력 = 추가된 줄. .env 값·내부 주소·긴 토큰·키 경로가 있으면 1
  local added; added=$(cat)
  local secrets; secrets=$(cat "$REPO/suvisdev/.env" "$KUMO/.env" 2>/dev/null | grep -E '^[A-Z_]+=.{8,}' | cut -d= -f2- | tr -d '"' | grep -vE '^(true|false|https?://[a-z.]*suvisdev\.cloud.*)$')
  if [ -n "$secrets" ] && grep -aqF -f <(printf '%s\n' "$secrets") <<<"$added"; then echo "--- 검사: .env 값이 들어 있음"; return 1; fi
  if grep -aqE '\b(100\.[0-9]+\.[0-9]+\.[0-9]+|10\.42\.[0-9]+\.[0-9]+|192\.168\.[0-9]+\.[0-9]+)\b|[0-9a-f]{32,}|agora_[A-Za-z0-9]|\.config/[a-z-]*keys|BEGIN [A-Z ]*PRIVATE KEY' <<<"$added"; then
    echo "--- 검사: 내부 주소·긴 토큰·키 경로로 보이는 줄"; return 1; fi
}
leak_check() {  # $1 = 지킬 저장소. 스테이징의 추가된 줄 검사 + 페이지·포스트·데이터 밖 파일이면 1(그림 같은 바이너리는 내용 검사가 안 돼 받지 않는다)
  added_lines "$1" | leak_lines || return 1
  if git -C "$1" -c core.quotePath=false diff --cached --name-only | grep -qvE '^(_posts/[^/]+\.markdown|[a-z]+\.markdown|_data/[^/]+\.yml)$'; then
    echo "--- 검사: 허용 밖의 파일이 바뀜"; git -C "$1" -c core.quotePath=false diff --cached --name-only; return 1; fi
  # 깨진 YAML(_data·머리말)은 푸시는 되지만 사이트 빌드를 막는다 — 푸시 전에 읽어 본다(Liquid 구문은 못 본다)
  git -C "$1" -c core.quotePath=false diff --cached --name-only --diff-filter=AM | (cd "$1" && python3 -c '
import sys, yaml
for f in sys.stdin.read().split():
    t = open(f, encoding="utf-8").read()
    if f.endswith(".yml"): yaml.safe_load(t)
    elif t.startswith("---"):
        parts = t.split("\n---", 1)  # 닫는 구분선이 없으면 지킬이 머리말로 안 읽는다
        if len(parts) < 2: sys.exit(f"{f}: 머리말 닫는 줄 없음")
        yaml.safe_load(parts[0][3:])
') || { echo "--- 검사: YAML이 깨짐"; return 1; }
}

# 1) 지킬 블로그 — 바로 공개(main 푸시). 공개 규칙은 common.md
#    사람이 쓰는 폴더(~/projects/suvisjk)는 건드리지 않는다: origin/main에서 에이전트 전용 작업 폴더를 새로 만들어 고치고
#    거기서 main으로 푸시한다 — 사람의 초안·로컬 커밋이 섞이지 않고, 실패하거나 중간에 꺼져도 다음 실행이 새로 만든다
J="$HOME/projects/suvisjk"; JW="$AUTO/jekyll"
# 푸시한 커밋의 Pages 빌드를 기다린다(최대 20분). 확실히 실패하면 그 커밋을 되돌려 푸시하고 실패로 남긴다 — YAML 검사로는 Liquid 오류를 못 본다
UNVERIFIED="$HOME/.docs_sync.unverified.jekyll"  # 푸시했지만 빌드를 아직 확인 못 한 커밋 — 다음 실행이 먼저 확인한다
pages_ok() {  # $1 = 확인할 커밋. 0 = 배포 성공(기록 정리는 부른 쪽이 성공 지점을 쓴 뒤에)
  local sha=$1 id="" i c
  for i in $(seq 20); do
    id=$(gh run list -R suvisdev/suvisjk --commit "$sha" --json databaseId -q '.[0].databaseId // ""' 2>/dev/null); [ -n "$id" ] && break; sleep 15
  done
  [ -n "$id" ] && timeout 1200 gh run watch -R suvisdev/suvisjk "$id" >/dev/null 2>&1
  c=$(gh run view -R suvisdev/suvisjk "${id:-0}" --json conclusion -q .conclusion 2>/dev/null)
  [ "$c" = success ] && return 0
  [ -z "$c" ] && { echo "--- jekyll: Pages 빌드 결과를 아직 모름 — 기록을 남기고 다음 실행이 다시 확인"; return 1; }
  # 실패·취소·시간 초과 — 손대기 전에 이 커밋이 아직 main 최신 배포 대상인지 본다.
  # 조회 실패면 아무것도 안 하고 기록을 남긴다. 뒤 커밋이 있으면(사람이 고쳤거나 새 배포) 되돌리지도 다시 돌리지도 않고 기록만 지운다
  local latest
  if ! latest=$(gh run list -R suvisdev/suvisjk --branch main -L 1 --json headSha,conclusion -q '.[0] | "\(.headSha) \(.conclusion)"'); then
    echo "--- jekyll: 최신 배포 조회 실패 — 다음 실행이 다시 확인"; return 1
  fi
  if [ "${latest%% *}" != "$sha" ]; then
    # 뒤 배포가 실패면 이 커밋 오류가 이어졌을 수 있다 — 기록을 남기고 사람이 볼 때까지 멈춘다
    # 뒤 배포가 성공해야 기록을 지운다 — 실패면 이 커밋 오류가 이어졌을 수 있고, 아직 도는 중이면 결과를 모른다
    if [ "${latest#* }" != success ]; then echo "--- jekyll: 뒤 배포가 '${latest#* }' — 기록을 남기고 다음에 다시 확인"; return 1; fi
    echo "--- jekyll: Pages 실행이 $c, 뒤 배포가 있음 — 확인 기록만 지움"; rm -f "$UNVERIFIED"; return 1
  fi
  case "$c" in
    failure)
      echo "--- jekyll: Pages 빌드 실패 — 커밋 되돌림"
      [ "$(git -C "$JW" rev-parse HEAD)" = "$sha" ] || git -C "$JW" checkout -q --detach origin/main
      if ! git -C "$JW" revert --no-edit "$sha" >/dev/null 2>&1; then  # 이미 되돌렸거나 충돌·디스크 — 기록을 남기고 사람이 볼 때까지 멈춘다
        git -C "$JW" revert --abort 2>/dev/null; echo "--- jekyll: 되돌림 불가 — 기록을 남기고 사람이 확인"
      else git -C "$JW" push -q origin HEAD:main && rm -f "$UNVERIFIED"; fi ;;
    *) echo "--- jekyll: Pages 실행이 $c 로 끝남 — 다시 실행"; gh run rerun -R suvisdev/suvisjk "$id" >/dev/null 2>&1 ;;
  esac
  return 1
}
if want jekyll; then
  git -C "$J" worktree remove --force "$JW" 2>/dev/null; rm -rf "$JW"; git -C "$J" worktree prune
  # 지난번 푸시를 확인 못 하고 끝났으면 그것부터 본다(실패면 되돌림, 아직 모르면 이번은 건너뜀)
  [ -s "$UNVERIFIED" ] || rm -f "$UNVERIFIED"   # 비었으면(기록 중 꺼짐) 없는 것으로
  # 푸시 전에 적으므로 푸시가 안 된 커밋일 수도 있다 — 원격에 없으면 지운다
  if [ -f "$UNVERIFIED" ] && git -C "$J" fetch -q origin; then
    git -C "$J" merge-base --is-ancestor "$(head -1 "$UNVERIFIED")" origin/main 2>/dev/null || rm -f "$UNVERIFIED"
  fi
  if [ -f "$UNVERIFIED" ]; then
    uv_range=$(tail -n +2 "$UNVERIFIED")   # 그 푸시가 다룬 범위(성공이면 지금 확정)
    if git -C "$J" fetch -q origin && git -C "$J" worktree add -q --detach "$JW" origin/main 2>/dev/null \
       && pages_ok "$(head -1 "$UNVERIFIED")"; then
      { [ -z "$uv_range" ] || { printf '%s\n' "$uv_range" > "$HOME/.docs_sync.last.jekyll.tmp" && mv "$HOME/.docs_sync.last.jekyll.tmp" "$HOME/.docs_sync.last.jekyll"; }; } \
        && rm -f "$UNVERIFIED" \
        || { echo "--- jekyll: 성공 지점 기록 실패 — 건너뜀"; jekyll_hold=1; fail=1; }   # 성공 지점을 쓴 뒤에 지운다
    else echo "--- jekyll: 지난 푸시 확인 안 됨 — 건너뜀"; jekyll_hold=1; fail=1; fi
    git -C "$J" worktree remove --force "$JW" 2>/dev/null
  fi
  # 쿠모니지는 비공개 저장소라 폴더도 커밋 제목도 주지 않는다 — 쿠모니지 글은 사람이 쓴다
  if [ -n "${jekyll_hold:-}" ]; then :
  elif git -C "$J" fetch -q origin && git -C "$J" worktree add -q --detach "$JW" origin/main \
     && run jekyll "$JW" --add-dir "$SRC" --allowedTools "$READ,$GIT"; then
    if changed "$JW"; then
      # 공개 커밋 메시지는 고정 문구 — 에이전트 요약("○○는 보안 세부라 안 씀" 같은 말)이 공개되지 않게. 요약은 로그에만
      { git -C "$JW" add -A && leak_check "$JW" && git -C "$JW" commit -q -m "docs: 자동 문서 맞춤 $(date +%F)" \
        && printf '%s\n%s\n%s\n' "$(git -C "$JW" rev-parse HEAD)" "$HEAD_REPO" "$HEAD_KUMO" > "$UNVERIFIED" && git -C "$JW" push -q origin HEAD:main && echo "지킬 푸시 $(git -C "$JW" rev-parse --short HEAD)" \
        && pages_ok "$(head -1 "$UNVERIFIED")" && done_ok jekyll && rm -f "$UNVERIFIED"; } || fail=1
    else done_ok jekyll; fi
  else fail=1; fi
  git -C "$J" worktree remove --force "$JW" 2>/dev/null
fi

# 2) 프로젝트 소개 PORTFOLIO.md — git에 안 올리는 메인 폴더 원본. 에이전트는 임시 폴더의 사본만 고치고(메인 폴더 쓰기 금지),
#    스크립트가 PORTFOLIO.md만 되돌려 놓는다. 고치기 전 원본은 사본으로 남긴다(야간 백필이 허브 색인에 넣음)
if want portfolio; then
  pf="$TMP/portfolio"; orig="$TMP/portfolio.orig"; mkdir -p "$pf" "$orig"
  # 야간 백필이 ~/backups/portfolio_docs를 통째로 바꾸므로 그 밖에 둔다. 같은 날 다시 돌려도 첫 원본을 덮지 않게 시각까지
  bk="$HOME/backups/docsync_portfolio/$(date +%Y%m%d_%H%M%S)"; mkdir -p "$bk"
  ok=1
  for f in "$REPO"/suvisdev/apps/*/_docs/PORTFOLIO.md; do
    app=$(basename "$(dirname "$(dirname "$f")")")
    cp -p "$f" "$orig/$app.md" && cp -p "$f" "$pf/$app.md" && cp -p "$f" "$bk/$app.md" || ok=0
  done
  if (( ! ok )); then echo "--- portfolio: 사본·백업 만들기 실패 — 건너뜀"; fail=1
  # 홈 AI 채팅이 방문자에게 읽어 주는 공개 자료라 지킬과 같은 내용 검사를 거친 뒤에만 되돌려 놓는다.
  # diff는 다르면 1, 오류면 2 — 오류는 검사를 못 한 것이라 실패로 친다
  elif ! run portfolio "$pf" --add-dir "$SRC" --allowedTools "$READ"; then fail=1
  else
    : > "$TMP/pf.diff"
    # 원본 목록 기준 — 에이전트가 사본을 지웠으면 diff가 2를 내 실패가 된다
    for o in "$orig"/*.md; do diff -a "$o" "$pf/$(basename "$o")" >> "$TMP/pf.diff"; [ $? -le 1 ] || ok=0; done
    { grep -a '^>' "$TMP/pf.diff" || true; } | leak_lines || ok=0
    (( ok )) || echo "--- portfolio: 비교 실패 또는 공개 검사에 걸림 — 반영 안 함"
    (( ok )) && for f in "$pf"/*.md; do
      app=$(basename "$f" .md); dst="$REPO/suvisdev/apps/$app/_docs/PORTFOLIO.md"
      cmp -s "$f" "$orig/$app.md" && continue                       # 에이전트가 안 고친 문서는 건드리지 않는다
      if ! cmp -s "$dst" "$orig/$app.md"; then echo "--- portfolio: $app 원본이 도는 중에 바뀌어 덮지 않음"; ok=0; continue; fi
      cp "$f" "$dst.docsync" && mv "$dst.docsync" "$dst" || ok=0   # 같은 파일시스템 안 mv라 반쯤 쓴 문서가 남지 않는다
    done
    if (( ok )); then done_ok portfolio; else fail=1; fi
  fi
fi

# 3) 저장소 안 문서·사이트 이력서 — origin/main에서 만든 작업 폴더에서 고치고 PR만 연다(머지 = 운영 배포라 사람이 본다)
wt="$AUTO/repo"; br="docs/sync-$(date +%Y%m%d-%H%M)"  # 시각까지 넣어 같은 날 다시 돌아도 원격 브랜치와 겹치지 않는다
if want repo; then
  # 지난번 PR이 아직 열려 있으면 그 위에 쌓지 않고 건너뛴다(사람이 먼저 본다). 자동 PR은 이 계정이 연 docs/sync-* 브랜치로만 알아본다
  # — 제목으로 찾으면 남이 같은 제목으로 연 PR이 실행을 막거나 범위를 바꿀 수 있다
  if ! open_pr=$(gh pr list -R suvisdev/suvisdev.cloud --state open --author @me --json number,headRefName -q '.[] | select(.headRefName | startswith("docs/sync-")) | .number'); then
    echo "--- repo: 열린 PR 조회 실패 — 건너뜀"; fail=1
  elif [ -n "$open_pr" ]; then
    echo "--- repo: 지난 문서 맞춤 PR이 아직 열려 있어 건너뜀"
  # 지난 PR이 닫혔으면: 머지됐으면 그 범위를 끝난 것으로 올리고, 머지 안 하고 닫았으면 버려서 같은 범위를 다시 본다
  # 보류 파일 셋째 줄이 그 PR의 브랜치 — 다른 PR 상태와 섞이지 않게 그 브랜치의 PR만 본다
  elif [ -f "$HOME/.docs_sync.pending.repo" ] && ! last_state=$(gh pr view -R suvisdev/suvisdev.cloud "$(sed -n 3p "$HOME/.docs_sync.pending.repo")" --json state -q .state); then
    echo "--- repo: 지난 PR 상태 조회 실패 — 건너뜀"; fail=1
  else
    if [ -f "$HOME/.docs_sync.pending.repo" ]; then
      if [ "$last_state" = MERGED ]; then
        { head -2 "$HOME/.docs_sync.pending.repo" > "$HOME/.docs_sync.last.repo.tmp" && mv "$HOME/.docs_sync.last.repo.tmp" "$HOME/.docs_sync.last.repo" \
          && rm -f "$HOME/.docs_sync.pending.repo"; } || { echo "--- repo: 성공 지점 확정 실패 — 건너뜀"; repo_hold=1; fail=1; }
      else rm -f "$HOME/.docs_sync.pending.repo"; fi
    fi
    # 에이전트 전용 폴더라 지난번 것(실패·중간에 꺼짐)은 지우고 새로 만든다
    git -C "$REPO" worktree remove --force "$wt" 2>/dev/null; rm -rf "$wt"; git -C "$REPO" worktree prune
    if [ -n "${repo_hold:-}" ]; then :
    elif git -C "$REPO" worktree add -q "$wt" -B "$br" "$HEAD_REPO" && run repo "$wt" --allowedTools "$READ,$GIT"; then
      if changed "$wt"; then
        # 코드 파일(사이트 이력서 .tsx)이 바뀌면 머지 관문이 STATE 갱신을 요구한다 — 스크립트가 한 줄 넣는다
        if git -C "$wt" status --porcelain | grep -qv '\.md$'; then
          sed -i "0,/^## 진행 중$/s//## 진행 중\n- 공통 $(date +%m-%d): 문서 맞춤 에이전트가 사이트 이력서 숫자를 실측 값으로 맞춤(이 PR, k8s\/docsync)./" "$wt/_docs/STATE.md"
        fi
        # 공개 저장소라 PR에 에이전트 요약을 넣지 않는다(로그에만). 추가된 줄도 지킬과 같은 검사
        { git -C "$wt" add -A && added_lines "$wt" | leak_lines \
          && git -C "$wt" commit -q -m "docs: 문서 맞춤 $(date +%F)" \
          && git -C "$wt" push -q -u origin "$br" \
          && (cd "$wt" && gh pr create --title "docs: 문서 맞춤 $(date +%F)" --body "$(printf '자동 문서 맞춤 에이전트(k8s/docsync)가 만든 PR — 머지는 사람이 확인한 뒤. 근거는 노트북 ~/docs_sync.log.\n\n바뀐 파일:\n'; git -C "$wt" diff --stat HEAD~1 | sed 's/^/    /')") \
          && { printf '%s\n%s\n%s\n' "$HEAD_REPO" "$HEAD_KUMO" "$br" > "$HOME/.docs_sync.pending.repo.tmp" \
               && mv "$HOME/.docs_sync.pending.repo.tmp" "$HOME/.docs_sync.pending.repo"; }; } || fail=1  # 세 줄을 한 번에(브랜치 줄이 빠진 채 남지 않게)  # PR 머지 전엔 끝난 것으로 치지 않는다
      else done_ok repo; fi
    else fail=1; fi
  fi
fi

# 4) 바탕화면 이력서 폴더 — 제출 문서는 건드리지 않고 사실 원장·출처표·대기 목록만(그 폴더 규칙: 판을 바꾸는 일은 본인과 함께)
# 에이전트는 고칠 두 파일의 사본만 받고(바탕화면 폴더는 읽기만), 스크립트가 그 둘만 되돌려 놓는다 — 제출 문서는 손댈 수 없다
if want resume; then
  RD="/mnt/c/Users/suteagy/Desktop/진수택_이력서_자소서"; rw="$TMP/resume"; mkdir -p "$rw/orig"
  files=("00_세션_정리.md" "2026-10-06/5_면접대비/진수택_수치_출처표_20261013.md")
  ok=1
  for f in "${files[@]}"; do cp -p "$RD/$f" "$rw/$(basename "$f")" && cp -p "$RD/$f" "$rw/orig/$(basename "$f")" || ok=0; done
  if (( ! ok )); then echo "--- resume: 사본 만들기 실패 — 건너뜀"; fail=1
  elif EXTRA_DENY="Edit(/$RD/**)" run resume "$rw" --add-dir "$RD" --add-dir "$SRC" --allowedTools "$READ"; then
    for f in "${files[@]}"; do
      b=$(basename "$f"); cmp -s "$rw/$b" "$rw/orig/$b" && continue
      if ! cmp -s "$RD/$f" "$rw/orig/$b"; then echo "--- resume: $b 원본이 도는 중에 바뀌어 덮지 않음"; ok=0; continue; fi
      cp "$rw/$b" "$RD/$f.docsync" && mv "$RD/$f.docsync" "$RD/$f" || ok=0
    done
    if (( ok )); then done_ok resume; else fail=1; fi
  else fail=1; fi
fi

echo "=== $(date '+%F %T') 끝 (실패 $fail)"
exit "$fail"
