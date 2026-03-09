"""add advanced metrics

Revision ID: 008
Revises: 007
Create Date: 2026-03-06

"""
from alembic import op
import sqlalchemy as sa

revision = '008'
down_revision = '007'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('activities', sa.Column('recovery_hr', sa.Integer()))
    op.add_column('activities', sa.Column('aerobic_training_effect', sa.Float()))
    op.add_column('activities', sa.Column('anaerobic_training_effect', sa.Float()))
    op.add_column('activities', sa.Column('vertical_oscillation_cm', sa.Float()))
    op.add_column('activities', sa.Column('stride_length_cm', sa.Integer()))
    op.add_column('activities', sa.Column('ground_contact_time_ms', sa.Integer()))


def downgrade() -> None:
    op.drop_column('activities', 'ground_contact_time_ms')
    op.drop_column('activities', 'stride_length_cm')
    op.drop_column('activities', 'vertical_oscillation_cm')
    op.drop_column('activities', 'anaerobic_training_effect')
    op.drop_column('activities', 'aerobic_training_effect')
    op.drop_column('activities', 'recovery_hr')
