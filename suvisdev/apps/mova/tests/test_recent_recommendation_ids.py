"""이미 소개한 영화 집합 — 후보(영화 번호)와 최종 추천(slug) 양쪽 형식을 담는지.

2026-12-11 운영 chat 2911: 직전에 소개한 3편이 후보에서 안 빠져 모델이 다시 골랐고, 최종 필터가
셋 다 지워 "새로 추천할 영화가 없다"가 나갔다. 대화 기록은 slug(`tmdb-…`)를 `id`로, 후보 목록은
영화 번호를 `id`로 써서 비교가 어긋났다.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
if str(APPS) not in sys.path:
    sys.path.insert(0, str(APPS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mova.adapter.outbound.pg.market_conversations_pg_repository import (  # noqa: E402
    ConversationsPgRepository,
)


class RecentRecommendationIdsTests(IsolatedAsyncioTestCase):
    async def test_includes_slug_and_movie_id(self) -> None:
        session = MagicMock()
        result = MagicMock()
        result.scalars.return_value.all.return_value = [
            {
                "recommendations": [
                    {"id": "tmdb-911430", "movie_id": 166, "title": "F1 더 무비"},
                    {"id": "tmdb-986056", "movie_id": 136, "title": "썬더볼츠*"},
                    {"id": "tmdb-1", "title": "영화 번호 없는 옛 기록"},
                ]
            },
            {"recommendations": []},
            None,
        ]
        session.execute = AsyncMock(return_value=result)

        ids = await ConversationsPgRepository(session=session).get_recent_recommendation_slugs(81)

        self.assertEqual(ids, {"tmdb-911430", "166", "tmdb-986056", "136", "tmdb-1"})
