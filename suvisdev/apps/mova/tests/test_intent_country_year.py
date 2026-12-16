"""intent_extraction의 국가·연도 추출 — Gemini 없이도 동작해야 한다.

골든셋 #9("2020년대 한국 액션")가 두 사이클 연속 실패한 원인이 인텐트 스키마에
국가·연도 필드가 아예 없었던 것이라(2026-08-07 조사), LLM 응답에 의존하지 않는
결정론적 추출 경로를 고정한다.
"""

from __future__ import annotations

import sys
import unittest
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
if str(APPS) not in sys.path:
    sys.path.insert(0, str(APPS))

from mova.adapter.outbound.llm.intent_extraction import (  # noqa: E402
    _guess_countries,
    _guess_year_range,
    build_search_filters,
)


class GuessCountriesTests(unittest.TestCase):
    def test_korean_aliases(self) -> None:
        for text in ("한국 영화", "국내 영화 추천", "우리나라 작품"):
            self.assertEqual(_guess_countries(text), ["KR"], text)

    def test_english_speaking_are_distinguished(self) -> None:
        """언어(en)로는 못 가르는 구분 — origin_country를 넣은 이유."""
        self.assertEqual(_guess_countries("영국 영화"), ["GB"])
        self.assertEqual(_guess_countries("미국 영화"), ["US"])

    def test_no_country_mentioned(self) -> None:
        self.assertEqual(_guess_countries("재밌는 액션 영화"), [])

    def test_country_name_inside_another_word_is_not_a_country(self) -> None:
        """그냥 포함 여부로 보면 "대만족"이 대만, "인도네시아"·"인도하는"이 인도가 됐다(12-15 점검)."""
        for text in (
            "가족 모두 대만족할 코미디",
            "인도네시아 공포영화",
            "길을 인도하는 감동 영화",
            "중국집 배경",
        ):
            self.assertEqual(_guess_countries(text), [], text)
        self.assertEqual(_guess_countries("ukulele 나오는 영화"), [])

    def test_country_with_particle_or_attached_word(self) -> None:
        cases = {
            "대만영화 추천": ["TW"],
            "인도 영화": ["IN"],
            "한국영화": ["KR"],
            "프랑스의 로맨스": ["FR"],
            "미국산 액션": ["US"],
            "헐리우드식 블록버스터": ["US"],
            "uk 드라마": ["GB"],
        }
        for text, want in cases.items():
            self.assertEqual(_guess_countries(text), want, text)


