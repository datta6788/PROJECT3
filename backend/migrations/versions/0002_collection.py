"""Persistent collection settings, quota and run history."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '0002_collection'
down_revision = '0001_initial'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('collection_state',
                    sa.Column('id', sa.Integer(), primary_key=True, autoincrement=False),
                    sa.Column('data', sa.JSON().with_variant(JSONB(), 'postgresql'), nullable=False))


def downgrade():
    op.drop_table('collection_state')
