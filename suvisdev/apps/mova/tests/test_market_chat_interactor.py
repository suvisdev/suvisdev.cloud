from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

ROOT = Path(__file__).resolve().parents[3]
APPS = ROOT / "apps"
if str(APPS) not in sys.path:
    sys.path.insert(0, str(APPS))

from mova.adapter.inbound.api.schemas.market_chat_schema import (  # noqa: E402
    MovaChatRecommendationSchema,
    MovaChatRequest,
)
from mova.adapter.inbound.api.schemas.studio_search_schema import (  # noqa: E402
    MovaSearchItemSchema,
)
from mova.app.use_cases.market_chat_interactor import (  # noqa: E402
    _GENERAL_CHAT_SYSTEM_PROMPT,
    ChatInteractor,
    _quality_floor,
)
from ontology.app.dtos.mycroft_dto import MycroftAnswerDto  # noqa: E402


def _build_interactor(
    *, classifier_destination: str
) -> tuple[ChatInteractor, AsyncMock, AsyncMock]:
    repo = AsyncMock()
    repo.save_chat.return_value = 1
    classifier = AsyncMock()
    classifier.classify.return_value = (classifier_destination, [])
    general = AsyncMock()
    general.ask.return_value = MycroftAnswerDto(text="답변입니다.")

    interactor = ChatInteractor(
        repository=repo,
        recommender=AsyncMock(),
        preferences=AsyncMock(),
        hub_rag=AsyncMock(),
        classifier=classifier,
        general=general,
    )
    return interactor, repo, general


class ChatInteractorGeneralRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_general_destination_calls_mycroft_with_system_prompt(self) -> None:
        interactor, _repo, general = _build_interactor(classifier_destination="general")
        request = MovaChatRequest(message="오늘 기분 어때?", history=[])

        response = await interactor.chat(request)

        general.ask.assert_awaited_once()
        command = general.ask.await_args.args[0]
        self.assertEqual(command.system, _GENERAL_CHAT_SYSTEM_PROMPT)
        self.assertTrue(command.system)
        self.assertEqual(response.reply, "답변입니다.")
        self.assertEqual(response.recommendations, [])

    async def test_general_llm_failure_degrades_to_honest_notice(self) -> None:
        """Gemini 429/장애가 500으로 새지 않고 정직한 안내 200으로 강등된다
        (2026-09-03 실측: "안녕" → 쿼터 429 → HubRagError 미포착 → 500)."""
        from ontology.app.ports.output.hub_rag_errors import HubRagError

        interactor, repo, general = _build_interactor(classifier_destination="general")
        general.ask.side_effect = HubRagError("쿼터 초과", status_code=429)

        response = await interactor.chat(MovaChatRequest(message="안녕", history=[]))

        self.assertIn("잠시", response.reply)
        self.assertEqual(response.recommendations, [])
        repo.save_chat.assert_awaited_once()  # 안내도 대화 기록은 남긴다

    async def test_general_includes_recent_history_in_question(self) -> None:
        """불만·후속 발화가 맥락 없이 인사말로 답변되던 것 방지(2026-08-26) —
        히스토리가 있으면 [이전 대화] 블록으로 질문에 인라인된다."""
        interactor, _repo, general = _build_interactor(classifier_destination="general")
        request = MovaChatRequest(
            message="똑같은 말 반복하지마",
            history=[
                {"role": "user", "content": "코미디 추천해줘"},
                {"role": "assistant", "content": "명작 코미디를 추천해 드릴게요."},
            ],
        )

        await interactor.chat(request)

        command = general.ask.await_args.args[0]
        self.assertIn("[이전 대화]", command.question)
        self.assertIn("코미디 추천해줘", command.question)
        self.assertIn(
            "[현재 발화]\n<<<USER_INPUT>>>똑같은 말 반복하지마<<<END_USER_INPUT>>>",
            command.question,
        )

    async def test_general_without_history_sends_fenced_message(self) -> None:
        """사용자 말은 구분자로 감싼다 — 감싸지 않으면 구분자 흉내 지시를 따랐다(12-12 하네스)."""
        interactor, _repo, general = _build_interactor(classifier_destination="general")
        request = MovaChatRequest(message="안녕", history=[])

        await interactor.chat(request)

        self.assertEqual(
            general.ask.await_args.args[0].question, "<<<USER_INPUT>>>안녕<<<END_USER_INPUT>>>"
        )

    async def test_crud_destination_also_calls_mycroft_with_system_prompt(self) -> None:
        """ea167b5에서 crud도 general과 동일 처리로 통합된 구조를 유지하는지 확인."""
        interactor, _repo, general = _build_interactor(classifier_destination="crud")
        request = MovaChatRequest(message="이 리뷰 삭제해줘", history=[])

        await interactor.chat(request)

        general.ask.assert_awaited_once()
        command = general.ask.await_args.args[0]
        self.assertEqual(command.system, _GENERAL_CHAT_SYSTEM_PROMPT)


