from sqlalchemy import create_engine, inspect

from core.matrix.grid_neo_theone_base import Base
from reports.adapter.outbound.orm.project_report_orm import DailyMetricsOrm, SecurityReportOrm


def test_tables_and_keys() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(
        engine, tables=[SecurityReportOrm.__table__, DailyMetricsOrm.__table__]
    )
    insp = inspect(engine)
    assert set(insp.get_pk_constraint("project_daily_metrics")["constrained_columns"]) == {
        "project",
        "day",
    }
    uniques = insp.get_unique_constraints("project_security_reports")
    assert any(set(u["column_names"]) == {"project", "ran_at"} for u in uniques)
