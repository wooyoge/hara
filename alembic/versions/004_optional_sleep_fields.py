"""Make sleep data fields optional.

Revision ID: 004
Revises: 003
Create Date: 2026-03-06
"""

from alembic import op
import sqlalchemy as sa

revision = '004'
down_revision = '003'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.alter_column('sleep_data', 'duration_seconds', nullable=True)
    op.alter_column('sleep_data', 'deep_sleep_seconds', nullable=True)

def downgrade() -> None:
    op.alter_column('sleep_data', 'duration_seconds', nullable=False)
    op.alter_column('sleep_data', 'deep_sleep_seconds', nullable=False)
