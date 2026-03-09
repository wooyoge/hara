"""add workout method

Revision ID: 006
Revises: 005
Create Date: 2026-03-06

"""
from alembic import op
import sqlalchemy as sa

revision = '006'
down_revision = '005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('daily_workouts', sa.Column('workout_method', sa.String(20), nullable=True))


def downgrade() -> None:
    op.drop_column('daily_workouts', 'workout_method')
