from __future__ import annotations

from datetime import date

from sqlalchemy import func, select, union
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from reports.adapter.outbound.orm.project_report_orm import DailyMetricsOrm, SecurityReportOrm
from reports.app.ports.output.project_report_repository import DailyMetrics, SecurityReport


class ProjectReportPgRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_security_report(self, report: SecurityReport) -> bool:
        stmt = (
            insert(SecurityReportOrm)
            .values(
                project=report.project, ran_at=report.ran_at, ok=report.ok, problems=report.problems
            )
            .on_conflict_do_nothing(constraint="uq_project_security_reports_project_ran_at")
            .returning(SecurityReportOrm.id)
        )
        inserted = (await self._session.execute(stmt)).scalar_one_or_none()
        await self._session.commit()
        return inserted is not None

    async def upsert_daily_metrics(self, metrics: DailyMetrics) -> None:
        stmt = insert(DailyMetricsOrm).values(
            project=metrics.project, day=metrics.day, metrics=metrics.metrics
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[DailyMetricsOrm.project, DailyMetricsOrm.day],
            set_={"metrics": stmt.excluded.metrics, "received_at": func.now()},
        )
        await self._session.execute(stmt)
        await self._session.commit()

    async def recent_security_reports(self, project: str, limit: int) -> list[SecurityReport]:
        rows = await self._session.scalars(
            select(SecurityReportOrm)
            .where(SecurityReportOrm.project == project)
            .order_by(SecurityReportOrm.ran_at.desc())
            .limit(limit)
        )
        return [SecurityReport(r.project, r.ran_at, r.ok, list(r.problems)) for r in rows]

    async def daily_metrics_since(self, project: str, since: date) -> list[DailyMetrics]:
        rows = await self._session.scalars(
            select(DailyMetricsOrm)
            .where(DailyMetricsOrm.project == project, DailyMetricsOrm.day >= since)
            .order_by(DailyMetricsOrm.day)
        )
        return [DailyMetrics(r.project, r.day, dict(r.metrics)) for r in rows]

    async def projects(self) -> list[str]:
        q = union(select(SecurityReportOrm.project), select(DailyMetricsOrm.project))
        return sorted((await self._session.scalars(q)).all())
