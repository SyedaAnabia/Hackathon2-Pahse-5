from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from src.models.database import Todo
from src.models.enums import RecurrencePattern
import uuid
from src.kafka.kafka_producer import publish_reminder_event
import asyncio


def calculate_next_occurrence(todo: Todo) -> datetime:
    """
    Calculate the next occurrence date based on the recurrence pattern
    """
    if not todo.next_occurrence:
        # If no next occurrence is set, use the due date as the starting point
        current_date = todo.due_date or datetime.utcnow()
    else:
        current_date = todo.next_occurrence

    if todo.recurrence_pattern == RecurrencePattern.DAILY:
        next_date = current_date + timedelta(days=todo.recurrence_frequency)
    elif todo.recurrence_pattern == RecurrencePattern.WEEKLY:
        next_date = current_date + timedelta(weeks=todo.recurrence_frequency)
    elif todo.recurrence_pattern == RecurrencePattern.MONTHLY:
        # For monthly, we'll add the month(s) to the current date
        # This handles months with different numbers of days appropriately
        import calendar
        year = current_date.year
        month = current_date.month + todo.recurrence_frequency
        
        # Adjust year if we've gone past December
        while month > 12:
            year += 1
            month -= 12
            
        # Get the number of days in the target month
        max_day = calendar.monthrange(year, month)[1]
        day = min(current_date.day, max_day)
        
        next_date = current_date.replace(year=year, month=month, day=day)
    else:
        # For any other pattern, return None (no recurrence)
        return None

    # If there's an end date for the recurrence, check if we've exceeded it
    if todo.recurrence_end_date and next_date > todo.recurrence_end_date:
        return None

    return next_date


def create_next_occurrence(todo: Todo, db: Session) -> Todo:
    """
    Creates a new occurrence of a recurring task
    """
    next_due_date = calculate_next_occurrence(todo)
    
    if next_due_date is None:
        # No more occurrences should be created
        return None

    # Create a new todo with the same properties as the original
    new_todo = Todo(
        title=todo.title,
        description=todo.description,
        user_id=todo.user_id,
        priority=todo.priority,
        due_date=next_due_date,
        reminder_time=todo.reminder_time,
        reminder_sent=False,  # Reset reminder status for new occurrence
        recurrence_pattern=todo.recurrence_pattern,
        recurrence_frequency=todo.recurrence_frequency,
        recurrence_end_date=todo.recurrence_end_date,
        parent_task_id=todo.parent_task_id or todo.id  # Link to original parent or self
    )

    # Copy tags from the original task
    new_todo.tags = todo.tags

    db.add(new_todo)
    db.commit()
    db.refresh(new_todo)

    # Publish reminder event to Kafka if reminder time is set
    if new_todo.reminder_time:
        asyncio.create_task(publish_reminder_event(
            task_id=new_todo.id,
            user_id=new_todo.user_id,
            reminder_time=new_todo.reminder_time.isoformat(),
            notification_method="email"  # Default notification method
        ))

    return new_todo