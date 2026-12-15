from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from analytics.adapter.outbound.pg.visitor_activity_pg_repository import (
    VisitorActivityPgRepository,
)
from analytics.adapter.outbound.pg.visitor_event_pg_repository import VisitorEventPgRepository
from analytics.app.ports.input.get_visitor_summary_use_case import GetVisitorSummaryUseCase
from analytics.app.ports.input.list_visitor_events_use_case import ListVisitorEventsUseCase
from analytics.app.ports.input.record_visit_use_case import RecordVisitUseCase
from analytics.app.ports.input.record_visitor_events_use_case import RecordVisitorEventsUseCase
from analytics.app.ports.output.visitor_activity_repository import VisitorActivityRepository
from analytics.app.ports.output.visitor_event_repository import VisitorEventRepository
from analytics.app.use_cases.get_visitor_summary_interactor import GetVisitorSummaryInteractor
from analytics.app.use_cases.list_visitor_events_interactor import ListVisitorEventsInteractor
from analytics.app.use_cases.purge_visitor_events_interactor import PurgeVisitorEventsInteractor
from analytics.app.use_cases.record_visit_interactor import RecordVisitInteractor
from analytics.app.use_cases.record_visitor_events_interactor import RecordVisitorEventsInteractor
from core.matrix.grid_oracle_database_manager import get_db, get_mova_session_factory


def get_visitor_activity_repository(
    session: AsyncSession = Depends(get_db),
) -> VisitorActivityRepository:
    return VisitorActivityPgRepository(session=session)


def get_record_visit_use_case(
    repository: VisitorActivityRepository = Depends(get_visitor_activity_repository),
) -> RecordVisitUseCase:
    return RecordVisitInteractor(repository=repository)


def get_visitor_summary_use_case(
    repository: VisitorActivityRepository = Depends(get_visitor_activity_repository),
) -> GetVisitorSummaryUseCase:
    return GetVisitorSummaryInteractor(repository=repository)


def get_visitor_event_repository(
    session: AsyncSession = Depends(get_db),
) -> VisitorEventRepository:
    return VisitorEventPgRepository(session=session)


def get_record_visitor_events_use_case(
    repository: VisitorEventRepository = Depends(get_visitor_event_repository),
) -> RecordVisitorEventsUseCase:
    return RecordVisitorEventsInteractor(repository=repository)


def get_list_visitor_events_use_case(
    repository: VisitorEventRepository = Depends(get_visitor_event_repository),
) -> ListVisitorEventsUseCase:
    return ListVisitorEventsInteractor(repository=repository)


async def purge_visitor_events_once() -> int:
    """요청 밖(스케줄러)에서 쓰는 정리 — 세션을 직접 열고 단계마다 커밋한다. 탈퇴 정리는 계정 DB를 읽어서,
    그쪽이 실패해도 90일 정리는 이미 커밋돼 있게 따로 한다(실패는 스케줄러가 10분 뒤 다시)."""
    factory = get_mova_session_factory()
    async with factory() as session:
        expired = await PurgeVisitorEventsInteractor(
            repository=VisitorEventPgRepository(session=session)
        ).purge_expired()
        await session.commit()
    async with factory() as session:
        withdrawn = await PurgeVisitorEventsInteractor(
            repository=VisitorEventPgRepository(session=session)
        ).purge_withdrawn()
        await session.commit()
    return expired + withdrawn