class GuessYearRangeTests(unittest.TestCase):
    def test_four_digit_decade(self) -> None:
        self.assertEqual(_guess_year_range("2020년대 액션"), (2020, 2029))

    def test_two_digit_decade_means_1900s(self) -> None:
        self.assertEqual(_guess_year_range("90년대 로맨스"), (1990, 1999))

    def test_single_year(self) -> None:
        self.assertEqual(_guess_year_range("2015년 영화"), (2015, 2015))

    def test_no_year(self) -> None:
        self.assertEqual(_guess_year_range("액션 영화"), (None, None))

    def test_era_vocab_maps_to_year_max(self) -> None:
        """ "클래식" 실사고(2026-08-28): 시대 어휘가 연도 조건이 안 돼 최신 인기작이
        나왔다 — 명시 연도 없는 시대 어휘는 상한 1999로 근사한다."""
        self.assertEqual(_guess_year_range("클래식 명작 처음 보는 사람용"), (None, 1999))
        self.assertEqual(_guess_year_range("고전 영화 추천"), (None, 1999))

    def test_explicit_decade_wins_over_era_vocab(self) -> None:
        self.assertEqual(_guess_year_range("90년대 클래식 명작"), (1990, 1999))

    def test_recent_vocab_maps_to_year_min(self) -> None:
        """ "최신영화 알려줘" 실사고(2026-09-02): 최신·신작이 연도 조건으로
        해석되지 않았다 — 클래식→year_max의 대칭으로 하한을 올해-1로 근사."""
        this_year = datetime.now(UTC).year
        self.assertEqual(_guess_year_range("최신영화 알려줘"), (this_year - 1, None))
        self.assertEqual(_guess_year_range("신작 뭐 나왔어"), (this_year - 1, None))

    def test_loose_recent_vocab_maps_to_wider_year_min(self) -> None:
        this_year = datetime.now(UTC).year
        self.assertEqual(_guess_year_range("최근 코미디 영화"), (this_year - 3, None))

    def test_explicit_year_wins_over_recent_vocab(self) -> None:
        self.assertEqual(_guess_year_range("2015년 최신 리마스터"), (2015, 2015))

    def test_real_release_year_requests(self) -> None:
        """운영 채팅에 나온 연도 질문(12-15 조회)은 모두 개봉 조건이다."""
        cases = {
            "2025년 한국 영화 추천해줘": (2025, 2025),
            "2026년 작품으로 알려줘": (2026, 2026),
            "2025년 체스 영화 추천해줘": (2025, 2025),
            "90년대 한국 코미디": (1990, 1999),
            "90년대 향수 나는 한국 영화": (1990, 1999),
            "2020년대 한국 액션 추천해줘": (2020, 2029),
            "2000년대 초반 한국 영화": (2000, 2009),
            "1999년작 스릴러": (1999, 1999),
        }
        for text, expected in cases.items():
            self.assertEqual(_guess_year_range(text), expected, text)

    def test_background_year_in_plot_is_not_release_year(self) -> None:
        """줄거리 속 배경 연도는 개봉 조건이 아니다 — 12-12 평가에서 정답 5건(빅토리 등)을 지웠다."""
        for text in (
            "1999년 거제를 배경으로 초보 치어리더들이 축구부를 응원하는 영화 제목이 뭐였지?",
            "1986년 경기도에서 연쇄살인범을 쫓는 시골 형사들 이야기, 영화 제목이 뭐였지?",
            "2045년 가상현실 오아시스에서 창시자가 숨겨둔 미션을 찾는 영화 뭐였더라",
            "1930년대 영국을 배경으로 부유한 가문의 딸과 의대생의 사랑 이야기였어요",
            "80년대 미국 고등학생 앞에 거대한 토끼가 나타나 세상의 끝을 알려주는 영화",
        ):
            self.assertEqual(_guess_year_range(text), (None, None), text)

    def test_year_in_movie_title_is_not_year_condition(self) -> None:
        """제목 속 연도(「1917」·「2012」·「블레이드 러너 2049」)는 "년"이 없어 조건이 아니다."""
        for text in (
            "1917 같은 전쟁 영화",
            "2012 같은 재난 영화",
            "블레이드 러너 2049 비슷한 영화",
        ):
            self.assertEqual(_guess_year_range(text), (None, None), text)


class BuildSearchFiltersTests(unittest.TestCase):
    def test_golden_set_9_shape(self) -> None:
        """LLM 응답이 비어도(parsed={}) 국가·연도·장르가 다 잡혀야 한다."""
        _, filters = build_search_filters("2020년대 한국 액션 영화 추천해줘", [], {})

        self.assertEqual(filters["must"]["countries"], ["KR"])
        self.assertEqual(filters["year_min"], 2020)
        self.assertEqual(filters["year_max"], 2029)
        self.assertIn("액션", filters["must"]["genres"])

    def test_newest_vocab_asks_for_newest_first(self) -> None:
        """ "최신영화 찾아줘"에 작년작만 나온 실사고(2026-12-11): 최신·신작은 최신 연도부터 채운다.
        "최근"(느슨한 3년)과 연도를 명시한 요청은 기존 정렬 그대로."""
        for message, expected in [
            ("최신영화 찾아줘", True),
            ("완전 최신 영화 찾아줘", True),
            ("신작 공포 영화", True),
            ("최근 코미디 영화", False),
            ("2015년 최신 리마스터", False),
            ("액션 영화 추천해줘", False),
        ]:
            with self.subTest(message=message):
                _, filters = build_search_filters(message, [], {})
                self.assertIs(filters["newest_first"], expected)

    def test_llm_supplied_country_is_kept(self) -> None:
        _, filters = build_search_filters(
            "영화 추천", [], {"must": {"countries": ["GB"], "actors": [], "genres": []}}
        )

        self.assertEqual(filters["must"]["countries"], ["GB"])

    def test_invalid_llm_country_code_is_dropped(self) -> None:
        """LLM이 지어낸 코드를 그대로 쿼리에 넣지 않는다."""
        _, filters = build_search_filters(
            "영화 추천", [], {"must": {"countries": ["ZZ", "korea"], "actors": [], "genres": []}}
        )

        self.assertEqual(filters["must"]["countries"], [])

    def test_classic_chip_gets_year_max(self) -> None:
        """제안 칩 원문이 그대로 들어와도 연도 상한이 잡혀 인기작 폴백에서
        recency-first 정렬 대신 클래식이 후보로 남는다."""
        _, filters = build_search_filters("클래식 명작 처음 보는 사람용", [], {})

        self.assertIsNone(filters["year_min"])
        self.assertEqual(filters["year_max"], 1999)

    def test_no_country_or_year_leaves_empty(self) -> None:
        _, filters = build_search_filters("재밌는 영화", [], {})

        self.assertEqual(filters["must"]["countries"], [])
        self.assertIsNone(filters["year_min"])
        self.assertIsNone(filters["year_max"])


