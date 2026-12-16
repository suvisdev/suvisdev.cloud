from __future__ import annotations

from mova.app.dtos.chat_understanding_dto import ChatUnderstanding
from mova.domain.services.term_glossary import GlossaryTerm
from ontology.app.ports.output.chat_understanding_port import (
    ChatUnderstandingError,
)
from ontology.app.ports.output.chat_understanding_port import (
    ChatUnderstandingPort as HubChatUnderstandingPort,
)

__all__ = ["ChatUnderstandingError", "ChatUnderstandingPort"]


class ChatUnderstandingPort(HubChatUnderstandingPort[ChatUnderstanding]):
    """발화 + 최근 대화 → 구조화된 이해(의도·작품명·지역·시각·체인·이어받기). 이해 자체는 허브 포트이고,
    mova는 사전 검색어(ADR-0047)를 더한다."""

    async def rewrite_search(
        self, message: str, approved: tuple[GlossaryTerm, ...] = ()
    ) -> str | None:
        """발화에 사전 낱말(줄임말·유행어)이 있으면 표준어로 푼 검색어, 없거나 실패하면 None(ADR-0047).
        approved 는 어드민이 승인한 낱말(ADR-0049)."""
        return None
