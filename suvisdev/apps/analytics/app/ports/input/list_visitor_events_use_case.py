from __future__ import annotations

from abc import ABC, abstractmethod

from analytics.app.dtos.visitor_event_dto import AccountPresenceDto, VisitorEventRowDto


class ListVisitorEventsUseCase(ABC):
    @abstractmethod
    async def events(
        self,
        *,
        limit: int = 200,
        visitor_id: str | None = None,
        user_id: int | None = None,
        members_only: bool = False,
        source: str | None = None,
        exclude_source: str | None = None,
    ) -> list[VisitorEventRowDto]: ...

    @abstractmethod
    async def accounts(self) -> list[AccountPresenceDto]: ...
