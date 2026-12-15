from __future__ import annotations

from datetime import UTC, datetime, timedelta

from analytics.app.dtos.visitor_event_dto import AccountPresenceDto, VisitorEventRowDto
from analytics.app.ports.input.list_visitor_events_use_case import ListVisitorEventsUseCase
from analytics.app.ports.output.visitor_event_repository import VisitorEventRepository

# 로그인 회원은 페이지를 읽기만 해도 60초마다 heartbeat가 남는다(visitor_presence) — 탭을 숨기면 멈추니
# 숨긴 뒤 5분이면 '접속 안 함'.
ONLINE_WINDOW = timedelta(minutes=5)
MAX_LIMIT = 500


class ListVisitorEventsInteractor(ListVisitorEventsUseCase):
    def __init__(self, *, repository: VisitorEventRepository) -> None:
        self._repository = repository

    async def events(
        self,
        *,
        limit: int = 200,
        visitor_id: str | None = None,
        user_id: int | None = None,
        members_only: bool = False,
        source: str | None = None,
        exclude_source: str | None = None,
    ) -> list[VisitorEventRowDto]:
        return await self._repository.recent_events(
            limit=max(1, min(limit, MAX_LIMIT)),
            visitor_id=visitor_id,
            user_id=user_id,
            members_only=members_only,
            source=source,
            exclude_source=exclude_source,
        )

    async def accounts(self) -> list[AccountPresenceDto]:
        since = datetime.now(UTC) - ONLINE_WINDOW
        rows = [
            AccountPresenceDto(
                user_id=uid,
                username=username,
                nickname=nickname,
                last_seen_at=last,
                online=last is not None and last >= since,
            )
            for uid, username, nickname, last in await self._repository.accounts_last_seen()
        ]
        # 접속 중 → 최근 접속 → 접속 기록 없음 순.
        epoch = datetime.min.replace(tzinfo=UTC)
        return sorted(rows, key=lambda a: (not a.online, -(a.last_seen_at or epoch).timestamp()))
