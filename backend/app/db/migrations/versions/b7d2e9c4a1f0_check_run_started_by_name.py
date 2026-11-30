"""index check runs by who started them, for the history's user filter (S6.2)

Revision ID: b7d2e9c4a1f0
Revises: e5a1c9d3b7f2
Create Date: 2026-11-28 18:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

revision: str = "b7d2e9c4a1f0"
down_revision: Union[str, Sequence[str], None] = "e5a1c9d3b7f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Filter the history by user (organisation first, like every query).
    op.create_index(
        "ix_check_runs_organization_started_by",
        "check_runs",
        ["organization_id", "started_by"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_check_runs_organization_started_by", table_name="check_runs")
