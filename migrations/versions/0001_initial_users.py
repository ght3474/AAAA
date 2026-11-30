"""Baseline users table, equivalent to the original SQLAlchemy model.

Revision ID: 0001_initial_users
"""
from alembic import op
import sqlalchemy as sa

revision = '0001_initial_users'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('username', sa.String(80), nullable=False),
        sa.Column('password_hash', sa.String(256), nullable=False),
        sa.Column('role', sa.String(20), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False))
    op.create_index('ix_users_username', 'users', ['username'], unique=True)

def downgrade():
    # This deletes users. Restore from a verified backup instead in production.
    op.drop_index('ix_users_username', table_name='users')
    op.drop_table('users')
