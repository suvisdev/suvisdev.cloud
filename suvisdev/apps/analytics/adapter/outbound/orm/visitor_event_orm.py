from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from core.matrix.grid_neo_theone_base import Base


class VisitorEventOrm(Base):
    """방문자가 본 페이지·누른 것 한 줄씩(2026-12-08). 90일 지나면 지운다(visitor_event_purge_scheduler).

    visitor_activity(하루 1행 집계)와 따로 둔다 — 그쪽은 방문자 수, 이쪽은 누가 언제 무엇을 했는지.
    """

    __tablename__ = "visitor_event"
    __table_args__ = (
        Index("ix_visitor_event_occurred_at", "occurred_at"),
        Index("ix_visitor_event_user_id_occurred_at", "user_id", "occurred_at"),
        Index("ix_visitor_event_visitor_id_occurred_at", "visitor_id", "occurred_at"),
        Index("ix_visitor_event_source_occurred_at", "source", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    # 클라이언트 쿠키 UUID(visitor_activity와 같은 값) — 하이픈 포함 36자 고정.
    visitor_id: Mapped[str] = mapped_column(String(36))
    # 로그인한 회원만(users.id). FK는 걸지 않는다 — VIEWER_DATABASE_URL로 계정 DB를 따로 둘 수 있어서다.
    # 탈퇴한 회원의 기록은 정리 루프가 1시간마다 users에 없는 id를 찾아 지운다(처리방침 "탈퇴 시 파기").
    # 관리자(JWT sub 음수 = admins.id)는 기록하지 않는다(record_visitor_events_interactor).
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # 우리가 정한 낱말(page_view·click) — 가장 긴 것 9자, 여유를 둬 16.
    action: Mapped[str] = mapped_column(String(16))
    path: Mapped[str] = mapped_column(Text)
    # 누른 버튼·링크의 글자(앞 60자). page_view는 비움.
    label: Mapped[str | None] = mapped_column(Text, nullable=True)
    # 요청 IP의 지문(shared/security/source_hash, 원 IP는 저장 안 함) — 방문자 ID를 바꿔 가며 보낸 기록도 한
    # 출처로 묶어 보고 빼고 보게 한다. 나중에 출처 차단도 같은 값으로 비교한다. IP를 못 읽으면 비움.
    source: Mapped[str | None] = mapped_column(String(32), nullable=True)
