"""Create the api_tokens table (SCRUM-57).

Revision ID: a7c3e1f05d57
Revises: c50a20261129
"""

import sqlalchemy as sa
from alembic import op

revision = "a7c3e1f05d57"
down_revision = "c50a20261129"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "api_tokens",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "organization_id",
            sa.Uuid(),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("scope", sa.String(length=20), nullable=False),
        sa.Column("client_id", sa.String(length=100), nullable=False),
        sa.Column("keycloak_client_uuid", sa.String(length=64), nullable=False),
        sa.Column("created_by_id", sa.String(length=64), nullable=False),
        sa.Column("created_by_name", sa.String(length=255), nullable=True),
        sa.Column("created_by_email", sa.String(length=320), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by_id", sa.String(length=64), nullable=True),
        sa.Column("revoked_by_email", sa.String(length=320), nullable=True),
        sa.UniqueConstraint("client_id", name="uq_api_tokens_client_id"),
        sa.CheckConstraint(
            "scope IN ('checker', 'reviewer')", name="ck_api_tokens_scope"
        ),
    )
    op.create_index(
        "ix_api_tokens_organization", "api_tokens", ["organization_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_api_tokens_organization", table_name="api_tokens")
    op.drop_table("api_tokens")
