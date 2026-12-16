from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class VisitPingRequestSchema(BaseModel):
    visitor_id: str


class DailyVisitorCountSchema(BaseModel):
    date: date
    count: int
    bots: int = 0
    one_shot: int = 0


class VisitorSummarySchema(BaseModel):
    now_active: int
    today: int
    today_bots: int = 0
    today_one_shot: int = 0
    last_7_days_total: int
    cumulative_total: int
    last_7_days_series: list[DailyVisitorCountSchema]


class VisitorEventSchema(BaseModel):
    action: str = Field(max_length=16)
    path: str = Field(max_length=2000)
    label: str | None = Field(default=None, max_length=500)
    # 브라우저가 행동한 시각(유닉스 밀리초) — 클릭과 이동한 페이지의 조회는 따로 가서 도착 순서가 뒤집힐 수 있다
    at: int | None = None


class VisitorEventsRequestSchema(BaseModel):
    visitor_id: str = Field(max_length=64)
    # 브라우저는 사건이 생기는 즉시 하나씩 보낸다(visitor-tracker). 요청당 1건이라 요청 제한이 곧 사건 제한이다.
    events: list[VisitorEventSchema] = Field(min_length=1, max_length=1)


class VisitorEventRowSchema(BaseModel):
    occurred_at: datetime
    visitor_id: str
    user_id: int | None
    account: str | None
    action: str
    path: str
    label: str | None
    source: str | None


class AccountPresenceSchema(BaseModel):
    user_id: int
    username: str
    nickname: str
    last_seen_at: datetime | None
    online: bool
