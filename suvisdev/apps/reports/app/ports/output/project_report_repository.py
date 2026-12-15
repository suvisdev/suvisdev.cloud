from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Protocol


@dataclass(frozen=True)
class SecurityReport:
    project: str
    ran_at: datetime
    ok: bool
    problems: list[str]


@dataclass(frozen=True)
class DailyMetrics:
    project: str
    day: date
    metrics: dict[str, Any]


class ProjectReportRepository(Protocol):
    async def add_security_report(self, report: SecurityReport) -> bool:
        """저장했으면 True, 같은 project·ran_at이 이미 있으면 False."""
        ...

    async def upsert_daily_metrics(self, metrics: DailyMetrics) -> None: ...

    async def recent_security_reports(self, project: str, limit: int) -> list[SecurityReport]: ...

    async def daily_metrics_since(self, project: str, since: date) -> list[DailyMetrics]: ...

    async def projects(self) -> list[str]: ...