class ChatInteractorSearchTagCatalogTests(unittest.IsolatedAsyncioTestCase):
    """rag 경로에서 search_filters.must/similar_to의 actors가 search_tag_catalog로
    전달되는지 확인(2026-08-06 search_tag_catalog 개선 — 배우 매칭 지원)."""

    def _build(
        self,
        *,
        must_actors: list[str],
        similar_actors: list[str] | None = None,
        countries: list[str] | None = None,
        years: tuple[int | None, int | None] = (None, None),
    ) -> tuple[ChatInteractor, AsyncMock]:
        repo = AsyncMock()
        repo.save_chat.return_value = 1
        repo.search_tag_catalog.return_value = []
        classifier = AsyncMock()
        classifier.classify.return_value = ("rag", [])
        hub_rag = AsyncMock()
        hub_rag.search_movies.return_value = []

        recommender = AsyncMock()
        recommender.extract_intent = Mock(
            return_value={
                "refined_query": "테스트",
                "keywords": ["코미디", "전지현"],
                "intent_type": "filter_and",
                "search_filters": {
                    "must": {
                        "actors": must_actors,
                        "genres": ["코미디"],
                        "keywords": [],
                        "countries": countries or [],
                    },
                    "similar_to": {"actors": similar_actors or []},
                    "year_min": years[0],
                    "year_max": years[1],
                },
            }
        )
        recommender.generate_recommendation.return_value = ("답변입니다.", [])

        interactor = ChatInteractor(
            repository=repo,
            recommender=recommender,
            preferences=AsyncMock(),
            hub_rag=hub_rag,
            classifier=classifier,
            general=AsyncMock(),
        )
        return interactor, repo

    async def test_must_actors_forwarded_to_search_tag_catalog(self) -> None:
        interactor, repo = self._build(must_actors=["전지현"])
        request = MovaChatRequest(message="전지현 나오는 코미디", history=[])

        await interactor.chat(request)

        repo.search_tag_catalog.assert_awaited_once()
        args, kwargs = repo.search_tag_catalog.await_args
        self.assertEqual(args[0], ["코미디", "전지현"])
        self.assertEqual(kwargs["limit"], 16)
        self.assertEqual(kwargs["actor_names"], ["전지현"])

    async def test_similar_to_actors_also_forwarded(self) -> None:
        interactor, repo = self._build(must_actors=[], similar_actors=["송강호"])
        request = MovaChatRequest(message="송강호랑 비슷한 배우 영화", history=[])

        await interactor.chat(request)

        kwargs = repo.search_tag_catalog.await_args.kwargs
        self.assertEqual(kwargs["actor_names"], ["송강호"])

    async def test_countries_and_year_range_forwarded(self) -> None:
        """골든셋 #9 — 국가·연도가 후보 쿼리까지 전달돼야 한다(2026-08-07)."""
        interactor, repo = self._build(must_actors=[], countries=["KR"], years=(2020, 2029))
        request = MovaChatRequest(message="2020년대 한국 액션", history=[])

        await interactor.chat(request)

        kwargs = repo.search_tag_catalog.await_args.kwargs
        self.assertEqual(kwargs["countries"], ["KR"])
        self.assertEqual(kwargs["year_min"], 2020)
        self.assertEqual(kwargs["year_max"], 2029)


