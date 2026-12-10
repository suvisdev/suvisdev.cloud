"""줄임말·유행어 사전 — 후보 찾기와 이해 단계 연결(ADR-0047)."""

import asyncio
from unittest.mock import AsyncMock

from mova.adapter.inbound.api.schemas.market_chat_schema import MovaChatRequest
from mova.adapter.outbound.llm.exaone_chat_understanding_adapter import clean_search
from mova.app.dtos.chat_understanding_dto import VerifiedSlots
from mova.app.use_cases.market_chat_interactor import ChatInteractor
from mova.domain.services.term_glossary import find_terms, render_terms


def _names(text: str) -> list[str]:
    return [t.term for t in find_terms(text)]


def test_finds_slang_with_particles_and_endings() -> None:
    assert _names("야르한 영화 추천해줘") == ["야르"]
    assert _names("킹받는 악역 나오는 영화") == ["킹받다"]
    assert _names("고구마 전개 없는 사이다 복수극") == ["고구마", "사이다"]


def test_plain_request_has_no_terms() -> None:
    assert _names("요즘 볼만한 코미디 추천해줘") == []


def test_part_of_another_word_is_not_a_hit() -> None:
    assert _names("스포츠 정신이 느껴지는 영화") == []
    assert _names("스포 당해도 재밌는 영화") == ["스포"]
    # 낱말 가운데 든 것 — 운영 영화 제목·지명·이름에서 실제로 잡혔던 것(12-10)
    for text in (
        "트랜스포머 같은 영화",
        "모로코 배경 영화 추천",
        "홀로코스트 다룬 영화",
        "아케미라는 주인공",
        "기억까지 지워지는 로맨스",
        "로코코 시대 배경 시대극",
    ):
        assert _names(text) == [], text
    assert _names("노스포 후기 좋은 '사이다' 영화") == ["스포", "사이다"]


def test_longer_term_wins_over_contained_one() -> None:
    assert _names("쿠키 영상 있는 마블 영화") == ["쿠키 영상"]


def test_literal_sense_is_offered_to_the_model() -> None:
    block = render_terms(find_terms("사이다 같은 복수극"))
    assert "(유행어)" in block and "(원뜻) 탄산음료" in block


def test_search_output_keeps_only_the_first_line() -> None:
    assert (
        clean_search('"신나는 영화 추천"\n\n장르를 알려 주시면 더 정확합니다.')
        == "신나는 영화 추천"
    )
    assert clean_search("  \n") is None


def _chat_with_slots(followup: bool) -> tuple[ChatInteractor, AsyncMock]:
    orch = AsyncMock()
    orch.plan.return_value = VerifiedSlots(
        intent="recommend",
        title_text=None,
        movie=None,
        region=None,
        time=None,
        chain=None,
        followup=followup,
    )
    orch.search_query.return_value = "시간 보내기 좋은 가벼운 영화"
    repo = AsyncMock()
    repo.find_movie_titled_in_text.return_value = None
    interactor = ChatInteractor(
        repository=repo,
        recommender=AsyncMock(),
        preferences=AsyncMock(),
        hub_rag=AsyncMock(),
        classifier=AsyncMock(),
        general=AsyncMock(),
        evaluation=AsyncMock(),
        booking=AsyncMock(),
        orchestrator=orch,
    )
    recommend = AsyncMock(return_value="recommend")
    interactor._reply_recommend = recommend  # type: ignore[method-assign]
    return interactor, recommend


def test_glossary_query_is_used_for_a_fresh_request() -> None:
    interactor, recommend = _chat_with_slots(followup=False)
    asyncio.run(interactor.chat(MovaChatRequest(message="킬링타임용 영화 추천")))
    assert recommend.await_args.kwargs["search_query"] == "시간 보내기 좋은 가벼운 영화"


def test_follow_up_keeps_the_history_aware_query() -> None:
    # "코미디 추천" 다음의 "킬링타임용으로" — 사전 검색어는 이 발화만 보므로 쓰면 앞 턴의 "코미디"가 빠진다
    interactor, recommend = _chat_with_slots(followup=True)
    asyncio.run(interactor.chat(MovaChatRequest(message="킬링타임용으로")))
    assert recommend.await_args.kwargs["search_query"] is None
