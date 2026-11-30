"""Add server-side revocable sessions."""
from alembic import op
import sqlalchemy as sa

revision = '0002_auth_sessions'
down_revision = '0001_initial_users'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('auth_sessions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('refresh_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('expires_at', sa.BigInteger, nullable=False),
        sa.Column('revoked', sa.Boolean, nullable=False))
    op.create_index('ix_auth_sessions_user_id', 'auth_sessions', ['user_id'])

def downgrade():
    op.drop_index('ix_auth_sessions_user_id', table_name='auth_sessions')
    op.drop_table('auth_sessions')
