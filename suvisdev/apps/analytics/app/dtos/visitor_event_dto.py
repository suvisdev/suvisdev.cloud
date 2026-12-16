from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class VisitorEventInputDto:
    """브라우저가 보낸 사건 하나 — 검증 전 원본."""

    action: str
    path: str
    label: str | None = None
    at_ms: int | None = None  # 브라우저 시각(유닉스 밀리초) — 믿지 않고 최근 범위로 자른다


@dataclass(frozen=True)
class VisitorEventRecordDto:
    visitor_id: str
    user_id: int | None
    occurred_at: datetime
    action: str
    path: str
    label: str | None
    source: str | None = None


@dataclass(frozen=True)
class VisitorEventRowDto:
    """어드민 목록 한 줄 — account는 로그인 사용자의 아이디(없으면 None, 익명)."""

    occurred_at: datetime
    visitor_id: str
    user_id: int | None
    account: str | None
    action: str
    path: str
    label: str | None
    source: str | None = None


@dataclass(frozen=True)
class AccountPresenceDto:
    """가입 계정 하나의 접속 여부 — last_seen_at이 None이면 기록 기간(90일) 안에 접속 안 함."""

    user_id: int
    username: str
    nickname: str
    last_seen_at: datetime | None
    online: bool
