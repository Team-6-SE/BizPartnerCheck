"""Required trades of a check run (SCRUM-52, S4.7).

Revision ID: c9e2a4b71d35
Revises: b8d4f2a16e68
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "c9e2a4b71d35"
down_revision = "b8d4f2a16e68"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # NULL for older runs and runs started without required trades.
    op.add_column("check_runs", sa.Column("required_trades", JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("check_runs", "required_trades")
