"""Use Case 단위 테스트용 Fake 포트 구현. 실제 Postgres 없이 로직만 검증한다."""

from __future__ import annotations

from datetime import date, datetime

from analytics.app.dtos.visitor_event_dto import VisitorEventRecordDto, VisitorEventRowDto
from analytics.app.dtos.visitor_summary_dto import DailyVisitorCountDto
from analytics.app.ports.output.visitor_activity_repository import VisitorActivityRepository
from analytics.app.ports.output.visitor_event_repository import VisitorEventRepository


class _FakeVisitorActivityRepository(VisitorActivityRepository):
    def __init__(self) -> None:
        # (visitor_id, visit_date) -> (first_seen_at, last_seen_at)
        self.rows: dict[tuple[str, date], tuple[datetime, datetime]] = {}
        self.bots: set[tuple[str, date]] = set()
        self.agents: dict[tuple[str, date], str | None] = {}

    async def upsert_visit(
        self,
        visitor_id: str,
        visit_date: date,
        now: datetime,
        *,
        is_bot: bool = False,
        user_agent: str | None = None,
    ) -> None:
        key = (visitor_id, visit_date)
        if key in self.rows:
            first_seen_at, _ = self.rows[key]
            self.rows[key] = (first_seen_at, now)
        else:
            self.rows[key] = (now, now)
            self.agents[key] = user_agent
            if is_bot:
                self.bots.add(key)

    async def count_active_since(self, since: datetime) -> int:
        visitors = {
            vid
            for (vid, d), (_, last_seen_at) in self.rows.items()
            if last_seen_at >= since and (vid, d) not in self.bots
        }
        return len(visitors)

    async def count_unique_on(self, visit_date: date) -> int:
        visitors = {vid for (vid, d) in self.rows if d == visit_date and (vid, d) not in self.bots}
        return len(visitors)

    async def count_bots_on(self, visit_date: date) -> int:
        return len({vid for (vid, d) in self.bots if d == visit_date})

    async def count_one_shot_on(self, visit_date: date) -> int:
        return len(
            {
                vid
                for (vid, d), (first, last) in self.rows.items()
                if d == visit_date and (vid, d) not in self.bots and first == last
            }
        )

    async def daily_counts_since(self, start_date: date) -> list[DailyVisitorCountDto]:
        by_date: dict[date, set[str]] = {}
        for vid, d in self.rows:
            if d >= start_date and (vid, d) not in self.bots:
                by_date.setdefault(d, set()).add(vid)
        return [
            DailyVisitorCountDto(
                date=d,
                count=len(visitors),
                bots=await self.count_bots_on(d),
                one_shot=await self.count_one_shot_on(d),
            )
            for d, visitors in sorted(by_date.items())
        ]

    async def count_unique_total(self) -> int:
        return len({vid for (vid, d) in self.rows if (vid, d) not in self.bots})


class _FakeVisitorEventRepository(VisitorEventRepository):
    def __init__(self, accounts: list[tuple[int, str, str]] | None = None) -> None:
        self.events: list[VisitorEventRecordDto] = []
        self.presence: dict[int, datetime] = {}
        self._accounts = accounts or []

    async def add_events(self, events: list[VisitorEventRecordDto]) -> None:
        self.events.extend(events)

    async def recent_events(
        self,
        *,
        limit: int,
        visitor_id: str | None = None,
        user_id: int | None = None,
        members_only: bool = False,
        source: str | None = None,
        exclude_source: str | None = None,
    ) -> list[VisitorEventRowDto]:
        names = {uid: name for uid, name, _ in self._accounts}
        rows = [
            VisitorEventRowDto(
                occurred_at=e.occurred_at,
                visitor_id=e.visitor_id,
                user_id=e.user_id,
                account=names.get(e.user_id) if e.user_id is not None else None,
                action=e.action,
                path=e.path,
                label=e.label,
                source=e.source,
            )
            for e in reversed(self.events)
            if (visitor_id is None or (e.visitor_id == visitor_id and e.user_id is None))
            and (user_id is None or e.user_id == user_id)
            and (not members_only or e.user_id is not None)
            and (source is None or e.source == source)
            and (exclude_source is None or e.source != exclude_source)
        ]
        return rows[:limit]

    async def touch_presence(self, user_id: int, at: datetime) -> None:
        self.presence[user_id] = at

    async def accounts_last_seen(self) -> list[tuple[int, str, str, datetime | None]]:
        result: list[tuple[int, str, str, datetime | None]] = []
        for uid, username, nickname in self._accounts:
            times = [e.occurred_at for e in self.events if e.user_id == uid]
            times += [self.presence[uid]] if uid in self.presence else []
            result.append((uid, username, nickname, max(times) if times else None))
        return result

    async def account_exists(self, user_id: int) -> bool:
        return any(uid == user_id for uid, _, _ in self._accounts)

    async def delete_withdrawn(self) -> int:
        existing = {uid for uid, _, _ in self._accounts}
        self.presence = {uid: at for uid, at in self.presence.items() if uid in existing}
        before = len(self.events)
        self.events = [e for e in self.events if e.user_id is None or e.user_id in existing]
        return before - len(self.events)

    async def delete_before(self, cutoff: datetime) -> int:
        self.presence = {uid: at for uid, at in self.presence.items() if at >= cutoff}
        before = len(self.events)
        self.events = [e for e in self.events if e.occurred_at >= cutoff]
        return before - len(self.events)
