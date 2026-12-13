"""Financial risk indicator of a check run (SCRUM-66, S8.2).

Revision ID: a7c3e9f15b62
Revises: d1f6a3c82e47
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "a7c3e9f15b62"
down_revision = "d1f6a3c82e47"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # NULL for older runs and when no financial source is set up.
    op.add_column(
        "check_runs", sa.Column("financial_indicator", JSONB(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("check_runs", "financial_indicator")
