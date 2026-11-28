"""store who started a check run by name, for the history (S6.2)

Revision ID: b7d2e9c4a1f0
Revises: a6c3f1e2b9d4
Create Date: 2026-11-28 18:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b7d2e9c4a1f0"
down_revision: Union[str, Sequence[str], None] = "a6c3f1e2b9d4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Runs made before this migration keep it empty ("Unknown user" in the history).
    op.add_column(
        "check_runs", sa.Column("started_by_name", sa.String(length=255), nullable=True)
    )
    # Filter the history by user (organisation first, like every query).
    op.create_index(
        "ix_check_runs_organization_started_by",
        "check_runs",
        ["organization_id", "started_by"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_check_runs_organization_started_by", table_name="check_runs")
    op.drop_column("check_runs", "started_by_name")
