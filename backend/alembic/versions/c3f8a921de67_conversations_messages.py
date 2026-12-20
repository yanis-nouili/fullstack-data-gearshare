"""conversations et messages

Revision ID: c3f8a921de67
Revises: bd47429381e5
Create Date: 2026-12-20 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3f8a921de67'
down_revision: Union[str, None] = 'bd47429381e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('conversations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('item_id', sa.Integer(), nullable=False),
    sa.Column('initiateur_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['item_id'], ['items.id'], name='conversations_item_id_fkey', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['initiateur_id'], ['users.id'], name='conversations_initiateur_id_fkey', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('item_id', 'initiateur_id', name='conversations_item_id_initiateur_id_unique')
    )
    op.create_index(op.f('ix_conversations_item_id'), 'conversations', ['item_id'], unique=False)
    op.create_index(op.f('ix_conversations_initiateur_id'), 'conversations', ['initiateur_id'], unique=False)

    op.create_table('messages',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('conversation_id', sa.Integer(), nullable=False),
    sa.Column('auteur_id', sa.Integer(), nullable=False),
    sa.Column('contenu', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id'], name='messages_conversation_id_fkey', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['auteur_id'], ['users.id'], name='messages_auteur_id_fkey', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_messages_conversation_id'), 'messages', ['conversation_id'], unique=False)
    op.create_index(op.f('ix_messages_auteur_id'), 'messages', ['auteur_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_messages_auteur_id'), table_name='messages')
    op.drop_index(op.f('ix_messages_conversation_id'), table_name='messages')
    op.drop_table('messages')
    op.drop_index(op.f('ix_conversations_initiateur_id'), table_name='conversations')
    op.drop_index(op.f('ix_conversations_item_id'), table_name='conversations')
    op.drop_table('conversations')
