"""Add organisation subscription status (SCRUM-50).

Revision ID: c50a20261129
Revises: b7d2e9c4a1f0
"""
from alembic import op
import sqlalchemy as sa

revision = "c50a20261129"
down_revision = "b7d2e9c4a1f0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "organizations",
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
    )
    op.create_check_constraint(
        "ck_organizations_status", "organizations", "status IN ('active', 'suspended')"
    )


def downgrade() -> None:
    op.drop_constraint("ck_organizations_status", "organizations", type_="check")
    op.drop_column("organizations", "status")