class ChatInteractorRagTagUnionTests(unittest.IsolatedAsyncioTestCase):
    """RAG 히트가 있어도 태그 실매칭이 있으면 합집합으로 후보를 넓힌다
    (2026-09-01 실측 갭 — "좀비 영화"에서 무관 시맨틱 히트가 태그 검색을 가림)."""

    def _build(
        self,
        *,
        rag_hits: list[Mock],
        tag_items: list[MovaSearchItemSchema],
        year_min: int | None = None,
        year_valid_ids: set[int] | None = None,
    ) -> tuple[ChatInteractor, AsyncMock, AsyncMock]:
        repo = AsyncMock()
        repo.save_chat.return_value = 1
        repo.search_tag_catalog.return_value = tag_items
        # 연도 필터가 있을 때 RAG 히트 재검증 결과(2026-09-03) — 기본은 전부 탈락
        repo.filter_movie_ids_by_year.return_value = year_valid_ids or set()
        classifier = AsyncMock()
        classifier.classify.return_value = ("rag", [])
        hub_rag = AsyncMock()
        hub_rag.search_movies.return_value = rag_hits

        recommender = AsyncMock()
        recommender.extract_intent = Mock(
            return_value={
                "refined_query": "좀비 영화",
                "keywords": ["좀비"],
                "intent_type": "mood",
                "search_filters": {
                    "must": {"actors": [], "genres": [], "keywords": [], "countries": []},
                    "similar_to": {"actors": []},
                    "year_min": year_min,
                    "year_max": None,
                },
            }
        )
        recommender.generate_recommendation.return_value = ("답변입니다.", [])

        interactor = ChatInteractor(
            repository=repo,
            recommender=recommender,
            preferences=AsyncMock(),
            hub_rag=hub_rag,
            classifier=classifier,
            general=AsyncMock(),
        )
        return interactor, repo, recommender

    @staticmethod
    def _tag_item(movie_id: str, title: str, match_type: str) -> MovaSearchItemSchema:
        return MovaSearchItemSchema(
            id=movie_id,
            title=title,
            year="2016",
            rating=4.0,
            poster="",
            match_type=match_type,
        )

    async def test_real_tag_matches_come_first_with_dedup(self) -> None:
        rag_hits = [
            Mock(source_ref="1", title="비와 당신의 이야기"),
            Mock(source_ref="3", title="무관 시맨틱"),
        ]
        tag_items = [
            self._tag_item("2", "부산행", "keyword"),
            self._tag_item("1", "비와 당신의 이야기", "keyword"),  # RAG와 중복
        ]
        interactor, repo, recommender = self._build(rag_hits=rag_hits, tag_items=tag_items)

        await interactor.chat(MovaChatRequest(message="좀비 영화 추천해줘", history=[]))

        # 태그 검색은 mood 확장 없이 원시 키워드로 호출된다
        self.assertEqual(repo.search_tag_catalog.await_args.args[0], ["좀비"])
        catalog = recommender.generate_recommendation.await_args.kwargs["tag_catalog"]
        # 태그 실매칭 우선, 중복 시맨틱("1")은 제거되고 나머지 시맨틱이 뒤에 붙는다
        self.assertEqual([c.id for c in catalog], ["2", "1", "3"])
        self.assertEqual(catalog[0].match_type, "keyword")
        self.assertEqual(catalog[2].match_type, "semantic")

    async def test_semantic_hits_are_described_from_db(self) -> None:
        """제목뿐인 RAG 히트를 연도·줄거리·투표 수로 채운다 — DB에 없는 히트는 그대로(2026-09-28)."""
        rag_hits = [
            Mock(source_ref="1", title="이터널 선샤인"),
            Mock(source_ref="7", title="없는 작품"),
        ]
        interactor, repo, recommender = self._build(rag_hits=rag_hits, tag_items=[])
        repo.get_catalog_items.return_value = [
            MovaSearchItemSchema(
                id="1",
                title="이터널 선샤인",
                year="2004",
                rating=4.2,
                poster="",
                match_type="semantic",
                summary="헤어진 연인의 기억을 지우는 이야기.",
                vote_count=900,
            )
        ]

        await interactor.chat(MovaChatRequest(message="잔잔한 영화", history=[]))

        repo.get_catalog_items.assert_awaited_once_with([1, 7])
        catalog = recommender.generate_recommendation.await_args.kwargs["tag_catalog"]
        self.assertEqual([c.id for c in catalog], ["1", "7"])
        self.assertEqual(catalog[0].year, "2004")
        self.assertEqual(catalog[1].year, "")  # DB에 없으면 원래 히트 유지

    @staticmethod
    def _voted(movie_id: str, votes: int) -> MovaSearchItemSchema:
        return MovaSearchItemSchema(
            id=movie_id,
            title=f"작품{movie_id}",
            year="2020",
            rating=3.5,
            poster="",
            match_type="keyword",
            vote_count=votes,
        )

    async def _catalog_for(self, tag_items: list[MovaSearchItemSchema]) -> list[str]:
        interactor, _repo, recommender = self._build(rag_hits=[], tag_items=tag_items)
        await interactor.chat(MovaChatRequest(message="좀비 영화", history=[]))
        return [c.id for c in recommender.generate_recommendation.await_args.kwargs["tag_catalog"]]

    async def test_condition_recommend_keeps_low_vote_candidates(self) -> None:
        """조건 추천은 투표 적은 후보를 빼지도 뒤로 보내지도 않는다 — 품질 하한이 투표 4~26건인 신작 정답을
        후보에서 빼고 있었다(2026-12-11 측정, ADR-0050)."""
        items = [self._voted("0", 3)] + [self._voted(str(i), 100 + i) for i in range(1, 6)]
        self.assertEqual(await self._catalog_for(items), ["0", "1", "2", "3", "4", "5"])

    async def test_model_sees_every_candidate_it_may_pick(self) -> None:
        """후보는 프롬프트에 싣는 12편까지만 넘긴다 — 16편을 넘기고 12편만 보여 주면 모델이 못 본 영화도
        허용 id에 남았다(2026-12-11 규칙 전수 조사)."""
        items = [self._voted(str(i), 100) for i in range(1, 17)]
        self.assertEqual(await self._catalog_for(items), [str(i) for i in range(1, 13)])

    def test_quality_floor_moves_low_votes_back_when_few_solid(self) -> None:
        """취향·유사 추천에 남은 품질 하한: 투표 30 이상이 5편 미만이면 미만은 뒤로만(추천 기준 §2-2)."""
        items = [
            self._voted("1", 0),
            self._voted("2", 500),
            self._voted("3", 29),
            self._voted("4", 30),
        ]
        self.assertEqual([c.id for c in _quality_floor(items)], ["2", "4", "1", "3"])

    def test_quality_floor_drops_low_votes_when_enough_solid(self) -> None:
        """투표 30 이상이 5편 이상이면 미만은 뺀다(2026-09-28 사용자 결정)."""
        items = [self._voted("0", 3)] + [self._voted(str(i), 100 + i) for i in range(1, 6)]
        self.assertEqual([c.id for c in _quality_floor(items)], ["1", "2", "3", "4", "5"])

    @staticmethod
    def _titled(movie_id: str, title: str) -> MovaSearchItemSchema:
        return MovaSearchItemSchema(
            id=movie_id,
            title=title,
            year="2020",
            rating=3.5,
            poster="",
            match_type="keyword",
            vote_count=100,
        )

    async def test_one_candidate_per_series(self) -> None:
        """같은 시리즈는 앞선 1편만 — "마동석 액션"에 범죄도시·범죄도시 3이 같이 나가던 것(§2-3)."""
        items = [
            self._titled("1", "범죄도시"),
            self._titled("2", "범죄도시 3"),
            self._titled("3", "악인전"),
            self._titled("4", "나쁜 녀석들: 포에버"),
            self._titled("5", "나쁜 녀석들"),
        ]
        self.assertEqual(await self._catalog_for(items), ["1", "3", "4"])

    async def test_series_request_keeps_series(self) -> None:
        """ "○○ 시리즈" 요청은 시리즈가 곧 조건이라 묶지 않는다."""
        items = [self._titled("1", "범죄도시"), self._titled("2", "범죄도시 3")]
        interactor, _repo, recommender = self._build(rag_hits=[], tag_items=items)
        await interactor.chat(MovaChatRequest(message="범죄도시 시리즈 추천해줘", history=[]))
        catalog = recommender.generate_recommendation.await_args.kwargs["tag_catalog"]
        self.assertEqual([c.id for c in catalog], ["1", "2"])

    async def test_actor_matches_exclude_semantic_tail(self) -> None:
        """배우 매칭이 받쳐주면 시맨틱 꼬리를 섞지 않는다.

        2026-09-22 실측: "송강호 나오는 영화"가 변호인(정답) 뒤에 RAG 꼬리로 들어온
        궁합·천년여우 구미호를 LoRA가 골랐다 — DB 확인 결과 둘 다 송강호 미출연.
        배우 DB 출연작이 24~36편이라 결정론 후보만으로 상한이 찬다.
        """
        rag_hits = [
            Mock(source_ref="9", title="궁합"),
            Mock(source_ref="8", title="천년여우 구미호"),
        ]
        tag_items = [
            self._tag_item("1", "변호인", "actor"),
            self._tag_item("2", "기생충", "actor"),
        ]
        interactor, _repo, recommender = self._build(rag_hits=rag_hits, tag_items=tag_items)

        await interactor.chat(MovaChatRequest(message="송강호 나오는 영화", history=[]))

        catalog = recommender.generate_recommendation.await_args.kwargs["tag_catalog"]
        self.assertEqual([c.id for c in catalog], ["1", "2"])
        self.assertTrue(all(c.match_type == "actor" for c in catalog))

    async def test_popular_fallback_tag_results_discarded(self) -> None:
        """태그 실매칭이 없으면(popular_fallback) 합치지 않는다 — 순수 mood 질의는
        현행(RAG 단독) 유지."""
        rag_hits = [Mock(source_ref="1", title="식객")]
        tag_items = [self._tag_item("9", "인기작", "popular_fallback")]
        interactor, _repo, recommender = self._build(rag_hits=rag_hits, tag_items=tag_items)

        await interactor.chat(MovaChatRequest(message="요리 소재 영화", history=[]))

        catalog = recommender.generate_recommendation.await_args.kwargs["tag_catalog"]
        self.assertEqual([c.id for c in catalog], ["1"])

    async def test_watched_movies_are_excluded_for_logged_in_user(self) -> None:
        """ "봤어요"로 표시한 영화는 후보에서 빠진다 — 본 영화를 또 추천하지 않는다(2026-09-28).
        비로그인은 조회 자체를 하지 않는다."""
        rag_hits = [Mock(source_ref="1", title="본 영화"), Mock(source_ref="2", title="안 본 영화")]
        interactor, repo, recommender = self._build(rag_hits=rag_hits, tag_items=[])
        repo.get_watched_movie_ids.return_value = {"1"}

        await interactor.chat(MovaChatRequest(message="좀비 영화", history=[], user_id=42))

        catalog = recommender.generate_recommendation.await_args.kwargs["tag_catalog"]
        self.assertEqual([c.id for c in catalog], ["2"])
        repo.get_watched_movie_ids.assert_awaited_once_with(42)

        interactor2, repo2, recommender2 = self._build(rag_hits=rag_hits, tag_items=[])
        await interactor2.chat(MovaChatRequest(message="좀비 영화", history=[]))
        repo2.get_watched_movie_ids.assert_not_awaited()
        self.assertEqual(
            [c.id for c in recommender2.generate_recommendation.await_args.kwargs["tag_catalog"]],
            ["1", "2"],
        )

    async def test_hard_filter_items_join_when_year_filter_present(self) -> None:
        """연도 하드 필터를 SQL로 만족한 인기작(hard_filter)도 합류한다(2026-09-02
        "최신영화 알려줘" 실사고): hub에 연도 메타데이터가 없어 시맨틱 히트는
        하드 필터를 못 지키는데, popular_fallback은 그 조건을 SQL로 만족한
        인기작이라 무관 시맨틱보다 정확하다."""
        rag_hits = [Mock(source_ref="1", title="작년에 봤던 새")]
        tag_items = [
            self._tag_item("9", "2026 신작 A", "hard_filter"),
            self._tag_item("8", "2026 신작 B", "hard_filter"),
        ]
        interactor, _repo, recommender = self._build(
            rag_hits=rag_hits, tag_items=tag_items, year_min=2025
        )

        await interactor.chat(MovaChatRequest(message="최신영화 알려줘", history=[]))

        catalog = recommender.generate_recommendation.await_args.kwargs["tag_catalog"]
        # 연도 위반 시맨틱("작년에 봤던 새")은 재검증에서 탈락한다(2026-09-03) —
        # 연도 충족 popular_fallback만 남는 게 이 테스트의 취지와 정합.
        self.assertEqual([c.id for c in catalog], ["9", "8"])

    async def test_year_filter_drops_violating_semantic_hits(self) -> None:
        """연도 하드 필터가 있으면 RAG 히트를 movies.release_year로 재검증한다
        (2026-09-03 "클래식 명작 처음 보는 사람용" 실사고, trace=f4552cee:
        year_max=1999 요청에 2003·2007년작 시맨틱이 유입돼 '식객' 무관 픽)."""
        rag_hits = [
            Mock(source_ref="1", title="식객"),  # 2007 — 위반
            Mock(source_ref="2", title="시네마 천국"),  # 1988 — 통과
        ]
        tag_items = [self._tag_item("9", "1999 인기작", "hard_filter")]
        interactor, repo, recommender = self._build(
            rag_hits=rag_hits,
            tag_items=tag_items,
            year_min=1999,  # has_hard_filter 발동용 — 검증 대상은 재검증 호출 자체
            year_valid_ids={2},
        )

        await interactor.chat(MovaChatRequest(message="클래식 명작", history=[]))

        repo.filter_movie_ids_by_year.assert_awaited_once()
        self.assertEqual(repo.filter_movie_ids_by_year.await_args.args[0], [1, 2])
        catalog = recommender.generate_recommendation.await_args.kwargs["tag_catalog"]
        self.assertEqual([c.id for c in catalog], ["9", "2"])

    async def test_no_year_filter_skips_revalidation(self) -> None:
        """연도 조건이 없는 질의(좀비 등)는 재검증 경로를 아예 안 탄다."""
        rag_hits = [Mock(source_ref="1", title="부산행")]
        interactor, repo, recommender = self._build(rag_hits=rag_hits, tag_items=[])

        await interactor.chat(MovaChatRequest(message="좀비 영화 추천해줘", history=[]))

        repo.filter_movie_ids_by_year.assert_not_awaited()
        catalog = recommender.generate_recommendation.await_args.kwargs["tag_catalog"]
        self.assertEqual([c.id for c in catalog], ["1"])

    async def test_union_has_tag_head_10_then_semantic_within_prompt_cap(self) -> None:
        rag_hits = [Mock(source_ref=str(i), title=f"시맨틱{i}") for i in range(8)]
        tag_items = [self._tag_item(str(100 + i), f"태그{i}", "keyword") for i in range(16)]
        interactor, _repo, recommender = self._build(rag_hits=rag_hits, tag_items=tag_items)

        await interactor.chat(MovaChatRequest(message="좀비 영화 추천해줘", history=[]))

        catalog = recommender.generate_recommendation.await_args.kwargs["tag_catalog"]
        self.assertEqual(len(catalog), 12)
        # 태그 상한 10 + 시맨틱 보충 — 프롬프트에 싣는 12편까지
        self.assertEqual([c.id for c in catalog[:10]], [str(100 + i) for i in range(10)])
        self.assertEqual([c.id for c in catalog[10:]], [str(i) for i in range(2)])


