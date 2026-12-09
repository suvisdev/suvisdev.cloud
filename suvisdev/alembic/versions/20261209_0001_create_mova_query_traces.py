"""mova 추천 검색 기록 (2026-12-09) — 검색어 만들기 모델 학습 데이터

mova_query_traces: 추천 채팅의 검색 1회 = 1줄(질문·최근 대화·검색어·허브 결과).
사람이 review(correct|wrong)·corrected_query를 달고, 학습에 넣은 줄은 trained_in에 학습 이름을 채운다.

Revision ID: 20261209_0001
Revises: 20261020_0001
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261209_0001"
down_revision: str | None = "20261020_0001"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "mova_query_traces",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "chat_id",
            sa.Integer(),
            sa.ForeignKey("chat.id", ondelete="CASCADE"),
            nullable=True,
            comment="같은 턴의 chat.id — 대화가 지워지면 기록도 지운다",
        ),
        sa.Column(
            "conversation_id",
            sa.Integer(),
            sa.ForeignKey("chat_conversations.id", ondelete="CASCADE"),
            nullable=True,
            comment="대화 스레드(로그인 사용자) — 사용자가 대화를 지우면 기록도 지운다",
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
            comment="질문한 회원(비로그인은 NULL) — 탈퇴하면 기록도 지운다",
        ),
        sa.Column("raw_message", sa.Text(), nullable=False),
        sa.Column(
            "context",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            comment="최근 대화 [{role, content}] (턴 수·길이 제한)",
        ),
        sa.Column(
            "small_query",
            sa.Text(),
            nullable=True,
            comment="작은 이해 모델이 만든 검색어 — 아직 비움",
        ),
        sa.Column("final_query", sa.Text(), nullable=False, comment="실제 검색에 쓴 검색어"),
        sa.Column("understander", sa.String(16), nullable=False),
        sa.Column("escalation_reason", sa.String(64), nullable=True),
        sa.Column(
            "top_refs",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            comment="허브 검색 결과 source_ref(영화 id) 순서대로",
        ),
        sa.Column(
            "top_score", sa.Float(), nullable=True, comment="허브 검색 1위 점수, 결과 0건이면 NULL"
        ),
        sa.Column("review", sa.String(16), nullable=False, server_default="unreviewed"),
        sa.Column("corrected_query", sa.Text(), nullable=True),
        sa.Column("trained_in", sa.String(64), nullable=True),
        sa.CheckConstraint(
            "review IN ('unreviewed', 'correct', 'wrong')", name="ck_mova_query_traces_review"
        ),
    )
    op.create_index("ix_mova_query_traces_chat_id", "mova_query_traces", ["chat_id"])
    op.create_index("ix_mova_query_traces_user_id", "mova_query_traces", ["user_id"])
    op.create_index(
        "ix_mova_query_traces_conversation_id", "mova_query_traces", ["conversation_id"]
    )
    op.create_index(
        "ix_mova_query_traces_review_trained_in", "mova_query_traces", ["review", "trained_in"]
    )
    op.create_index("ix_mova_query_traces_created_at", "mova_query_traces", ["created_at"])


def downgrade() -> None:
    op.drop_table("mova_query_traces")
