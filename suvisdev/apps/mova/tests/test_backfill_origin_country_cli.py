"""scripts/backfill_origin_country_cli.py — _backfill_one 유닛 테스트.

TMDB에 국가 정보가 없으면 `[]`를 적고, NULL·`[]` 로우는 다음 실행의 대상으로 남는다.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
if str(APPS) not in sys.path:
    sys.path.insert(0, str(APPS))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.backfill_origin_country_cli import _backfill_one, _parse_args  # noqa: E402


class ParseArgsTests(unittest.TestCase):
    def test_defaults_are_full_run(self) -> None:
        args = _parse_args([])
        self.assertIsNone(args.limit)
        self.assertFalse(args.dry_run)


class BackfillOneTests(unittest.IsolatedAsyncioTestCase):
    async def test_non_tmdb_slug_is_skipped_without_fetch(self) -> None:
        movies_repo = AsyncMock()
        catalog = AsyncMock()

        outcome = await _backfill_one(movies_repo, catalog, 1, "hand-curated", dry_run=False)

        self.assertEqual(outcome, "skipped")
        catalog.fetch_by_id.assert_not_awaited()
        movies_repo.update_origin_country.assert_not_awaited()

    async def test_writes_country_list(self) -> None:
        movies_repo = AsyncMock()
        catalog = AsyncMock()
        catalog.fetch_by_id.return_value = SimpleNamespace(origin_country=["US", "GB"])

        outcome = await _backfill_one(movies_repo, catalog, 1, "tmdb-550", dry_run=False)

        self.assertEqual(outcome, "succeeded")
        movies_repo.update_origin_country.assert_awaited_once_with(1, ["US", "GB"])

    async def test_empty_country_is_still_written(self) -> None:
        """TMDB가 빈 배열을 주면 그대로 적는다(None을 적지 않는다)."""
        movies_repo = AsyncMock()
        catalog = AsyncMock()
        catalog.fetch_by_id.return_value = SimpleNamespace(origin_country=[])

        outcome = await _backfill_one(movies_repo, catalog, 1, "tmdb-550", dry_run=False)

        self.assertEqual(outcome, "empty")
        movies_repo.update_origin_country.assert_awaited_once_with(1, [])

    async def test_dry_run_does_not_write(self) -> None:
        movies_repo = AsyncMock()
        catalog = AsyncMock()
        catalog.fetch_by_id.return_value = SimpleNamespace(origin_country=["KR"])

        outcome = await _backfill_one(movies_repo, catalog, 1, "tmdb-550", dry_run=True)

        self.assertEqual(outcome, "succeeded")
        movies_repo.update_origin_country.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()


class MissingTargetsQueryTests(unittest.IsolatedAsyncioTestCase):
    async def test_empty_array_rows_are_targets_too(self) -> None:
        """목록 수집이 `[]`로 적어 둔 영화(한국 영화 1,202편 전부)도 다시 조회 대상이어야 한다."""
        from unittest.mock import MagicMock

        from sqlalchemy.dialects import postgresql

        from mova.adapter.outbound.pg.movies_pg_repository import MoviesPgRepository

        session = AsyncMock()
        session.execute.return_value = MagicMock(__iter__=lambda self: iter([]))
        await MoviesPgRepository(session).list_missing_origin_country(limit=None)

        sql = str(session.execute.await_args.args[0].compile(dialect=postgresql.dialect()))
        self.assertIn("origin_country IS NULL OR movies.origin_country =", sql)

    async def test_json_null_rows_are_targets_too(self) -> None:
        """박스오피스 경로가 JSON `null`로 저장한 영화(12-14 6158편)도 다시 조회 대상이어야 한다."""
        from unittest.mock import MagicMock

        from sqlalchemy.dialects import postgresql

        from mova.adapter.outbound.pg.movies_pg_repository import MoviesPgRepository

        session = AsyncMock()
        session.execute.return_value = MagicMock(__iter__=lambda self: iter([]))
        await MoviesPgRepository(session).list_missing_origin_country(limit=None)

        sql = str(session.execute.await_args.args[0].compile(dialect=postgresql.dialect()))
        self.assertIn("jsonb_typeof(movies.origin_country) =", sql)
