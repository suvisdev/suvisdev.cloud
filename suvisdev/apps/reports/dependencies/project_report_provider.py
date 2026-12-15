from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.matrix.grid_oracle_database_manager import get_db
from reports.adapter.outbound.pg.project_report_pg_repository import ProjectReportPgRepository
from reports.app.use_cases.project_report_interactor import ProjectReportInteractor


def get_project_report_interactor(
    session: AsyncSession = Depends(get_db),
) -> ProjectReportInteractor:
    return ProjectReportInteractor(ProjectReportPgRepository(session=session))
