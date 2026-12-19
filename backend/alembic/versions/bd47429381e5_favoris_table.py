"""favoris table

Revision ID: bd47429381e5
Revises: 69d173ae190c
Create Date: 2026-12-19 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bd47429381e5'
down_revision: Union[str, None] = '69d173ae190c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('favoris',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('item_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name='favoris_user_id_fkey', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['item_id'], ['items.id'], name='favoris_item_id_fkey', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'item_id', name='favoris_user_id_item_id_unique')
    )
    op.create_index(op.f('ix_favoris_user_id'), 'favoris', ['user_id'], unique=False)
    op.create_index(op.f('ix_favoris_item_id'), 'favoris', ['item_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_favoris_item_id'), table_name='favoris')
    op.drop_index(op.f('ix_favoris_user_id'), table_name='favoris')
    op.drop_table('favoris')
