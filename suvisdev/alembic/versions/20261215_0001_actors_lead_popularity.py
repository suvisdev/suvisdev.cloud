"""add actors.popularity, gender, birth_year, popularity_at (mova 주연 인기도)

"아름다운 여배우·잘생긴 남배우"처럼 외모를 묻는 추천 요청에 미의 기준 대신 쓰는 주연 인기도(TMDB person).
값은 야간 백필(`scripts/backfill_lead_popularity_cli.py`)이 채운다. 칸만 더하므로 기존 동작은 그대로다.

Revision ID: 20261215_0001
Revises: 20261212_0001
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261215_0001"
down_revision: str | None = "20261212_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("actors", sa.Column("popularity", sa.Float(), nullable=True))
    op.add_column("actors", sa.Column("gender", sa.SmallInteger(), nullable=True))
    op.add_column("actors", sa.Column("birth_year", sa.SmallInteger(), nullable=True))
    op.add_column("actors", sa.Column("popularity_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("actors", "popularity_at")
    op.drop_column("actors", "birth_year")
    op.drop_column("actors", "gender")
    op.drop_column("actors", "popularity")
