"""Notes and decisions on a check run (SCRUM-60, S6.4).

Revision ID: d1f6a3c82e47
Revises: c9e2a4b71d35
"""

import sqlalchemy as sa
from alembic import op

revision = "d1f6a3c82e47"
down_revision = "c9e2a4b71d35"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "check_notes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("decision", sa.String(length=20), nullable=True),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("author_type", sa.String(length=20), nullable=False),
        sa.Column("author_id", sa.String(length=64), nullable=False),
        sa.Column("author_name", sa.String(length=255), nullable=True),
        sa.Column("author_email", sa.String(length=320), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "decision IS NULL OR decision IN ('APPROVED', 'REJECTED', 'ON_HOLD')",
            name="ck_check_notes_decision",
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["run_id"], ["check_runs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_check_notes_run_created_at", "check_notes", ["run_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_check_notes_run_created_at", table_name="check_notes")
    op.drop_table("check_notes")
