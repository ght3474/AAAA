"""Add manually maintained brands and their change history."""
from alembic import op
import sqlalchemy as sa

revision = '0005_brands'
down_revision = '0004_bootstrap_guard'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('brands',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(160), nullable=False),
        sa.Column('description', sa.String(2000), nullable=False),
        sa.Column('created_at', sa.BigInteger, nullable=False),
        sa.Column('updated_at', sa.BigInteger, nullable=False),
        sa.Column('created_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('updated_by', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('version', sa.Integer, nullable=False))
    op.create_index('ix_brands_name', 'brands', ['name'], unique=True)
    op.create_table('brand_changes',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('brand_id', sa.Integer, sa.ForeignKey('brands.id'), nullable=False),
        sa.Column('actor_id', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
        sa.Column('operation', sa.String(20), nullable=False),
        sa.Column('before_json', sa.String(5000), nullable=False),
        sa.Column('after_json', sa.String(5000), nullable=False),
        sa.Column('occurred_at', sa.BigInteger, nullable=False))
    op.create_index('ix_brand_changes_brand_id', 'brand_changes', ['brand_id'])

def downgrade():
    # Destructive: do not run on real data without a verified backup.
    op.drop_index('ix_brand_changes_brand_id', table_name='brand_changes')
    op.drop_table('brand_changes')
    op.drop_index('ix_brands_name', table_name='brands')
    op.drop_table('brands')
