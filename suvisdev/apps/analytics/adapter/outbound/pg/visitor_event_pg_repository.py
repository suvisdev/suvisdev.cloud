from __future__ import annotations

import logging
from collections.abc import Iterable
from datetime import datetime
from typing import Any

from sqlalchemy import Integer, String, column, delete, func, insert, select, table
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from analytics.adapter.outbound.orm.visitor_event_orm import VisitorEventOrm
from analytics.adapter.outbound.orm.visitor_presence_orm import VisitorPresenceOrm
from analytics.app.dtos.visitor_event_dto import VisitorEventRecordDto, VisitorEventRowDto
from analytics.app.ports.output.visitor_event_repository import VisitorEventRepository
from core.matrix.grid_oracle_database_manager import get_viewer_session_factory

logger = logging.getLogger(__name__)

# 계정 이름은 viewer의 users에 있다. ORM 대신 테이블 이름과 쓰는 칸만 적고 viewer 세션으로 읽는다
# (VIEWER_DATABASE_URL로 세션을 나눈 설정에서도 이름 조회가 viewer 쪽으로 간다).
_users = table(
    "users", column("id", Integer), column("username", String), column("nickname", String)
)


async def _account_names(user_ids: Iterable[int]) -> dict[int, str]:
    ids = set(user_ids)
    if not ids:
        return {}
    async with get_viewer_session_factory()() as session:
        rows = await session.execute(
            select(_users.c.id, _users.c.username).where(_users.c.id.in_(ids))
        )
        return {r[0]: r[1] for r in rows.all()}


class VisitorEventPgRepository(VisitorEventRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_events(self, events: list[VisitorEventRecordDto]) -> None:
        rows: list[dict[str, Any]] = [
            {
                "visitor_id": e.visitor_id,
                "user_id": e.user_id,
                "occurred_at": e.occurred_at,
                "action": e.action,
                "path": e.path,
                "label": e.label,
                "source": e.source,
            }
            for e in events
        ]
        await self._session.execute(insert(VisitorEventOrm), rows)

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
        e = VisitorEventOrm
        stmt = (
            select(e.occurred_at, e.visitor_id, e.user_id, e.action, e.path, e.label, e.source)
            .order_by(e.occurred_at.desc(), e.id.desc())
            .limit(limit)
        )
        if visitor_id is not None:
            # 익명 방문자 보기 — 같은 브라우저로 로그인한 기록(공유 PC면 다른 사람)은 섞지 않는다.
            stmt = stmt.where(e.visitor_id == visitor_id, e.user_id.is_(None))
        if user_id is not None:
            stmt = stmt.where(e.user_id == user_id)
        if members_only:
            stmt = stmt.where(e.user_id.is_not(None))
        if source is not None:
            stmt = stmt.where(e.source == source)
        if exclude_source is not None:
            # 지문이 없는 기록(IP를 못 읽음)은 빼지 않는다 — NULL != 값은 참이 아니라서 따로 넣는다
            stmt = stmt.where((e.source != exclude_source) | e.source.is_(None))
        rows = (await self._session.execute(stmt)).all()
        names = await _account_names(r[2] for r in rows if r[2] is not None)
        return [
            VisitorEventRowDto(
                occurred_at=r[0],
                visitor_id=r[1],
                user_id=r[2],
                account=names.get(r[2]) if r[2] is not None else None,
                action=r[3],
                path=r[4],
                label=r[5],
                source=r[6],
            )
            for r in rows
        ]

    async def touch_presence(self, user_id: int, at: datetime) -> None:
        stmt = pg_insert(VisitorPresenceOrm).values(user_id=user_id, last_seen_at=at)
        # 세이브포인트 안에서 — 실패해도(마이그레이션 전 배포 등) 같은 요청의 방문자 수 집계는 롤백되지 않게(Codex 26차)
        try:
            async with self._session.begin_nested():
                await self._session.execute(
                    stmt.on_conflict_do_update(
                        index_elements=[VisitorPresenceOrm.user_id],
                        # 더 늦은 시각만 — 두 탭의 heartbeat가 겹쳐 오래된 것이 나중에 와도 뒤로 가지 않게(27차)
                        set_={"last_seen_at": func.greatest(VisitorPresenceOrm.last_seen_at, at)},
                    )
                )
        except SQLAlchemyError as e:
            logger.warning("[visitor_presence] 접속 시각 기록 실패: %s", type(e).__name__)

    async def accounts_last_seen(self) -> list[tuple[int, str, str, datetime | None]]:
        last = await self._session.execute(
            select(VisitorEventOrm.user_id, func.max(VisitorEventOrm.occurred_at))
            .where(VisitorEventOrm.user_id.is_not(None))
            .group_by(VisitorEventOrm.user_id)
        )
        last_seen: dict[int, datetime] = {r[0]: r[1] for r in last.all()}
        beats = await self._session.execute(
            select(VisitorPresenceOrm.user_id, VisitorPresenceOrm.last_seen_at)
        )
        for uid, at in beats.all():
            last_seen[uid] = max(at, last_seen.get(uid, at))
        async with get_viewer_session_factory()() as session:
            users = await session.execute(select(_users.c.id, _users.c.username, _users.c.nickname))
            return [(r[0], r[1], r[2], last_seen.get(r[0])) for r in users.all()]

    async def account_exists(self, user_id: int) -> bool:
        async with get_viewer_session_factory()() as session:
            found = await session.execute(select(_users.c.id).where(_users.c.id == user_id))
            return found.first() is not None

    async def delete_withdrawn(self) -> int:
        # 기록의 회원 id를 먼저, 회원 목록을 나중에 읽는다 — 반대면 그 사이 가입·첫 방문한 회원이 목록에 없어
        # 탈퇴로 오인된다. users.id는 다시 쓰이지 않아(자동 증가) 지울 id에 나중에 다른 사람이 오지 않는다.
        stored = await self._session.execute(
            select(VisitorEventOrm.user_id).where(VisitorEventOrm.user_id.is_not(None)).distinct()
        )
        beats = await self._session.execute(select(VisitorPresenceOrm.user_id))
        stored_ids = {uid for (uid,) in stored.all()} | {uid for (uid,) in beats.all()}
        if not stored_ids:
            return 0
        async with get_viewer_session_factory()() as session:
            existing = {r[0] for r in (await session.execute(select(_users.c.id))).all()}
        gone = [uid for uid in stored_ids if uid not in existing]
        if not gone:
            return 0
        await self._session.execute(
            delete(VisitorPresenceOrm).where(VisitorPresenceOrm.user_id.in_(gone))
        )
        result = await self._session.execute(
            delete(VisitorEventOrm).where(VisitorEventOrm.user_id.in_(gone))
        )
        return int(getattr(result, "rowcount", 0) or 0)

    async def delete_before(self, cutoff: datetime) -> int:
        # 마지막 접속 시각도 90일 보관(개인정보 처리방침) — 그보다 오래 안 온 회원은 '접속 기록 없음'으로
        await self._session.execute(
            delete(VisitorPresenceOrm).where(VisitorPresenceOrm.last_seen_at < cutoff)
        )
        result = await self._session.execute(
            delete(VisitorEventOrm).where(VisitorEventOrm.occurred_at < cutoff)
        )
        return int(getattr(result, "rowcount", 0) or 0)
