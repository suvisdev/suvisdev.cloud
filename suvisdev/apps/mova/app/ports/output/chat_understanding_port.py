from __future__ import annotations

from mova.app.dtos.chat_understanding_dto import ChatUnderstanding
from ontology.app.ports.output.chat_understanding_port import (
    ChatUnderstandingError,
)
from ontology.app.ports.output.chat_understanding_port import (
    ChatUnderstandingPort as HubChatUnderstandingPort,
)

__all__ = ["ChatUnderstandingError", "ChatUnderstandingPort"]

# 발화 + 최근 대화 → 구조화된 이해(의도·작품명·지역·시각·체인·이어받기). 포트 자체는 허브 것이다.
ChatUnderstandingPort = HubChatUnderstandingPort[ChatUnderstanding]
