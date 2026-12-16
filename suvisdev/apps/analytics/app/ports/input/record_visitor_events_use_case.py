from __future__ import annotations

from abc import ABC, abstractmethod

from analytics.app.dtos.visitor_event_dto import VisitorEventInputDto


class RecordVisitorEventsUseCase(ABC):
    @abstractmethod
    async def record(
        self,
        visitor_id: str,
        user_id: int | None,
        events: list[VisitorEventInputDto],
        user_agent: str | None = None,
        source: str | None = None,
    ) -> int:
        """저장한 사건 수를 준다(잘못된 것·봇은 빠짐)."""
        ...

    @abstractmethod
    async def heartbeat(self, user_id: int | None, user_agent: str | None = None) -> None:
        """로그인 회원의 heartbeat — 계정의 '접속 중'을 유지한다(익명·관리자·봇은 무시)."""
        ...
