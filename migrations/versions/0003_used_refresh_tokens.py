"""Track used refresh hashes for replay detection without storing bearer secrets."""
from alembic import op
import sqlalchemy as sa

revision = '0003_used_refresh_tokens'
down_revision = '0002_auth_sessions'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('used_refresh_tokens',
        sa.Column('token_hash', sa.String(64), primary_key=True),
        sa.Column('session_id', sa.String(36), sa.ForeignKey('auth_sessions.id', ondelete='CASCADE'), nullable=False))
    op.create_index('ix_used_refresh_tokens_session_id', 'used_refresh_tokens', ['session_id'])

def downgrade():
    op.drop_index('ix_used_refresh_tokens_session_id', table_name='used_refresh_tokens')
    op.drop_table('used_refresh_tokens')
