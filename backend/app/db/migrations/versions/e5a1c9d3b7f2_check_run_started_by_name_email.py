"""store name and e-mail of who started a check run (S6.1)

Revision ID: e5a1c9d3b7f2
Revises: d4e8b2c7f1a3
Create Date: 2026-11-29 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'e5a1c9d3b7f2'
down_revision: Union[str, Sequence[str], None] = 'd4e8b2c7f1a3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # IF NOT EXISTS: the check history branch (SCRUM-47) adds started_by_name too.
    # Runs made before this migration keep both empty.
    op.execute(
        "ALTER TABLE check_runs ADD COLUMN IF NOT EXISTS started_by_name VARCHAR(255)"
    )
    op.execute(
        "ALTER TABLE check_runs ADD COLUMN IF NOT EXISTS started_by_email VARCHAR(320)"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("ALTER TABLE check_runs DROP COLUMN IF EXISTS started_by_email")
    op.execute("ALTER TABLE check_runs DROP COLUMN IF EXISTS started_by_name")
