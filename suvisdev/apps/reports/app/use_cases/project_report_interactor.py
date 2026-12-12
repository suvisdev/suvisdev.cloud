from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from reports.app.ports.output.project_report_repository import (
    DailyMetrics,
    ProjectReportRepository,
    SecurityReport,
)

# 매일 도는 점검이 이보다 오래 안 오면 "점검이 안 돌고 있음"(하루 반 — 하루 한 번 + 늦게 켜진 날 여유)
STALE_AFTER = timedelta(hours=36)


@dataclass(frozen=True)
class ProjectReportView:
    project: str
    last_report: SecurityReport | None
    stale: bool
    recent_reports: list[SecurityReport]
    daily: list[DailyMetrics]


class ProjectReportInteractor:
    def __init__(self, repository: ProjectReportRepository) -> None:
        self._repo = repository

    async def receive_security_report(self, report: SecurityReport) -> bool:
        return await self._repo.add_security_report(report)

    async def receive_daily_metrics(self, metrics: DailyMetrics) -> None:
        await self._repo.upsert_daily_metrics(metrics)

    async def projects(self) -> list[str]:
        return await self._repo.projects()

    async def view(
        self, project: str, *, days: int = 90, reports: int = 30, now: datetime | None = None
    ) -> ProjectReportView:
        now = now or datetime.now(UTC)
        recent = await self._repo.recent_security_reports(project, reports)
        daily = await self._repo.daily_metrics_since(project, (now - timedelta(days=days)).date())
        last = recent[0] if recent else None
        return ProjectReportView(
            project=project,
            last_report=last,
            # 점검을 한 번도 안 보낸 프로젝트(지표만 보내는 곳)는 "안 돌고 있음"으로 치지 않는다
            stale=last is not None and now - last.ran_at > STALE_AFTER,
            recent_reports=recent,
            daily=daily,
        )
