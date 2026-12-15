"""create project_security_reports, project_daily_metrics (reports)

다른 프로젝트(쿠모니지·arda 등)가 보내는 보안 점검 결과와 일별 지표. 어드민만 본다.

Revision ID: 20261212_0001
Revises: 20261020_0001
Create Date: 2026-12-12
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20261212_0001"
down_revision: str | None = "20261020_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE project_security_reports (
            id SERIAL PRIMARY KEY,
            project VARCHAR(32) NOT NULL,
            ran_at TIMESTAMPTZ NOT NULL,
            ok BOOLEAN NOT NULL,
            problems JSONB NOT NULL,
            received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT uq_project_security_reports_project_ran_at UNIQUE (project, ran_at)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE project_daily_metrics (
            project VARCHAR(32) NOT NULL,
            day DATE NOT NULL,
            metrics JSONB NOT NULL,
            received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            PRIMARY KEY (project, day)
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE project_daily_metrics")
    op.execute("DROP TABLE project_security_reports")
