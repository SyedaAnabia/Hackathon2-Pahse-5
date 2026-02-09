"""Create tags and association table

Revision ID: 56de9f1a5678
Revises: 45ce8b4d1234
Create Date: 2026-02-09 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import uuid

# revision identifiers, used by Alembic.
revision: str = '56de9f1a5678'
down_revision: Union[str, None] = '45ce8b4d1234'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create Tag table
    op.create_table(
        'tag',
        sa.Column('id', sa.Uuid(as_uuid=True), nullable=False, default=uuid.uuid4),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    
    # Create TodoTagLink table for many-to-many relationship
    op.create_table(
        'todotaglink',
        sa.Column('todo_id', sa.Uuid(as_uuid=True), nullable=False),
        sa.Column('tag_id', sa.Uuid(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(['tag_id'], ['tag.id'], ),
        sa.ForeignKeyConstraint(['todo_id'], ['todo.id'], ),
        sa.PrimaryKeyConstraint('todo_id', 'tag_id')
    )


def downgrade() -> None:
    # Drop TodoTagLink table first (due to foreign key constraints)
    op.drop_table('todotaglink')
    
    # Drop Tag table
    op.drop_table('tag')