from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer
from sqlalchemy.orm import Mapped, mapped_column

from core.matrix.grid_neo_theone_base import Base


class VisitorPresenceOrm(Base):
    """로그인한 회원의 마지막 heartbeat 시각, 계정당 1행(2026-12-08). 페이지를 읽기만 하면 사건(visitor_event)이
    없어 '접속 중'이 꺼지므로 60초 heartbeat가 여기를 갱신한다. user_id는 users.id(FK 없음 — visitor_event와 같은
    이유), 탈퇴하면 정리 스케줄러가 지운다."""

    __tablename__ = "visitor_presence"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
