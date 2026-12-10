from __future__ import annotations

from abc import ABC, abstractmethod

from mova.app.dtos.chat_understanding_dto import ChatUnderstanding
from mova.domain.services.term_glossary import GlossaryTerm


class ChatUnderstandingError(Exception):
    """이해 단계 실패(LLM 불가·형식 오류). 호출자는 기존 결정론 경로로 폴백한다."""


class ChatUnderstandingPort(ABC):
    """발화 + 최근 대화 → 구조화된 이해(의도·작품명·지역·시각·체인·이어받기)."""

    @abstractmethod
    async def understand(
        self, message: str, history: list[dict[str, str]]
    ) -> ChatUnderstanding: ...

    async def rewrite_search(
        self, message: str, approved: tuple[GlossaryTerm, ...] = ()
    ) -> str | None:
        """발화에 사전 낱말(줄임말·유행어)이 있으면 표준어로 푼 검색어, 없거나 실패하면 None(ADR-0047).
        approved 는 어드민이 승인한 낱말(ADR-0049)."""
        return None
