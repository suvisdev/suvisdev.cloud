"""주연 배우 인기도 백필 — actors.popularity·gender·birth_year를 TMDB person에서 채운다(2026-12-15).

"아름다운 여배우·잘생긴 남배우"처럼 외모를 묻는 추천은 미의 기준 대신 주연 인기도로 고른다. 대상은 어느 영화에서든
출연 순서 0~2(주연)인 배우 중 값이 없거나 7일이 지난 사람 — TMDB popularity는 최근 화제성이라 날마다 변한다.
야간 백필(`k8s/backfill/nightly_backfill.sh`)이 매일 돌아 한 주에 한 번씩 돌아가며 갱신한다. TMDB에 없는 인물(404)은
값 없이 시각만 적어 7일 동안 다시 묻지 않는다.

Usage (suvisdev 폴더에서):
  kubectl -n suvisdev exec deploy/backend -- python scripts/backfill_lead_popularity_cli.py [--limit N]
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

_BACKEND = Path(__file__).resolve().parents[1]
_APPS = _BACKEND / "apps"
for _p in (_BACKEND, _APPS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

logging.basicConfig(level=logging.INFO, format="%(levelname)s:\t%(message)s")
# 요청 주소에 TMDB api_key가 실려 로그에 남지 않게
logging.getLogger("httpx").setLevel(logging.WARNING)

from sqlalchemy import or_, select, update  # noqa: E402

from core.matrix.grid_oracle_database_manager import get_mova_session_factory  # noqa: E402
from core.matrix.vauly_keymaker_secret_manager import keymaker  # noqa: E402
from mova.adapter.outbound.http.tmdb_adapter import TmdbAdapter, TmdbAdapterError  # noqa: E402
from mova.adapter.outbound.orm.studio_actors_orm import MovaActor  # noqa: E402
from mova.adapter.outbound.orm.studio_characters_orm import MovaCharacter  # noqa: E402

LEAD_BILLING = 3  # 출연 순서 0·1·2
REFRESH_AFTER = timedelta(days=7)
_TMDB_SLEEP_SECONDS = 0.1

logger = logging.getLogger("backfill_lead_popularity")


async def run(limit: int | None) -> None:
    factory = get_mova_session_factory()
    tmdb = TmdbAdapter(keymaker.tmdb_api_key)
    stale = datetime.now(UTC) - REFRESH_AFTER
    async with factory() as session:
        rows = await session.execute(
            select(MovaActor.id, MovaActor.tmdb_person_id)
            .where(
                MovaActor.tmdb_person_id.is_not(None),
                MovaActor.id.in_(
                    select(MovaCharacter.actor_id).where(MovaCharacter.billing_order < LEAD_BILLING)
                ),
                or_(MovaActor.popularity_at.is_(None), MovaActor.popularity_at < stale),
            )
            .order_by(MovaActor.popularity_at.nulls_first(), MovaActor.id)
            .limit(limit)
        )
        people = list(rows)

    stats = {"updated": 0, "missing": 0, "failed": 0}
    for actor_id, person_id in people:
        values: dict[str, object] = {"popularity_at": datetime.now(UTC)}
        try:
            popularity, gender, birth_year = await tmdb.fetch_person_popularity(person_id)
            values |= {"popularity": popularity, "gender": gender, "birth_year": birth_year}
            stats["updated"] += 1
        except TmdbAdapterError as e:
            if e.status_code != 404:
                logger.warning("fetch 실패 actor_id=%s person=%s — %s", actor_id, person_id, e)
                stats["failed"] += 1
                continue
            stats["missing"] += 1
        async with factory() as session:
            await session.execute(update(MovaActor).where(MovaActor.id == actor_id).values(values))
            await session.commit()
        await asyncio.sleep(_TMDB_SLEEP_SECONDS)

    logger.info(
        "완료 — 대상 %d명 updated=%d missing=%d failed=%d",
        len(people),
        stats["updated"],
        stats["missing"],
        stats["failed"],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=None, help="앞 N명만(시험 실행용)")
    asyncio.run(run(parser.parse_args().limit))


if __name__ == "__main__":
    main()
