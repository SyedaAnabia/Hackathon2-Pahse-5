# Todo Chatbot Application - Phase V Database Setup

## Database Models

This implementation includes the following models:

### Todo Model
- `id`: UUID primary key
- `title`: Task title (required, max 200 chars)
- `description`: Task description (optional, max 1000 chars)
- `is_completed`: Boolean indicating completion status
- `priority`: Enum (LOW, MEDIUM, HIGH)
- `due_date`: DateTime for task deadline
- `reminder_sent`: Boolean indicating if reminder was sent
- `recurrence_pattern`: Enum (NONE, DAILY, WEEKLY, MONTHLY, YEARLY)
- `recurrence_end_date`: DateTime for recurrence end
- `parent_task_id`: UUID for recurring tasks
- `user_id`: Foreign key to user
- `created_at`: Timestamp
- `updated_at`: Timestamp

### Tag Model
- `id`: UUID primary key
- `name`: Tag name (unique, max 50 chars)
- `color`: Hex color code (default #000000)

### TaskEvent Model
- `id`: UUID primary key
- `event_type`: Enum (CREATED, UPDATED, COMPLETED, DELETED)
- `task_id`: Foreign key to todo
- `user_id`: Foreign key to user
- `task_data`: JSON string for task snapshot
- `created_at`: Timestamp

### ReminderQueue Model
- `id`: UUID primary key
- `task_id`: Foreign key to todo
- `user_id`: Foreign key to user
- `reminder_time`: DateTime for reminder
- `is_sent`: Boolean indicating if reminder was sent
- `notification_method`: String (default "email")
- `created_at`: Timestamp

## Running Migrations

### Prerequisites
- Python 3.8+
- PostgreSQL database
- Environment variables set:
  - `DATABASE_URL`: Database connection string

### Steps

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set your database URL in the environment:
```bash
export DATABASE_URL=postgresql://username:password@localhost:5432/database_name
```

3. Run the migration:
```bash
cd backend
alembic upgrade head
```

4. To create a new migration if needed:
```bash
alembic revision --autogenerate -m "Description of changes"
```

## Example Queries

### Creating a task with tags:
```python
from sqlmodel import Session
from models.todo import TodoCreate
from models.enums import Priority
from services.todo_service import create_todo
from uuid import UUID

# Create a new todo with tags
todo_data = TodoCreate(
    title="Complete project proposal",
    description="Finish the project proposal document",
    priority=Priority.HIGH,
    due_date=datetime(2023, 12, 31, 23, 59, 59),
    tag_names=["work", "urgent"]
)

user_id = UUID("some-user-id")
created_todo = create_todo(session, todo_data, user_id)
```

### Searching by priority:
```python
from services.todo_service import get_todos_by_user
from models.enums import Priority

# Get all high priority tasks for a user
high_priority_tasks = get_todos_by_user(
    session=session,
    user_id=user_id,
    priority=Priority.HIGH
)
```

### Getting upcoming tasks:
```python
from services.todo_service import get_upcoming_tasks

# Get tasks due in the next 7 days
upcoming_tasks = get_upcoming_tasks(
    session=session,
    user_id=user_id,
    days_ahead=7
)
```

### Creating a task event:
```python
from services.todo_service import create_task_event
from models.enums import EventType

# Log when a task is created
event = create_task_event(
    session=session,
    event_type=EventType.CREATED,
    task_id=task_id,
    user_id=user_id
)
```

### Scheduling a reminder:
```python
from services.todo_service import schedule_reminder
from datetime import datetime, timedelta

# Schedule a reminder 1 day before due date
reminder_time = task.due_date - timedelta(days=1)
reminder = schedule_reminder(
    session=session,
    task_id=task_id,
    user_id=user_id,
    reminder_time=reminder_time
)
```

## Database Indexes

The following indexes are created for performance:
- `ix_todo_due_date`: On due_date column of todo table
- `ix_todo_priority`: On priority column of todo table
- `ix_reminder_queue_next_occurrence`: On reminder_time column of reminder_queue table
- `ix_reminder_queue_is_sent`: On is_sent column of reminder_queue table

## Enums

### Priority
- LOW: "low"
- MEDIUM: "medium"
- HIGH: "high"

### RecurrencePattern
- NONE: "none"
- DAILY: "daily"
- WEEKLY: "weekly"
- MONTHLY: "monthly"
- YEARLY: "yearly"

### EventType
- CREATED: "created"
- UPDATED: "updated"
- COMPLETED: "completed"
- DELETED: "deleted"