"""mova 채팅 프로필(2026-12-11) — 허브 오케스트레이터 뼈대에 넘기는 mova 몫.

오케스트레이터(09-27)는 "한 번 이해하고 사실은 데이터로 확인한다"는 순서와 mova 지식이 한 파일에 있었다.
순서(이해 호출·실패 폴백·섀도 비교)는 허브 `ontology/app/agent/chat_orchestrator.py`로 옮겼고, 여기에는
mova만 아는 것이 남는다:
  1) 작품명은 카탈로그와 대조해 확정(없으면 미확정 텍스트로 넘겨 트랙이 되묻는다)
  2) 모델이 지어낸 제목 버리기 — 발화·직전 대화에 근거가 있을 때만 쓴다
  3) 예매 어휘 결정론 가드(LLM이 booking을 놓쳐도 잡는다)
지역은 예매 트랙이 카카오 지오코딩으로 확인하므로 문자열만 넘긴다.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from typing import Any

from mova.adapter.inbound.api.schemas.studio_search_schema import MovaSearchItemSchema
from mova.app.dtos.chat_understanding_dto import ChatUnderstanding, VerifiedSlots
from mova.app.ports.output.chat_understanding_port import ChatUnderstandingPort
from mova.app.ports.output.market_chat_repository import ChatRepositoryPort
from mova.domain.value_objects.movie_title import MovieTitle
from ontology.app.agent.chat_orchestrator import ChatOrchestrator, ChatProfile

logger = logging.getLogger(__name__)

_TITLE_SPLIT = re.compile(r"[\s:·,.!?()\[\]'\"“”‘’\-–—~]+")
_GROUNDING_HISTORY_TURNS = 6


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text).lower()


def _near(token: str, hay: str) -> bool:
    """token이 hay에 그대로, 또는 3글자 이상이면 한 글자만 다르게 들어 있는가(오타 "인샙션"→"인셉션")."""
    if token in hay:
        return True
    n = len(token)
    if n < 3:
        return False
    return any(
        sum(a != b for a, b in zip(token, hay[i : i + n], strict=True)) <= 1
        for i in range(len(hay) - n + 1)
    )


def _title_grounded(title: str, message: str, history: list[dict[str, str]]) -> bool:
    """제목이 이번 발화나 직전 대화(이어받기 "그거 예매해줘")에 근거가 있는가.

    제목의 두 글자 이상 낱말 하나라도 나오면 근거로 본다 — 사용자는 "엔드게임"처럼 일부만 쓰고
    모델은 "어벤져스: 엔드게임"으로 정식 제목을 돌려주기 때문이다."""
    recent = history[-_GROUNDING_HISTORY_TURNS:]
    hay = _norm(" ".join([message, *(m.get("content") or "" for m in recent)]))
    whole = _norm(title)
    if whole and _near(whole, hay):
        return True
    tokens = [_norm(t) for t in _TITLE_SPLIT.split(title)]
    return any(_near(t, hay) for t in tokens if len(t) >= 2)


class MovaChatProfile(ChatProfile[ChatUnderstanding, VerifiedSlots]):
    shadow_fields = ("intent", "title", "region", "time", "chain", "followup")

    def __init__(
        self,
        repository: ChatRepositoryPort,
        *,
        booking_lexicon: re.Pattern[str] | None = None,
        recommend_word: re.Pattern[str] | None = None,
    ) -> None:
        self._repo = repository
        self._booking_lexicon = booking_lexicon
        self._recommend_word = recommend_word

    async def verify(
        self,
        understanding: ChatUnderstanding,
        message: str,
        history: list[dict[str, str]],
        *,
        trace_id: str,
    ) -> VerifiedSlots:
        u = understanding
        intent = self._guard_intent(u, message)
        title = u.title
        if title and not _title_grounded(title, message, history):
            # 2.4B 이해 모델이 발화에 없는 제목을 지어낸다(2026-10-07 운영 실측: "지금 극장에서 볼 만한
            # 영화"→어벤져스: 엔드게임 예매, "공포는 싫고…"→인셉션, "인터스텔라 같은…"→아르테미스).
            # 카탈로그에 실재하는 제목이라 아래 검증을 통과하므로, 발화·직전 대화에 근거가 있을 때만 쓴다.
            logger.info("[Orchestrator] trace=%s 근거 없는 제목 버림 %r", trace_id, title)
            title = None
        movie = await self._verify_title(title)
        slots = VerifiedSlots(
            intent=intent,
            title_text=title,
            movie=movie,
            region=u.region,
            time=u.time,
            chain=u.chain,
            followup=u.followup,
        )
        logger.info(
            "[Orchestrator] trace=%s intent=%s(llm=%s) title=%r movie=%s region=%r followup=%s",
            trace_id,
            intent,
            u.intent,
            title,
            f"{movie.title}({movie.year})" if movie else None,
            u.region,
            u.followup,
        )
        return slots

    def _guard_intent(self, u: ChatUnderstanding, message: str) -> str:
        """예매 어휘가 있는데 LLM이 booking을 놓치면 booking으로(추천 발화는 제외)."""
        if (
            self._booking_lexicon is not None
            and u.intent != "booking"
            and self._booking_lexicon.search(message)
            and not (self._recommend_word and self._recommend_word.search(message))
        ):
            return "booking"
        return u.intent

    async def _verify_title(self, title: str | None) -> MovaSearchItemSchema | None:
        """카탈로그 정확 일치(공백·대소문자 무시)만 확정으로 본다. 부분일치·퍼지는 여기서 안 한다 —
        그건 트랙의 해석기가 되묻기와 함께 처리한다."""
        if not title:
            return None
        items = await self._repo.search_movies_by_title([title], 5)
        wanted = MovieTitle(title)
        exact = [i for i in items if wanted.equals(i.title)]
        return exact[0] if exact else None


class MovaChatOrchestrator(ChatOrchestrator[ChatUnderstanding, VerifiedSlots]):
    """허브 뼈대 + mova 사전 검색어(ADR-0047)."""

    def __init__(
        self,
        understanding: ChatUnderstandingPort,
        profile: MovaChatProfile,
        repository: ChatRepositoryPort,
        *,
        shadow: ChatUnderstandingPort | None = None,
        on_shadow: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        super().__init__(understanding, profile, shadow=shadow, on_shadow=on_shadow)
        self._rewriter = understanding
        self._repo = repository

    async def search_query(self, message: str) -> str | None:
        """추천 트랙의 벡터 검색어 — 발화에 사전 낱말(줄임말·유행어)이 있을 때만 모델이 표준어로 푼다(ADR-0047)."""
        return await self._rewriter.rewrite_search(
            message, await self._repo.approved_glossary_terms()
        )


def mova_chat_orchestrator(
    understanding: ChatUnderstandingPort,
    repository: ChatRepositoryPort,
    *,
    booking_lexicon: re.Pattern[str] | None = None,
    recommend_word: re.Pattern[str] | None = None,
    shadow: ChatUnderstandingPort | None = None,
    on_shadow: Callable[[dict[str, Any]], None] | None = None,
) -> MovaChatOrchestrator:
    """허브 뼈대에 mova 프로필을 꽂은 오케스트레이터."""
    profile = MovaChatProfile(
        repository, booking_lexicon=booking_lexicon, recommend_word=recommend_word
    )
    return MovaChatOrchestrator(
        understanding, profile, repository, shadow=shadow, on_shadow=on_shadow
    )