class FillerWordBoundaryTests(unittest.TestCase):
    """문두 담화어 제거는 공백이 뒤따를 때만 — \\s*였을 때 "좀비 영화"의 "좀"이
    잘려 "비 영화"(rain)로 RAG·태그 검색이 전부 오염됐다(2026-09-02 실측,
    9/1 "좀비 recs=0" 사고의 진짜 뿌리)."""

    def _extract(self, message: str) -> dict:
        from mova.adapter.outbound.llm.intent_extraction import IntentExtractionService

        return IntentExtractionService().extract(message, [])

    def test_zombie_survives_leading_filler_strip(self) -> None:
        intent = self._extract("좀비 영화 추천해줘")
        self.assertIn("좀비", intent["keywords"])
        self.assertIn("좀비", intent["refined_query"])

    def test_standalone_filler_still_stripped(self) -> None:
        intent = self._extract("좀 신나는 영화 보여줘")
        self.assertNotIn("좀", intent["keywords"])
        self.assertTrue(intent["refined_query"].startswith("신나는"))

    def test_other_leading_fillers_unaffected(self) -> None:
        for message, kept in (
            ("지금 볼만한 스릴러", "스릴러"),
            ("오늘 기분전환용 코미디", "코미디"),
        ):
            intent = self._extract(message)
            self.assertIn(kept, intent["keywords"], message)


class StopwordTokenTests(unittest.TestCase):
    """문장 토큰에서도 불용어를 뺀다 — "영화"가 태그 "TV 영화"에 ILIKE로 걸려 분위기
    질의가 같은 TV 영화로 채워졌다(2026-09-28 repeated_titles 4건 전부)."""

    def _extract(self, message: str) -> dict:
        from mova.adapter.outbound.llm.intent_extraction import IntentExtractionService

        return IntentExtractionService().extract(message, [])

    def test_generic_words_dropped(self) -> None:
        for message in ("비 오는 날 어울리는 영화", "송강호 나오는 영화", "한국 액션 영화 추천"):
            keywords = self._extract(message)["keywords"]
            for word in ("영화", "나오는", "추천"):
                self.assertNotIn(word, keywords, message)

    def test_content_words_kept(self) -> None:
        keywords = self._extract("좀비 영화 추천해줘")["keywords"]
        self.assertIn("좀비", keywords)
        self.assertIn("송강호", self._extract("송강호 나오는 영화")["keywords"])


class RefinedQueryLengthTests(unittest.TestCase):
    def test_long_question_is_not_cut_at_40_chars(self) -> None:
        """긴 줄거리 질문의 뒷부분도 검색어에 남는다(2026-12-11 측정 — 40자 자르기 삭제)."""
        from mova.adapter.outbound.llm.intent_extraction import IntentExtractionService

        message = "시력을 잃어가는 사진작가가 마지막으로 찍고 싶은 사람을 찾아 고향으로 돌아가는 이야기였는데 제목이 뭐였지"
        refined = IntentExtractionService().extract(message, history=[])["refined_query"]
        self.assertGreater(len(message), 40)
        self.assertIn("고향으로 돌아가는 이야기", refined)


if __name__ == "__main__":
    unittest.main()
