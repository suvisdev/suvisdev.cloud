"""mova 추천 검색 기록(mova_query_traces) → 검색어 만들기 모델 학습 JSONL.

사람이 맞다고 표시한 줄(`review='correct'`) 중 아직 학습에 안 넣은 줄(`trained_in IS NULL`)만 내보낸다.
정답은 사람이 고친 검색어(`corrected_query`)가 있으면 그것, 없으면 실제로 쓴 검색어(`final_query`).
파일은 `datasets/query_rewrite/`에만 쓴다(야간 정리가 보는 폴더라 다른 경로는 받지 않는다). 이미 있는 파일에는
쓰지 않는다(dry-run 포함) — 판마다 `--version`을 다르게 준다. 표시(커밋)가 실패하면
파일은 `<이름>.unconfirmed.jsonl`로 남긴다(커밋 여부를 DB에서 확인). 0줄이면 파일을 만들지 않는다.
`--version`을 주면 내보낸 줄의 `trained_in`을 그 이름으로 채워 다음 학습에 다시 들어가지 않게 한다
(조회·갱신이 한 트랜잭션, 파일을 다 쓴 뒤 커밋). `--dry-run`이면 파일만 쓰고 표시는 하지 않는다.

내보내기 전에 같은 폴더의 `.jsonl`에서 DB에 더는 없는 `trace_id` 줄을 지운다 — 회원 탈퇴·대화 삭제로
기록이 CASCADE로 지워지면 학습 파일의 원문 사본도 따라 지워지게 한다. `--prune`이면 정리만 한다 —
야간 백필(`k8s/backfill/nightly_backfill.sh`)이 매일 돌린다.

행 형식: {"system", "prompt", "completion", "trace_id"} — 이해 학습 데이터
(`build_understanding_dataset.py`)와 같은 system/prompt/completion 틀이고 prompt는 같은 함수로 만든다
(최근 대화 4턴·턴당 160자 + [발화]). 다른 점: completion이 슬롯 JSON이 아니라 검색어 한 줄이고,
템플릿 합성이 아니라 실제 기록이라 pattern·gold 대신 원본 줄 id(`trace_id`)를 단다.

Usage (suvisdev 폴더에서):
  python scripts/export_query_training.py --dry-run
  python scripts/export_query_training.py --version qr-v1
  python scripts/export_query_training.py --prune   # 지워진 기록의 사본만 정리
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

_BACKEND = Path(__file__).resolve().parents[1]
_APPS = _BACKEND / "apps"
for _p in (_BACKEND, _APPS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from scripts.build_understanding_dataset import render_prompt  # noqa: E402

_DEFAULT_DIR = _BACKEND / "datasets" / "query_rewrite"

SYSTEM_PROMPT = (
    "너는 영화 챗봇 mova의 '검색어 담당'이다. 사용자 발화와 최근 대화를 읽고 "
    "영화 검색에 쓸 검색어 한 줄만 출력한다. 설명·인사 금지."
)


def to_example(row: Any) -> dict[str, Any]:
    return {
        "system": SYSTEM_PROMPT,
        "prompt": render_prompt(row.raw_message, list(row.context or [])),
        "completion": row.corrected_query or row.final_query,
        "trace_id": row.id,
    }


async def prune(session: Any, directory: Path) -> int:
    """directory의 .jsonl에서 DB에 없는 trace_id 줄을 지우고 지운 줄 수를 돌려준다."""
    from sqlalchemy import select

    from mova.adapter.outbound.orm.market_query_traces_orm import MovaQueryTrace

    # 숨김 파일(쓰다 끊긴 임시 파일)은 건너뛴다.
    files = sorted(directory.glob("[!.]*.jsonl")) if directory.is_dir() else []
    if not files:
        return 0
    alive = set((await session.execute(select(MovaQueryTrace.id))).scalars().all())

    def gone(line: str) -> bool:
        if not line.strip():
            return False
        row = json.loads(line)
        tid = row.get("trace_id") if isinstance(row, dict) else None
        # 이 스크립트가 쓴 정수 id만 — 다른 도구(mine_chat_failures 등)의 문자열 trace_id는 건드리지 않는다
        return type(tid) is int and tid not in alive

    removed = 0
    for path in files:
        # 줄은 \n으로만 나눈다 — splitlines()는 JSON 문자열 안의 U+2028 등에서도 자른다
        lines = path.read_text(encoding="utf-8").split("\n")
        kept = [x for x in lines if not gone(x)]
        if len(kept) == len(lines):
            continue
        removed += len(lines) - len(kept)
        tmp = path.with_name(f".{path.stem}.{os.getpid()}.prune.jsonl")
        tmp.write_text("\n".join(kept), encoding="utf-8")
        os.replace(tmp, path)
    return removed


async def export(session: Any, out_path: Path, *, version: str | None, dry_run: bool) -> int:
    """고른 줄을 out_path에 쓰고 개수를 돌려준다. version이 있고 dry_run이 아니면 trained_in을 채운다."""
    from sqlalchemy import select, update

    from mova.adapter.outbound.orm.market_query_traces_orm import MovaQueryTrace

    rows = (
        (
            await session.execute(
                select(MovaQueryTrace)
                .where(MovaQueryTrace.review == "correct", MovaQueryTrace.trained_in.is_(None))
                .order_by(MovaQueryTrace.id)
            )
        )
        .scalars()
        .all()
    )
    if not rows:  # 0줄이면 파일을 만들지 않는다(이전 학습 파일을 비우지 않게)
        return 0
    # 있는 파일에는 쓰지 않는다(dry-run 포함) — 학습 파일을 덮어쓰면 trained_in이 채워진 줄은 다시 꺼낼 수 없다.
    if out_path.exists():
        raise FileExistsError(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # 임시 파일에 다 쓰고 → 표시(커밋) → 최종 경로로. 쓰다 끊기거나 표시가 실패하면 최종 경로엔 아무것도 없어
    # 같은 명령으로 다시 돌릴 수 있다.
    # 임시 파일도 끝을 .jsonl로 — 강제 종료로 남아도 .gitignore(`datasets/**/*.jsonl`)에 걸린다.
    tmp = out_path.with_name(f".{out_path.stem}.{os.getpid()}.tmp.jsonl")
    # 표시를 시도한 뒤 실패하면 커밋이 됐는지 모를 수 있다 — 내용을 지우지 않고 옆에 남긴다.
    # 이름 끝을 .jsonl로 둬 학습 파일 무시 규칙(.gitignore `datasets/**/*.jsonl`)에 걸리게 한다(실제 대화가 담김).
    unconfirmed = out_path.with_name(f"{out_path.stem}.unconfirmed.jsonl")
    marking = False
    try:
        with tmp.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(to_example(row), ensure_ascii=False) + "\n")
        if version and not dry_run:
            marking = True
            await session.execute(
                update(MovaQueryTrace)
                .where(MovaQueryTrace.id.in_([r.id for r in rows]))
                .values(trained_in=version)
            )
            await session.commit()
        os.link(tmp, out_path)  # 그 사이 생겼으면 FileExistsError — 덮어쓰지 않는다
    except BaseException:
        if marking and tmp.exists():
            os.replace(tmp, unconfirmed)
        raise
    finally:
        tmp.unlink(missing_ok=True)
    return len(rows)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--version", help="내보낸 줄의 trained_in에 채울 학습 이름")
    parser.add_argument("--dry-run", action="store_true", help="파일만 쓰고 trained_in은 안 채움")
    parser.add_argument(
        "--prune", action="store_true", help="내보내지 않고 지워진 기록의 사본만 정리"
    )
    return parser.parse_args(argv)


async def main(argv: list[str] | None = None) -> None:
    from core.matrix.grid_oracle_database_manager import get_mova_session_factory, reload_env

    args = _parse_args(argv)
    reload_env()
    async with get_mova_session_factory()() as session:
        # 파일은 기본 폴더에만 — 야간 정리(--prune)가 이 폴더만 본다
        name = (
            f"query_preview_{datetime.now():%Y%m%d_%H%M%S}"
            if args.dry_run or not args.version
            else f"query_train_{args.version}"
        )
        out = _DEFAULT_DIR / f"{name}.jsonl"
        pruned = await prune(session, _DEFAULT_DIR)
        print(f"[export_query_training] 지워진 기록 사본 {pruned}줄 정리 ({_DEFAULT_DIR})")
        if args.prune:
            return
        n = await export(session, out, version=args.version, dry_run=args.dry_run)
    marked = f"trained_in={args.version}" if args.version and not args.dry_run else "표시 안 함"
    print(f"[export_query_training] {n}줄 -> {out if n else '(파일 안 만듦)'} ({marked})")


if __name__ == "__main__":
    asyncio.run(main())