class ChatInteractorHistoryForwardTests(unittest.IsolatedAsyncioTestCase):
    """extract_intent에 대화 history가 함께 전달되는지 확인
    — 후속 발화가 이전 조건을 삼키는 문제 대응(2026-08-14)."""

    async def test_history_passed_to_extract_intent(self) -> None:
        repo = AsyncMock()
        repo.save_chat.return_value = 1
        repo.search_tag_catalog.return_value = []
        classifier = AsyncMock()
        classifier.classify.return_value = ("rag", [])
        hub_rag = AsyncMock()
        hub_rag.search_movies.return_value = []

        recommender = AsyncMock()
        recommender.extract_intent = Mock(
            return_value={
                "refined_query": "테스트",
                "keywords": [],
                "intent_type": "mood",
                "search_filters": {
                    "must": {"actors": [], "genres": [], "keywords": [], "countries": []},
                    "similar_to": {"actors": []},
                    "year_min": None,
                    "year_max": None,
                },
            }
        )
        recommender.generate_recommendation.return_value = ("답변", [])

        interactor = ChatInteractor(
            repository=repo,
            recommender=recommender,
            preferences=AsyncMock(),
            hub_rag=hub_rag,
            classifier=classifier,
            general=AsyncMock(),
        )
        history = [
            {"role": "user", "content": "코미디 영화 추천해줘"},
            {"role": "assistant", "content": "골라봤어요."},
        ]
        await interactor.chat(MovaChatRequest(message="최근영화로", history=history))

        recommender.extract_intent.assert_called_once()
        args, kwargs = recommender.extract_intent.call_args
        self.assertEqual(args[0], "최근영화로")
        # history는 두 번째 positional 또는 kw로 전달되어야 함
        passed_history = args[1] if len(args) > 1 else kwargs.get("history")
        self.assertEqual(passed_history, history)


