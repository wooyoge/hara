"""extend activities table

Revision ID: 007
Revises: 006
Create Date: 2026-03-06

"""
from alembic import op
import sqlalchemy as sa

revision = '007'
down_revision = '006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('activities', sa.Column('rpe', sa.Integer(), nullable=True))
    op.add_column('activities', sa.Column('training_load_tss', sa.Integer(), nullable=True))
    op.add_column('activities', sa.Column('min_pace_mps', sa.Float(), nullable=True))
    op.add_column('activities', sa.Column('max_pace_mps', sa.Float(), nullable=True))
    op.add_column('activities', sa.Column('hr_zone_distribution_json', sa.Text(), nullable=True))
    op.add_column('activities', sa.Column('workout_type', sa.String(50), nullable=True))
    op.add_column('activities', sa.Column('notes', sa.Text(), server_default=''))
    op.add_column('activities', sa.Column('cadence_avg', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('activities', 'cadence_avg')
    op.drop_column('activities', 'notes')
    op.drop_column('activities', 'workout_type')
    op.drop_column('activities', 'hr_zone_distribution_json')
    op.drop_column('activities', 'max_pace_mps')
    op.drop_column('activities', 'min_pace_mps')
    op.drop_column('activities', 'training_load_tss')
    op.drop_column('activities', 'rpe')
