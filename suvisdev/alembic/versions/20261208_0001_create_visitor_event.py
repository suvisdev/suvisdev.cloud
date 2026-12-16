"""visitor_event — 방문자가 본 페이지·누른 것 (2026-12-08 방문자 추적 어드민)

로그인 회원은 계정(user_id = users.id, FK 없음 — 계정 DB를 따로 둘 수 있어서)으로, 아니면 쿠키
visitor_id로 남긴다. source는 요청 IP의 지문(shared/security/source_hash — 원 IP는 저장 안 함). 90일 지난 기록과 탈퇴한 회원의 기록은 analytics 정리 스케줄러가 지운다.
visitor_presence는 로그인 회원의 마지막 heartbeat 시각(계정당 1행) — 읽기만 해도 '접속 중'이 유지되게.

부모 20261210_0001은 용어 사전 PR(#409)의 마이그레이션이다. 이 PR은 #409가 main에 머지된 뒤에만 머지한다
(그 전에는 main에 부모가 없어 머지를 보류한다 — PR 본문 "머지 순서").

Revision ID: 20261208_0001
Revises: 20261210_0001
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "20261208_0001"
down_revision: str | None = "20261210_0001"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "visitor_event",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("visitor_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("label", sa.Text(), nullable=True),
        sa.Column("source", sa.String(length=32), nullable=True),
    )
    op.create_index("ix_visitor_event_occurred_at", "visitor_event", ["occurred_at"])
    op.create_index(
        "ix_visitor_event_user_id_occurred_at", "visitor_event", ["user_id", "occurred_at"]
    )
    op.create_index(
        "ix_visitor_event_visitor_id_occurred_at", "visitor_event", ["visitor_id", "occurred_at"]
    )
    op.create_index(
        "ix_visitor_event_source_occurred_at", "visitor_event", ["source", "occurred_at"]
    )
    op.create_table(
        "visitor_presence",
        sa.Column("user_id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("visitor_presence")
    op.drop_index("ix_visitor_event_source_occurred_at", table_name="visitor_event")
    op.drop_index("ix_visitor_event_visitor_id_occurred_at", table_name="visitor_event")
    op.drop_index("ix_visitor_event_user_id_occurred_at", table_name="visitor_event")
    op.drop_index("ix_visitor_event_occurred_at", table_name="visitor_event")
    op.drop_table("visitor_event")
