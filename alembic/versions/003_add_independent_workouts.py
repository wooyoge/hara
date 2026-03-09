"""add independent workouts

Revision ID: 003
Revises: 002
Create Date: 2026-03-05 15:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade():
    # Add new columns
    op.add_column('daily_workouts', sa.Column('athlete_id', sa.Integer(), nullable=True))
    op.add_column('daily_workouts', sa.Column('generation_type', sa.String(20), server_default='full_plan', nullable=False))
    op.add_column('daily_workouts', sa.Column('generated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False))

    # Backfill athlete_id from plan
    op.execute("""
        UPDATE daily_workouts dw
        SET athlete_id = (
            SELECT g.athlete_id FROM training_plans tp
            JOIN goals g ON tp.goal_id = g.id
            WHERE tp.id = dw.plan_id
        )
    """)

    # Make plan_id nullable
    op.alter_column('daily_workouts', 'plan_id', nullable=True)

    # Add foreign key
    op.create_foreign_key('fk_daily_workouts_athlete', 'daily_workouts', 'athletes', ['athlete_id'], ['id'])


def downgrade():
    op.drop_constraint('fk_daily_workouts_athlete', 'daily_workouts', type_='foreignkey')
    op.alter_column('daily_workouts', 'plan_id', nullable=False)
    op.drop_column('daily_workouts', 'generated_at')
    op.drop_column('daily_workouts', 'generation_type')
    op.drop_column('daily_workouts', 'athlete_id')
