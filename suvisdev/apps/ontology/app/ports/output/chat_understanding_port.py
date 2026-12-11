"""채팅 이해 포트 — 발화 + 최근 대화 → 앱이 정한 형식의 이해 결과(2026-12-11, 허브 공용).

형식(`U`)은 앱이 정한다(mova는 의도·작품명·지역·시각·체인·이어받기). 허브는 형식을 모른다."""

from __future__ import annotations

from abc import ABC, abstractmethod


class ChatUnderstandingError(Exception):
    """이해 단계 실패(LLM 불가·형식 오류). 호출자는 기존 결정론 경로로 폴백한다."""


class ChatUnderstandingPort[U](ABC):
    @abstractmethod
    async def understand(self, message: str, history: list[dict[str, str]]) -> U: ...
