import asyncio
import json
import logging
import os
import uuid
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from aiokafka import AIOKafkaConsumer
import calendar

# Import the models from the backend
import sys
import inspect
import os

# Get the current working directory
current_dir = os.path.dirname(os.path.abspath(__file__))
# Get the parent directory (root)
parent_dir = os.path.dirname(current_dir)
# Add the backend/src path to sys.path
backend_src_path = os.path.join(parent_dir, 'backend', 'src')
sys.path.insert(0, backend_src_path)

from models.database import Todo
from models.enums import RecurrencePattern


# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./todo_app.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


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


def create_next_occurrence(todo: Todo, db_session):
    """
    Creates a new occurrence of a recurring task
    """
    next_due_date = calculate_next_occurrence(todo)
    
    if next_due_date is None:
        # No more occurrences should be created
        logger.info(f"No more occurrences for task {todo.id}")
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

    db_session.add(new_todo)
    db_session.commit()
    db_session.refresh(new_todo)

    logger.info(f"Created next occurrence for task {todo.id}: new task {new_todo.id}")
    return new_todo


async def consume_task_completed_events():
    """
    Consume task completed events from Kafka and handle recurring tasks
    """
    kafka_bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    consumer = AIOKafkaConsumer(
        'task-events',
        bootstrap_servers=kafka_bootstrap_servers,
        value_deserializer=lambda x: json.loads(x.decode('utf-8')),
        group_id="recurring-task-service-group"
    )

    await consumer.start()
    logger.info("Started consuming task completed events")

    try:
        async for msg in consumer:
            try:
                event_data = msg.value
                event_type = event_data.get("event_type")
                
                # Only process completed events
                if event_type == "COMPLETED":
                    task_id = event_data.get("task_id")
                    
                    # Get the completed task from the database
                    db = SessionLocal()
                    try:
                        completed_task = db.query(Todo).filter(Todo.id == task_id).first()
                        
                        if completed_task and completed_task.is_recurring:
                            logger.info(f"Processing recurring task completion: {task_id}")
                            
                            # Create the next occurrence
                            create_next_occurrence(completed_task, db)
                        else:
                            logger.debug(f"Task {task_id} is not recurring, skipping")
                            
                    finally:
                        db.close()
                        
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                
    finally:
        await consumer.stop()


if __name__ == "__main__":
    logger.info("Starting Recurring Task Service")
    try:
        asyncio.run(consume_task_completed_events())
    except KeyboardInterrupt:
        logger.info("Recurring Task Service shutting down")