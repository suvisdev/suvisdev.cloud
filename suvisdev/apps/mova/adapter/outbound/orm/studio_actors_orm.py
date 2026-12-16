"""@see suvisdev/_claude/ENTITY_RULE.md — 인물(감독·배우) 정보."""

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, SmallInteger, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from mova.adapter.outbound.orm.base_orm import MovaModel


class MovaActor(MovaModel):
    """인물(배우·감독) 정보. PK `id` — UNIQUE는 `tmdb_person_id`(upsert 키, 동명이인 구분용)."""

    __tablename__ = "actors"
    __table_args__ = (UniqueConstraint("tmdb_person_id", name="uq_actors_tmdb_person_id"),)

    name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    role_type: Mapped[str] = mapped_column(String(16), nullable=False, default="actor", index=True)
    profile_photo_url: Mapped[str] = mapped_column(Text, nullable=False, default="")
    tmdb_person_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        index=True,
        comment="TMDB person id — upsert 키. 이름만으로는 동명이인을 구분 못 함",
    )
    # 주연 인기도(2026-12-15, 사용자) — "아름다운 여배우"처럼 외모를 물으면 미의 기준 대신 이 값으로 고른다.
    # TMDB person `popularity`(최근 화제성, 날마다 변함)·`gender`(0 미상·1 여·2 남·3 논바이너리), 야간 백필이 7일마다 갱신.
    popularity: Mapped[float | None] = mapped_column(Float, nullable=True)
    gender: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    # 생년 — 외모 질문에서 아역 시절 출연작을 빼는 데 쓴다(개봉 당시 20세 미만 제외). 모르면 NULL
    birth_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    popularity_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
