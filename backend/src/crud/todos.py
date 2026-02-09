from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import List, Optional
from datetime import datetime
from src.models.database import Todo, Tag
from src.models.schemas import TodoCreate, TodoUpdate
from src.kafka.kafka_producer import publish_reminder_event
import asyncio


def get_todos(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    priority: Optional[str] = None,
    tags: Optional[List[str]] = None,
    completed: Optional[bool] = None,
    due_date_start: Optional[datetime] = None,
    due_date_end: Optional[datetime] = None
) -> List[Todo]:
    query = db.query(Todo)

    # Apply filters
    if priority:
        query = query.filter(Todo.priority == priority)
    
    if completed is not None:
        query = query.filter(Todo.is_completed == completed)
    
    if due_date_start:
        query = query.filter(Todo.due_date >= due_date_start)
    
    if due_date_end:
        query = query.filter(Todo.due_date <= due_date_end)
    
    # Handle tags filter
    if tags:
        query = query.join(Todo.tags).filter(Tag.id.in_(tags))

    todos = query.offset(skip).limit(limit).all()
    return todos


def get_todo_by_id(db: Session, todo_id: str) -> Optional[Todo]:
    return db.query(Todo).filter(Todo.id == todo_id).first()


def create_todo(db: Session, todo: TodoCreate, user_id: str) -> Todo:
    # Prepare the todo data excluding tags since they need special handling
    todo_data = todo.model_dump()
    tag_ids = todo_data.pop('tags', [])
    
    # Create the todo object
    db_todo = Todo(**todo_data)
    db_todo.user_id = user_id  # Ensure user_id is set
    
    # Add the todo to the session
    db.add(db_todo)
    db.flush()  # Flush to get the ID without committing
    
    # Handle tags
    if tag_ids:
        tags = db.query(Tag).filter(Tag.id.in_(tag_ids)).all()
        db_todo.tags.extend(tags)
    
    db.commit()
    db.refresh(db_todo)
    
    # Publish reminder event to Kafka if reminder time is set
    if db_todo.reminder_time:
        asyncio.create_task(publish_reminder_event(
            task_id=db_todo.id,
            user_id=db_todo.user_id,
            reminder_time=db_todo.reminder_time.isoformat(),
            notification_method="email"  # Default notification method
        ))
    
    return db_todo


def update_todo(db: Session, todo_id: str, todo_update: TodoUpdate) -> Optional[Todo]:
    db_todo = get_todo_by_id(db, todo_id)
    if not db_todo:
        return None

    # Prepare the update data
    update_data = todo_update.model_dump(exclude_unset=True)
    tag_ids = update_data.pop('tags', None)
    
    # Store old reminder_time to check if it changed
    old_reminder_time = db_todo.reminder_time
    
    # Update the todo fields
    for key, value in update_data.items():
        setattr(db_todo, key, value)
    
    # Handle tags if provided
    if tag_ids is not None:
        # Clear existing tags
        db_todo.tags.clear()
        # Add new tags
        if tag_ids:
            tags = db.query(Tag).filter(Tag.id.in_(tag_ids)).all()
            db_todo.tags.extend(tags)
    
    db_todo.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_todo)
    
    # Publish reminder event to Kafka if reminder time is set and it's different from the old one
    if db_todo.reminder_time and db_todo.reminder_time != old_reminder_time:
        asyncio.create_task(publish_reminder_event(
            task_id=db_todo.id,
            user_id=db_todo.user_id,
            reminder_time=db_todo.reminder_time.isoformat(),
            notification_method="email"  # Default notification method
        ))
    
    return db_todo


def delete_todo(db: Session, todo_id: str) -> bool:
    db_todo = get_todo_by_id(db, todo_id)
    if not db_todo:
        return False
    
    db.delete(db_todo)
    db.commit()
    return True


def search_todos(db: Session, query: str) -> List[Todo]:
    # Search in title and description
    todos = db.query(Todo).filter(
        or_(
            Todo.title.contains(query),
            Todo.description.contains(query)
        )
    ).all()
    return todos