"""_hard_conds 언어 허용목록 정책 유닛 테스트.

국가 미명시 요청에는 ko·en 허용목록이 걸리고, 국가를 명시한 요청
("일본 애니메이션")에는 허용목록이 빠져야 한다 — 2026-08-26 프로덕션에서
JP 요청이 언어 필터에 걸려 recs=0 되던 실측 버그의 회귀 방지.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
if str(APPS) not in sys.path:
    sys.path.insert(0, str(APPS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))  # core.* 임포트용

from mova.adapter.outbound.pg.market_chat_pg_repository import ChatPgRepository  # noqa: E402


def _conds_sql(countries: list[str] | None) -> str:
    repo = ChatPgRepository(session=None)  # _hard_conds는 세션을 쓰지 않는다
    conds = repo._hard_conds(countries, None, None)
    return " ".join(str(c) for c in conds)


class HardCondsLanguagePolicyTests(unittest.TestCase):
    def test_no_country_applies_language_allowlist(self) -> None:
        sql = _conds_sql(None)
        self.assertIn("original_language", sql)

    def test_explicit_country_bypasses_language_allowlist(self) -> None:
        sql = _conds_sql(["JP"])
        self.assertNotIn("original_language", sql)
        self.assertIn("origin_country", sql)


class YearMaxExcludesUnknownYearTests(unittest.TestCase):
    def test_year_max_requires_known_year(self) -> None:
        """개봉연도 미상(0)이 "2000년 이전" 조건을 통과하지 않는다(Codex 리뷰 12-03)."""
        conds = ChatPgRepository(session=None)._hard_conds(None, None, 1999)
        self.assertIn("BETWEEN", " ".join(str(c) for c in conds))


class FallbackLabelTests(IsolatedAsyncioTestCase):
    """조건 매칭이 0건일 때 인기작 폴백의 라벨 (2026-12-03 "최신영화" 오답)."""

    async def _fallback_label(self, **filters: object) -> str:
        repo = ChatPgRepository(session=MagicMock())
        repo._movie_ids_by_titles = AsyncMock(return_value=set())  # type: ignore[method-assign]
        repo._movie_ids_by_tags = AsyncMock(return_value=(set(), set()))  # type: ignore[method-assign]
        repo._actor_names_in_text = AsyncMock(return_value=[])  # type: ignore[method-assign]
        repo._movie_ids_by_actors = AsyncMock(return_value=set())  # type: ignore[method-assign]
        repo._genres_for = AsyncMock(return_value={})  # type: ignore[method-assign]
        movie = SimpleNamespace(
            id=1,
            title="슈퍼맨",
            release_year=2025,
            rating=4.0,
            poster_url="",
            synopsis="",
            vote_count=1,
        )
        result = MagicMock()
        result.scalars.return_value.all.return_value = [movie]
        repo._session.execute = AsyncMock(return_value=result)
        items = await repo.search_tag_catalog(keywords=["최신영화"], limit=16, **filters)
        return items[0].match_type

    async def test_year_filter_fallback_is_hard_filter(self) -> None:
        self.assertEqual(await self._fallback_label(year_min=2025), "hard_filter")

    async def test_no_filter_fallback_stays_popular(self) -> None:
        self.assertEqual(await self._fallback_label(), "popular_fallback")


class NewestFirstOrderTests(IsolatedAsyncioTestCase):
    """ "최신·신작" 요청은 후보를 개봉 연도 최신순으로 뽑는다(2026-12-11 "최신영화"에 2025년작만)."""

    async def _order_sql(self, *, tag_ids: set[int], **kwargs: object) -> str:
        repo = ChatPgRepository(session=MagicMock())
        repo._movie_ids_by_titles = AsyncMock(return_value=set())  # type: ignore[method-assign]
        repo._movie_ids_by_tags = AsyncMock(return_value=(tag_ids, set()))  # type: ignore[method-assign]
        repo._actor_names_in_text = AsyncMock(return_value=[])  # type: ignore[method-assign]
        repo._movie_ids_by_actors = AsyncMock(return_value=set())  # type: ignore[method-assign]
        repo._genres_for = AsyncMock(return_value={})  # type: ignore[method-assign]
        result = MagicMock()
        result.scalars.return_value.all.return_value = []
        repo._session.execute = AsyncMock(return_value=result)
        await repo.search_tag_catalog(keywords=["공포"], limit=16, year_min=2025, **kwargs)
        return str(repo._session.execute.await_args_list[0].args[0]).split("ORDER BY", 1)[1]

    async def test_newest_first_orders_by_year_desc(self) -> None:
        for tag_ids in (set(), {1, 2}):  # 조건만 맞춘 인기작 경로 / 태그 매칭 경로
            with self.subTest(tag_ids=tag_ids):
                order = await self._order_sql(tag_ids=tag_ids, newest_first=True)
                self.assertTrue(order.strip().startswith("movies.release_year DESC"), order)

    async def test_default_order_unchanged(self) -> None:
        order = await self._order_sql(tag_ids={1, 2})
        self.assertFalse(order.strip().startswith("movies.release_year DESC"), order)


if __name__ == "__main__":
    unittest.main()
