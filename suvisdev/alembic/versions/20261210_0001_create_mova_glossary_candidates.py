"""mova_glossary_candidates 테이블 생성 — 채팅에서 나온 모르는 말 후보와 어드민 승인(ADR-0049).

Revision ID: 20261210_0001
Revises: 20261212_0001
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261210_0001"
down_revision: str | None = "20261212_0001"
branch_labels: tuple[str, ...] | None = None
depends_on: tuple[str, ...] | None = None


def upgrade() -> None:
    op.create_table(
        "mova_glossary_candidates",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("term", sa.Text, nullable=False, unique=True),
        # pending | approved | rejected | no_source — 우리가 정한 값이라 길이를 둔다(가장 긴 값 9자)
        sa.Column("status", sa.String(16), nullable=False, server_default="pending", index=True),
        sa.Column("meaning", sa.Text, nullable=True),
        sa.Column("sources", postgresql.JSONB(), nullable=False, server_default="[]"),
        # 처음 나온 발화 — 원문은 옮기지 않고 번호만(메시지가 지워지면 NULL)
        sa.Column(
            "example_message_id",
            sa.Integer,
            sa.ForeignKey("chat_messages.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("mova_glossary_candidates")
