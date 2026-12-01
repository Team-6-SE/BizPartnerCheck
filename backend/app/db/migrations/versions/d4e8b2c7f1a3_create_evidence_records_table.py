"""create evidence_records table with the append-only trigger (S6.1)

Revision ID: d4e8b2c7f1a3
Revises: a6c3f1e2b9d4
Create Date: 2026-11-28 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd4e8b2c7f1a3'
down_revision: Union[str, Sequence[str], None] = 'a6c3f1e2b9d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# The same approach as the security log (f90a185a4670): records can never be changed,
# and deleted only when the deleting transaction says so explicitly (retention):
#   SET LOCAL bizpartnercheck.allow_evidence_delete = 'on';
PROTECT_FUNCTION = """
CREATE OR REPLACE FUNCTION protect_evidence_records() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE'
       AND current_setting('bizpartnercheck.allow_evidence_delete', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'evidence_records is append-only (% is not allowed)', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END;
$$ LANGUAGE plpgsql;
"""


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'evidence_records',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('organization_id', sa.Uuid(), nullable=False),
        sa.Column('run_id', sa.Uuid(), nullable=False),
        sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('hash_algorithm', sa.String(length=20), nullable=False),
        sa.Column('content_hash', sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id']),
        sa.ForeignKeyConstraint(['run_id'], ['check_runs.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('run_id', name='uq_evidence_records_run'),
    )
    op.create_index(
        'ix_evidence_records_organization_time',
        'evidence_records',
        ['organization_id', 'recorded_at'],
    )
    op.execute(PROTECT_FUNCTION)
    op.execute(
        "CREATE TRIGGER evidence_records_append_only "
        "BEFORE UPDATE OR DELETE ON evidence_records "
        "FOR EACH ROW EXECUTE FUNCTION protect_evidence_records()"
    )
    # TRUNCATE does not fire row triggers, so it needs a statement trigger. The function
    # raises for every TG_OP except DELETE, so TRUNCATE is refused even with
    # allow_evidence_delete on.
    op.execute(
        "CREATE TRIGGER evidence_records_no_truncate "
        "BEFORE TRUNCATE ON evidence_records "
        "FOR EACH STATEMENT EXECUTE FUNCTION protect_evidence_records()"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP TRIGGER IF EXISTS evidence_records_no_truncate ON evidence_records")
    op.execute("DROP TRIGGER IF EXISTS evidence_records_append_only ON evidence_records")
    op.execute("DROP FUNCTION IF EXISTS protect_evidence_records()")
    op.drop_index('ix_evidence_records_organization_time', table_name='evidence_records')
    op.drop_table('evidence_records')
