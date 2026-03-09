"""Add vo2_max to athletes.

Revision ID: 002
Revises: 001
Create Date: 2026-03-05
"""

from alembic import op
import sqlalchemy as sa

revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column('athletes', sa.Column('vo2_max', sa.Float(), nullable=True))

def downgrade() -> None:
    op.drop_column('athletes', 'vo2_max')
