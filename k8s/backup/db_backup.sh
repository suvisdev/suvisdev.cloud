#!/usr/bin/env bash
# 운영 DB 매일 백업(2026-11-28, 충식님 보안 체크리스트 "백업이 있고 복구를 해 봤다").
# 메인(suvisdev-db-1) 도커 DB를 pg_dump 사용자 지정 형식으로 받아 ~/backups/auto_<이름>_<날짜_시각>.dump에 둔다.
# 쿠모니지는 12-11부터 Google Cloud VM에서 돌고, 그 DB는 쿠모니지 저장소의 kumoniji-vm-backup 타이머가 받는다(12-17 여기서 뺌).
# 계정·비밀번호 해시가 들어 있어 나만 읽게(umask 077) 하고, 14일 지난 것은 지운다. DB에는 읽기만 한다.
# 복구는 k8s/README.md "DB 백업·복구" — 메인은 pgvector 이미지가 있어야 한다(vector 형식).
set -euo pipefail
umask 077
DIR="${BACKUP_DIR:-$HOME/backups}"
mkdir -p "$DIR"
# 타이머와 손 실행이 겹치면 같은 파일에 함께 쓰지 않게 한 번에 하나만
exec 9>"$DIR/.db_backup.lock"
flock -n 9 || { echo "이미 백업 중" >&2; exit 0; }
# 잠금을 얻었으니 다른 실행은 없다 — 전에 강제 종료돼 남은 자동 백업 임시 파일을 지운다
find "$DIR" -maxdepth 1 -type f -name 'auto_*.dump.part' -delete
stamp=$(date +%Y%m%d_%H%M)
# DB 하나를 받는다. 어느 단계가 실패해도 1을 돌려줄 뿐 스크립트를 끝내지 않는다(다음 DB는 받는다).
# if·|| 안에서 부르면 set -e가 꺼지므로 단계마다 직접 확인한다.
backup_one() {
  local c=$1 name=${1%-db*}
  local out="$DIR/auto_${name}_$stamp.dump"  # 자동 덤프는 auto_ — 손으로 둔 덤프와 이름이 겹치지 않게
  # 실패한 반쪽 파일이 남지 않게 임시 이름으로 받고 끝나면 바꾼다
  # 테이블 잠금은 1분까지만 기다리고, 덤프 전체는 컨테이너 안에서 1시간에 끊는다(pg_dump 자체를 끝내 DB 세션·잠금이
  # 남지 않게). 바깥 timeout은 docker 클라이언트가 멈출 때 대비. 한 DB가 멈춰도 다음 DB와 다음 날 백업은 돈다
  if ! timeout 3700 docker exec "$c" sh -c 'timeout 3600 pg_dump -U "$POSTGRES_USER" -Fc --no-owner --lock-wait-timeout=60000 "$POSTGRES_DB"' > "$out.part" \
    || ! sync "$out.part" || ! mv "$out.part" "$out" || ! sync "$DIR"; then
    rm -f "$out.part"
    return 1
  fi
  echo "$out $(du -h "$out" | cut -f1)"
  # 새 덤프 내용과 이름 바꾸기를 디스크에 내린(sync) 뒤에야 옛 덤프를 지운다 — 그 사이 전원이 나가도 정상본 하나는 남는다
  # 방금 받은 DB만, 자동 덤프(auto_, 숫자 자리까지) 중 14일 지난 것을 지운다 — 실패가 이어지는 DB의
  # 마지막 정상 덤프는 남고, 손으로 둔 덤프·.sql은 건드리지 않는다
  find "$DIR" -maxdepth 1 -type f -name "auto_${name}_[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]_[0-9][0-9][0-9][0-9].dump" -mtime +14 -delete
}

failed=0
for c in suvisdev-db-1; do
  backup_one "$c" || { echo "백업 또는 정리 실패: $c" >&2; failed=1; }
done
# 12-17 백업에서 뺀 쿠모니지 옛 노트북 DB의 자동 덤프도 같은 14일 규칙으로 지운다(그대로 두면 계정 해시가 든 덤프가 영원히 남는다)
find "$DIR" -maxdepth 1 -type f -name "auto_kumoniji_[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]_[0-9][0-9][0-9][0-9].dump" -mtime +14 -delete
exit "$failed"
