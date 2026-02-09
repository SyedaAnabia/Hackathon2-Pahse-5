"""Phase V complete schema

Revision ID: 37be9be53f25
Revises: 
Create Date: 2026-02-09 12:39:17.186740

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '37be9be53f25'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create User table first (if it doesn't exist)
    op.create_table(
        'user',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('email', sa.String(), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP'))
    )
    
    # Create Todo table with ALL Phase V fields
    op.create_table(
        'todo',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('description', sa.String(), nullable=True),
        sa.Column('is_completed', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('user_id', sa.String(32), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        # Phase V new fields
        sa.Column('priority', sa.String(), nullable=False, server_default='MEDIUM'),
        sa.Column('due_date', sa.DateTime(), nullable=True),
        sa.Column('reminder_time', sa.DateTime(), nullable=True),
        sa.Column('reminder_sent', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('recurrence_pattern', sa.String(), nullable=False, server_default='NONE'),
        sa.Column('recurrence_frequency', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('next_occurrence', sa.DateTime(), nullable=True),
        sa.Column('recurrence_end_date', sa.DateTime(), nullable=True),
        sa.Column('parent_task_id', sa.String(32), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['user.id']),
        sa.ForeignKeyConstraint(['parent_task_id'], ['todo.id'])
    )
    
    # Create indexes on todo table
    op.create_index('ix_todo_priority', 'todo', ['priority'])
    op.create_index('ix_todo_due_date', 'todo', ['due_date'])
    op.create_index('ix_todo_next_occurrence', 'todo', ['next_occurrence'])
    op.create_index('ix_todo_user_id', 'todo', ['user_id'])
    
    # Create Tag table
    op.create_table(
        'tag',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('name', sa.String(), nullable=False, unique=True),
        sa.Column('color', sa.String(), nullable=True, server_default='#gray'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP'))
    )
    
    # Create TaskTag association table
    op.create_table(
        'task_tag',
        sa.Column('task_id', sa.String(32), nullable=False),
        sa.Column('tag_id', sa.String(32), nullable=False),
        sa.ForeignKeyConstraint(['task_id'], ['todo.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tag_id'], ['tag.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('task_id', 'tag_id')
    )
    
    # Create TaskEvent table
    op.create_table(
        'task_event',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('event_type', sa.String(), nullable=False),
        sa.Column('task_id', sa.String(32), nullable=True),
        sa.Column('task_data', sa.Text(), nullable=True),
        sa.Column('user_id', sa.String(), nullable=False, server_default='default_user'),
        sa.Column('timestamp', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP'))
    )
    op.create_index('ix_task_event_task_id', 'task_event', ['task_id'])
    op.create_index('ix_task_event_timestamp', 'task_event', ['timestamp'])
    
    # Create ReminderQueue table
    op.create_table(
        'reminder_queue',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('task_id', sa.String(32), nullable=False),
        sa.Column('reminder_time', sa.DateTime(), nullable=False),
        sa.Column('sent', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.ForeignKeyConstraint(['task_id'], ['todo.id'], ondelete='CASCADE')
    )
    op.create_index('ix_reminder_queue_reminder_time', 'reminder_queue', ['reminder_time'])
    op.create_index('ix_reminder_queue_sent', 'reminder_queue', ['sent'])


def downgrade() -> None:
    # Drop tables in reverse order (respecting foreign keys)
    op.drop_index('ix_reminder_queue_sent', table_name='reminder_queue')
    op.drop_index('ix_reminder_queue_reminder_time', table_name='reminder_queue')
    op.drop_table('reminder_queue')
    
    op.drop_index('ix_task_event_timestamp', table_name='task_event')
    op.drop_index('ix_task_event_task_id', table_name='task_event')
    op.drop_table('task_event')
    
    op.drop_table('task_tag')
    op.drop_table('tag')
    
    op.drop_index('ix_todo_user_id', table_name='todo')
    op.drop_index('ix_todo_next_occurrence', table_name='todo')
    op.drop_index('ix_todo_due_date', table_name='todo')
    op.drop_index('ix_todo_priority', table_name='todo')
    op.drop_table('todo')
    
    op.drop_table('user')