from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

from pydantic import AwareDatetime, BaseModel, Field, field_validator

# 프로젝트 이름은 화면 선택지·저장 키라 짧은 소문자로만(홈 AI는 "home")
_PROJECT = r"^[a-z][a-z0-9_-]{0,31}$"


class SecurityReportIn(BaseModel):
    project: str = Field(pattern=_PROJECT)
    ran_at: AwareDatetime  # 시간대 없는 값은 받지 않는다(서버 시간대로 잘못 읽히지 않게)
    ok: bool
    problems: list[str] = Field(default_factory=list, max_length=200)

    @field_validator("ran_at")
    @classmethod
    def _not_future(cls, v: datetime) -> datetime:
        # 미래 시각이 최신으로 잡히면 그 뒤 정상 보고가 가려지고 중단 경고도 안 뜬다 — 시계 차이 10분만 허용
        if v > datetime.now(UTC) + timedelta(minutes=10):
            raise ValueError("미래 시각은 받을 수 없습니다.")
        return v

    @field_validator("problems")
    @classmethod
    def _short(cls, v: list[str]) -> list[str]:
        if any(
            "\x00" in p for p in v
        ):  # PostgreSQL JSONB가 널 문자를 거부한다(저장 때 500) — 받을 때 422로
            raise ValueError("널 문자는 넣을 수 없습니다.")
        return [p[:4000] for p in v]  # 쿠모니지는 pip-audit 출력 끝 1,500자를 한 항목으로 보낸다


class DailyMetricsIn(BaseModel):
    project: str = Field(pattern=_PROJECT)
    day: date
    # 서버는 해석하지 않고 그대로 저장한다(키를 더해도 이쪽 수정 없이 화면에 나오게). 크기는 라우터가 본다
    metrics: dict[str, Any]


class SecurityReportOut(BaseModel):
    ran_at: datetime
    ok: bool
    problems: list[str]


class DailyMetricsOut(BaseModel):
    day: date
    metrics: dict[str, Any]


class ProjectReportOut(BaseModel):
    project: str
    last_report: SecurityReportOut | None
    stale: bool
    recent_reports: list[SecurityReportOut]
    daily: list[DailyMetricsOut]
