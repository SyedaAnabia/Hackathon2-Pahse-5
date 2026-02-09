from sqlalchemy.orm import Session
from src.models.database import TaskEvent
from src.models.enums import EventType
import json
from src.kafka.kafka_producer import publish_task_event as kafka_publish_task_event, publish_task_update
import asyncio


async def publish_task_event_to_db(
    event_type: EventType,
    task_id: str,
    task_data: dict,
    user_id: str,
    db: Session
):
    """
    Creates and saves a new task event to the database
    """
    event = TaskEvent(
        event_type=event_type.value,
        task_id=task_id,
        task_data=json.dumps(task_data) if task_data else None,
        user_id=user_id
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


async def publish_task_event(
    event_type: EventType,
    task_id: str,
    task_data: dict,
    user_id: str,
    db: Session
):
    """
    Publishes a task event to both the database and Kafka
    """
    # Save to database
    event = await publish_task_event_to_db(event_type, task_id, task_data, user_id, db)
    
    # Publish to Kafka in the background to not block the API thread
    asyncio.create_task(kafka_publish_task_event(
        event_type=event_type.value,
        task_id=task_id,
        task_data=task_data,
        user_id=user_id
    ))
    
    # Also publish to WebSocket topic
    asyncio.create_task(publish_task_update(
        event_type=event_type.value,
        task_id=task_id,
        task_data=task_data,
        user_id=user_id
    ))
    
    return event