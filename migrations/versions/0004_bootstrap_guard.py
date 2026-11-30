"""Serialize first administrator creation using a singleton unique key."""
from alembic import op
import sqlalchemy as sa

revision = '0004_bootstrap_guard'
down_revision = '0003_used_refresh_tokens'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('bootstrap_guard', sa.Column('id', sa.Integer(), primary_key=True))

def downgrade():
    op.drop_table('bootstrap_guard')
