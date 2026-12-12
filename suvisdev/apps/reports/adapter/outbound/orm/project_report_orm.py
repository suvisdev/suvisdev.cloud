from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from core.matrix.grid_neo_theone_base import Base

# 운영은 JSONB, 단위 테스트의 SQLite는 JSON
_JSON = JSON().with_variant(JSONB(), "postgresql")


class SecurityReportOrm(Base):
    """다른 프로젝트(쿠모니지·arda 등)가 보낸 보안 점검 결과. 같은 project·ran_at은 한 번만 저장한다."""

    __tablename__ = "project_security_reports"
    __table_args__ = (
        UniqueConstraint("project", "ran_at", name="uq_project_security_reports_project_ran_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project: Mapped[str] = mapped_column(String(32))
    ran_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ok: Mapped[bool] = mapped_column(Boolean)
    problems: Mapped[list[str]] = mapped_column(_JSON)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class DailyMetricsOrm(Base):
    """프로젝트별 하루 지표(숫자만, 개인 정보 없음). 같은 project·day를 다시 보내면 덮어쓴다."""

    __tablename__ = "project_daily_metrics"

    project: Mapped[str] = mapped_column(String(32), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    metrics: Mapped[dict[str, Any]] = mapped_column(_JSON)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
