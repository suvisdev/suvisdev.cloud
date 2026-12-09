"""@see suvisdev/_claude/ENTITY_RULE.md — 추천 검색 기록(`mova_query_traces`).

추천 채팅이 검색할 때마다 "질문 → 검색어 → 검색 결과"를 한 줄 남긴다. 사람이 맞음/틀림을 표시한 줄을
`scripts/export_query_training.py`가 검색어 만들기 모델의 학습 파일로 내보내고, `trained_in`에 학습 이름을 채워
같은 줄을 두 번 학습하지 않게 한다(2026-12-09).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from mova.adapter.outbound.orm.base_orm import MovaModel
from viewer.adapter.outbound.orm.user_orm import User


class MovaQueryTrace(MovaModel):
    """추천 검색 1회 = 1줄. 원문을 복제하므로 `chat` 줄·대화 스레드(`conversation_id`)·회원(`user_id`) 중 하나라도 지워지면 함께 지운다(CASCADE)."""

    __tablename__ = "mova_query_traces"
    __table_args__ = (
        CheckConstraint(
            "review IN ('unreviewed', 'correct', 'wrong')",
            name="ck_mova_query_traces_review",
        ),
        Index("ix_mova_query_traces_review_trained_in", "review", "trained_in"),
        Index("ix_mova_query_traces_created_at", "created_at"),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    chat_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("chat.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="같은 턴의 chat.id — 대화가 지워지면 기록도 지운다",
    )
    conversation_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("chat_conversations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="대화 스레드(로그인 사용자) — 사용자가 대화를 지우면 기록도 지운다",
    )
    user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(User.__table__.c.id, ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="질문한 회원(비로그인은 NULL) — 탈퇴하면 기록도 지운다",
    )
    raw_message: Mapped[str] = mapped_column(Text, nullable=False)
    context: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, comment="최근 대화 [{role, content}] (턴 수·길이 제한)"
    )
    small_query: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="작은 이해 모델이 만든 검색어 — 아직 비움"
    )
    final_query: Mapped[str] = mapped_column(Text, nullable=False, comment="실제 검색에 쓴 검색어")
    # rule | small | large | large_search | clarify — 우리가 정하는 코드값
    understander: Mapped[str] = mapped_column(String(16), nullable=False)
    # 큰 모델로 넘긴 이유 코드 — 우리가 정하는 짧은 값
    escalation_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    top_refs: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, comment="허브 검색 결과 source_ref(영화 id) 순서대로"
    )
    top_score: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="허브 검색 1위 점수, 결과 0건이면 NULL"
    )
    # unreviewed | correct | wrong (CHECK)
    review: Mapped[str] = mapped_column(
        String(16), nullable=False, default="unreviewed", server_default="unreviewed"
    )
    corrected_query: Mapped[str | None] = mapped_column(Text, nullable=True)
    # export_query_training.py --version 값(우리가 정하는 학습 이름)
    trained_in: Mapped[str | None] = mapped_column(String(64), nullable=True)
