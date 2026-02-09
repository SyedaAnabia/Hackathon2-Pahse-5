"""Update todo table with advanced features

Revision ID: 45ce8b4d1234
Revises: 37be9be53f25
Create Date: 2026-02-09 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '45ce8b4d1234'
down_revision: Union[str, None] = '37be9be53f25'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add due_date column if it doesn't exist
    op.add_column('todo', sa.Column('due_date_new', sa.DateTime(), nullable=True))
    op.execute("UPDATE todo SET due_date_new = due_date WHERE due_date IS NOT NULL")
    op.drop_column('todo', 'due_date')
    op.alter_column('todo', 'due_date_new', new_column_name='due_date')
    
    # Update priority column to use lowercase values
    op.alter_column('todo', 'priority', 
                    type_=sa.String(),
                    existing_type=sa.String(),
                    server_default='medium')
    
    # Add recurrence_rule column
    op.add_column('todo', sa.Column('recurrence_rule', sa.String(), nullable=True))
    
    # Update parent_task_id to use UUID type if needed
    op.alter_column('todo', 'parent_task_id',
                    type_=postgresql.UUID(as_uuid=True),
                    existing_type=sa.String(32),
                    postgresql_using='parent_task_id::uuid')
    
    # Create index for recurrence_rule
    op.create_index('ix_todo_recurrence_rule', 'todo', ['recurrence_rule'])
    
    # Update the reminder_sent default value
    op.alter_column('todo', 'reminder_sent',
                    server_default='false')


def downgrade() -> None:
    # Reverse the changes
    op.drop_index('ix_todo_recurrence_rule', table_name='todo')
    
    op.alter_column('todo', 'parent_task_id',
                    type_=sa.String(32),
                    existing_type=postgresql.UUID(as_uuid=True),
                    postgresql_using='parent_task_id::text')
    
    op.drop_column('todo', 'recurrence_rule')
    
    op.alter_column('todo', 'due_date',
                    new_column_name='due_date_old')
    op.add_column('todo', sa.Column('due_date_new', sa.DateTime(), nullable=True))
    op.execute("UPDATE todo SET due_date_new = due_date_old WHERE due_date_old IS NOT NULL")
    op.drop_column('todo', 'due_date_old')
    op.alter_column('todo', 'due_date_new', new_column_name='due_date')
    
    op.alter_column('todo', 'priority',
                    type_=sa.String(),
                    existing_type=sa.String(),
                    server_default='MEDIUM')
    
    op.alter_column('todo', 'reminder_sent',
                    server_default='0')