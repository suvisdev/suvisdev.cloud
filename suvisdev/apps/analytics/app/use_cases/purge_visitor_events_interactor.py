from __future__ import annotations

from datetime import UTC, datetime, timedelta

from analytics.app.ports.input.purge_visitor_events_use_case import PurgeVisitorEventsUseCase
from analytics.app.ports.output.visitor_event_repository import VisitorEventRepository

RETENTION = timedelta(days=90)  # 2026-12-08 사용자 결정


class PurgeVisitorEventsInteractor(PurgeVisitorEventsUseCase):
    def __init__(self, *, repository: VisitorEventRepository) -> None:
        self._repository = repository

    async def purge_expired(self) -> int:
        return await self._repository.delete_before(datetime.now(UTC) - RETENTION)

    async def purge_withdrawn(self) -> int:
        return await self._repository.delete_withdrawn()
