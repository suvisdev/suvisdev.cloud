"""영화 RAG 색인 문서 형식 — 측정으로 고른 형식이 계약이다(2026-12-07, MOVA_RETRIEVAL_RUNLOG)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "apps") not in sys.path:
    sys.path.insert(0, str(ROOT / "apps"))

from mova.domain.services.movie_rag_document import movie_rag_content  # noqa: E402


class MovieRagContentTests(unittest.TestCase):
    def test_synopsis_first_then_fields_in_fixed_order(self) -> None:
        content = movie_rag_content(
            synopsis=" 소년이 우주로 떠난다. ",
            genres=["SF", "모험"],
            cast=["가", "나"],
            directors=["감독1"],
            release_year=2014,
        )
        self.assertEqual(
            content,
            "소년이 우주로 떠난다.\n장르: SF, 모험\n출연: 가, 나\n감독: 감독1\n개봉: 2014",
        )

    def test_keeps_first_five_cast_in_given_order(self) -> None:
        content = movie_rag_content(
            synopsis="줄거리", genres=[], cast=["주연", "B", "C", "D", "E", "여섯째"]
        )
        self.assertEqual(content, "줄거리\n출연: 주연, B, C, D, E")

    def test_missing_fields_leave_no_empty_lines(self) -> None:
        # KOFIC 경로: 줄거리·출연 없이 장르·감독만, 연도 미상은 0
        self.assertEqual(
            movie_rag_content(synopsis=None, genres=["드라마"], cast=[], directors=["감독"]),
            "장르: 드라마\n감독: 감독",
        )
        self.assertEqual(movie_rag_content(synopsis="  ", genres=[], cast=[], release_year=0), "")


if __name__ == "__main__":
    unittest.main()
