"""create activity splits

Revision ID: 009
Revises: 008
Create Date: 2026-03-06

"""
from alembic import op
import sqlalchemy as sa

revision = '009'
down_revision = '008'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'activity_splits',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('activity_id', sa.Integer(), sa.ForeignKey('activities.id', ondelete='CASCADE')),
        sa.Column('split_index', sa.Integer()),
        sa.Column('distance_meters', sa.Integer()),
        sa.Column('duration_seconds', sa.Integer()),
        sa.Column('avg_pace_mps', sa.Float()),
        sa.Column('avg_hr', sa.Integer()),
        sa.Column('max_hr', sa.Integer()),
        sa.Column('elevation_gain_meters', sa.Integer(), default=0),
        sa.Column('cadence_avg', sa.Integer()),
    )
    op.create_index('idx_activity_splits_activity_id', 'activity_splits', ['activity_id'])


def downgrade() -> None:
    op.drop_index('idx_activity_splits_activity_id')
    op.drop_table('activity_splits')
