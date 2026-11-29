"""merge SCRUM-50 migration branches

Revision ID: 2a1ae9fb2299
Revises: a6c3f1e2b9d4, c50a20261129
Create Date: 2026-11-29 20:52:21.850305

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2a1ae9fb2299'
down_revision: Union[str, Sequence[str], None] = ('a6c3f1e2b9d4', 'c50a20261129')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
