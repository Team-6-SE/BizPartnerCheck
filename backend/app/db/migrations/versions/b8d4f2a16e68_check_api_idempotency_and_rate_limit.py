"""Idempotency keys and request counts for the Check API (SCRUM-54).

Revision ID: b8d4f2a16e68
Revises: a7c3e1f05d57
"""

import sqlalchemy as sa
from alembic import op

revision = "b8d4f2a16e68"
down_revision = "a7c3e1f05d57"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "api_idempotency_keys",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "organization_id",
            sa.Uuid(),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("key", sa.String(length=255), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "run_id", sa.Uuid(), sa.ForeignKey("check_runs.id"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "organization_id", "key", name="uq_api_idempotency_keys_key"
        ),
    )
    op.create_table(
        "api_token_usage",
        sa.Column(
            "token_id",
            sa.Uuid(),
            sa.ForeignKey("api_tokens.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("window_start", sa.DateTime(timezone=True), primary_key=True),
        sa.Column("count", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_table("api_token_usage")
    op.drop_table("api_idempotency_keys")