class ChatInteractorTasteRerankTests(unittest.IsolatedAsyncioTestCase):
    """taste vector cosine 재정렬 — 5개 어댑터 공통 경로라 인터랙터에서 검증.

    (a) taste vector 있음 → cosine 순으로 재정렬(순서 뒤바뀜 실측)
    (b) taste vector 없음(리뷰 없는 유저) → LLM 원 순서 유지, movies port 미호출
    (c) user_id None(비로그인) → taste·movies port 둘 다 미호출, LLM 원 순서 유지
    """

    def _rec(self, movie_id: int, title: str) -> MovaChatRecommendationSchema:
        return MovaChatRecommendationSchema(
            id=f"tmdb-{movie_id}",
            movie_id=movie_id,
            title=title,
            poster="",
            synopsis="",
            platform=None,
            hook="",
        )

    def _build(
        self, *, recs: list[MovaChatRecommendationSchema], with_taste_ports: bool = True
    ) -> tuple[ChatInteractor, AsyncMock, AsyncMock]:
        repo = AsyncMock()
        repo.save_chat.return_value = 1
        repo.search_tag_catalog.return_value = []
        classifier = AsyncMock()
        classifier.classify.return_value = ("rag", [])
        hub_rag = AsyncMock()
        hub_rag.search_movies.return_value = []
        recommender = AsyncMock()
        recommender.extract_intent = Mock(
            return_value={
                "refined_query": "테스트",
                "keywords": [],
                "intent_type": "mood",
                "search_filters": {
                    "must": {"actors": [], "genres": [], "keywords": [], "countries": []},
                    "similar_to": {"actors": []},
                    "year_min": None,
                    "year_max": None,
                },
            }
        )
        recommender.generate_recommendation.return_value = ("답변", recs)

        taste_repo = AsyncMock() if with_taste_ports else None
        movies_repo = AsyncMock() if with_taste_ports else None

        interactor = ChatInteractor(
            repository=repo,
            recommender=recommender,
            preferences=AsyncMock(),
            hub_rag=hub_rag,
            classifier=classifier,
            general=AsyncMock(),
            movies=movies_repo,
            taste_vectors=taste_repo,
        )
        return interactor, taste_repo, movies_repo

    async def test_taste_vector_present_reorders_recs(self) -> None:
        # 3편: taste vector와 정확히 일치하는 두 번째 rec을 앞으로 보내야 함.
        recs = [
            self._rec(101, "A"),
            self._rec(202, "B (best match)"),
            self._rec(303, "C"),
        ]
        interactor, taste_repo, movies_repo = self._build(recs=recs)
        taste_repo.get_taste_vector.return_value = [1.0, 0.0, 0.0]
        movies_repo.list_embeddings_by_ids.return_value = {
            101: [0.5, 0.5, 0.0],  # cosine ≈ 0.707
            202: [1.0, 0.0, 0.0],  # cosine = 1.0
            303: [0.0, 1.0, 0.0],  # cosine = 0.0
        }

        response = await interactor.chat(MovaChatRequest(message="추천", history=[], user_id=42))

        # movie_id 순서: 202(가장 유사) → 101 → 303
        actual = [r.movie_id for r in response.recommendations]
        self.assertEqual(actual, [202, 101, 303])
        # save_picks 순서도 재정렬 결과와 일치해야 저장·화면이 어긋나지 않음
        picks_kwargs = interactor._repo.save_picks.await_args.kwargs
        saved_movie_ids = [r.movie_id for r in picks_kwargs["recommendations"]]
        self.assertEqual(saved_movie_ids, [202, 101, 303])

    async def test_save_chat_stores_llm_reply(self) -> None:
        # 운영 응답을 학습 자료로 모으려면 LLM이 쓴 intro가 chat에 남아야 한다(2026-09-22).
        interactor, taste_repo, _ = self._build(recs=[self._rec(101, "A")])
        taste_repo.get_taste_vector.return_value = None

        await interactor.chat(MovaChatRequest(message="추천", history=[], user_id=42))

        repo = interactor._repo
        self.assertEqual(repo.save_chat.await_args.kwargs["reply"], "답변")

    async def test_already_shown_movie_is_neither_shown_nor_saved(self) -> None:
        # 2차 안전망이 저장 뒤에 돌아 카드에 안 나간 영화가 mova_picks에 들어갔다(12-15 점검).
        recs = [self._rec(101, "A"), self._rec(202, "본 영화"), self._rec(303, "C")]
        interactor, taste_repo, _ = self._build(recs=recs)
        taste_repo.get_taste_vector.return_value = None
        interactor._repo.get_watched_movie_ids.return_value = [202]

        response = await interactor.chat(MovaChatRequest(message="추천", history=[], user_id=42))

        shown = [r.movie_id for r in response.recommendations]
        saved = [
            r.movie_id for r in interactor._repo.save_picks.await_args.kwargs["recommendations"]
        ]
        self.assertEqual(shown, [101, 303])
        self.assertEqual(saved, shown)

    async def test_taste_vector_missing_keeps_original_order(self) -> None:
        # 로그인 유저지만 리뷰 0건이라 taste vector = None → 재정렬 스킵.
        recs = [self._rec(101, "A"), self._rec(202, "B"), self._rec(303, "C")]
        interactor, taste_repo, movies_repo = self._build(recs=recs)
        taste_repo.get_taste_vector.return_value = None

        response = await interactor.chat(MovaChatRequest(message="추천", history=[], user_id=42))

        self.assertEqual([r.movie_id for r in response.recommendations], [101, 202, 303])
        # taste vector가 없으면 movies embeddings 페치 자체를 건너뜀
        movies_repo.list_embeddings_by_ids.assert_not_awaited()

    async def test_anonymous_user_skips_taste_lookup(self) -> None:
        # 비로그인: taste·movies port가 주입돼 있어도 호출조차 안 함.
        recs = [self._rec(101, "A"), self._rec(202, "B"), self._rec(303, "C")]
        interactor, taste_repo, movies_repo = self._build(recs=recs)

        response = await interactor.chat(MovaChatRequest(message="추천", history=[]))

        self.assertEqual([r.movie_id for r in response.recommendations], [101, 202, 303])
        taste_repo.get_taste_vector.assert_not_awaited()
        movies_repo.list_embeddings_by_ids.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()


class ChatRequestLimitTests(unittest.TestCase):
    """공개 채팅 요청 길이 상한 — 메시지·history 개수·history 항목 본문(12-15 점검)."""

    def test_over_long_inputs_are_rejected(self) -> None:
        from pydantic import ValidationError

        for bad in (
            {"message": "가" * 2001},
            {"message": "q", "history": [{"role": "user", "content": "x"}] * 21},
        ):
            with self.assertRaises(ValidationError):
                MovaChatRequest(**bad)

    def test_long_history_content_is_cut_not_rejected(self) -> None:
        # 거절하면 저장된 긴 답이 든 대화는 다음 질문마다 422가 된다(12-16 Codex)
        req = MovaChatRequest(message="q", history=[{"role": "assistant", "content": "x" * 5000}])
        self.assertEqual(len(req.history_dicts()[0]["content"]), 4000)
