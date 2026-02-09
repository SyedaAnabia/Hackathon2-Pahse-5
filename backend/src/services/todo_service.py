from sqlmodel import Session, select, and_, func
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta
from ..models.todo import Todo, TodoCreate, TodoUpdate
from ..models.tag import Tag, TodoTagLink
from ..models.event import TaskEvent
from ..models.reminder import ReminderQueue
from ..models.enums import EventType


def create_todo(session: Session, todo: TodoCreate, user_id: UUID) -> Todo:
    """Create a new todo with associated tags"""
    db_todo = Todo.model_validate(todo, update={"user_id": user_id})
    session.add(db_todo)
    session.commit()
    session.refresh(db_todo)
    
    # Handle tags
    if todo.tag_names:
        for tag_name in todo.tag_names:
            # Get or create tag
            tag_stmt = select(Tag).where(Tag.name == tag_name)
            tag = session.exec(tag_stmt).first()
            
            if not tag:
                tag = Tag(name=tag_name)
                session.add(tag)
                session.commit()
                session.refresh(tag)
            
            # Create tag link
            tag_link = TodoTagLink(todo_id=db_todo.id, tag_id=tag.id)
            session.add(tag_link)
        
        session.commit()
        # Refresh to get tags
        db_todo = session.get(Todo, db_todo.id)
    
    return db_todo


def get_todos_by_user(
    session: Session, 
    user_id: UUID, 
    completed: Optional[bool] = None,
    priority: Optional[str] = None,
    due_date_from: Optional[datetime] = None,
    due_date_to: Optional[datetime] = None,
    tag: Optional[str] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 100
) -> List[Todo]:
    """Get todos for a user with optional filters"""
    query = select(Todo).where(Todo.user_id == user_id)
    
    # Apply filters
    if completed is not None:
        query = query.where(Todo.is_completed == completed)
    
    if priority:
        query = query.where(Todo.priority == priority)
    
    if due_date_from:
        query = query.where(Todo.due_date >= due_date_from)
    
    if due_date_to:
        query = query.where(Todo.due_date <= due_date_to)
    
    if search:
        query = query.where(
            Todo.title.contains(search, case_sensitive=False) |
            Todo.description.contains(search, case_sensitive=False)
        )
    
    # Apply tag filter
    if tag:
        query = query.join(TodoTagLink).join(Tag).where(Tag.name == tag)
    
    # Apply pagination
    query = query.offset(skip).limit(limit)
    
    return session.exec(query).all()


def get_todo_by_id_and_user(session: Session, todo_id: UUID, user_id: UUID) -> Optional[Todo]:
    """Get a specific todo by ID for a user"""
    stmt = select(Todo).where(and_(Todo.id == todo_id, Todo.user_id == user_id))
    return session.exec(stmt).first()


def update_todo_by_id_and_user(
    session: Session, 
    todo_id: UUID, 
    user_id: UUID, 
    todo_update: TodoUpdate
) -> Optional[Todo]:
    """Update a specific todo by ID for a user"""
    db_todo = get_todo_by_id_and_user(session, todo_id, user_id)
    if not db_todo:
        return None
    
    # Update fields
    update_data = todo_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_todo, field, value)
    
    session.add(db_todo)
    session.commit()
    session.refresh(db_todo)
    
    # Handle tags if provided
    if todo_update.tag_names is not None:
        # Remove existing tag links
        stmt = select(TodoTagLink).where(TodoTagLink.todo_id == db_todo.id)
        existing_links = session.exec(stmt).all()
        for link in existing_links:
            session.delete(link)
        
        # Add new tag links
        for tag_name in todo_update.tag_names:
            # Get or create tag
            tag_stmt = select(Tag).where(Tag.name == tag_name)
            tag = session.exec(tag_stmt).first()
            
            if not tag:
                tag = Tag(name=tag_name)
                session.add(tag)
                session.commit()
                session.refresh(tag)
            
            # Create tag link
            tag_link = TodoTagLink(todo_id=db_todo.id, tag_id=tag.id)
            session.add(tag_link)
        
        session.commit()
        # Refresh to get updated tags
        db_todo = session.get(Todo, db_todo.id)
    
    return db_todo


def delete_todo_by_id_and_user(session: Session, todo_id: UUID, user_id: UUID) -> bool:
    """Delete a specific todo by ID for a user"""
    db_todo = get_todo_by_id_and_user(session, todo_id, user_id)
    if not db_todo:
        return False
    
    session.delete(db_todo)
    session.commit()
    return True


def toggle_todo_completion(session: Session, todo_id: UUID, user_id: UUID) -> Optional[Todo]:
    """Toggle the completion status of a todo"""
    db_todo = get_todo_by_id_and_user(session, todo_id, user_id)
    if not db_todo:
        return None
    
    db_todo.is_completed = not db_todo.is_completed
    db_todo.updated_at = datetime.utcnow()
    
    session.add(db_todo)
    session.commit()
    session.refresh(db_todo)
    
    return db_todo


def get_upcoming_tasks(session: Session, user_id: UUID, days_ahead: int = 7) -> List[Todo]:
    """Get tasks due in the next N days that are not completed"""
    from_date = datetime.utcnow()
    to_date = datetime.utcnow() + timedelta(days=days_ahead)
    
    stmt = select(Todo).where(
        and_(
            Todo.user_id == user_id,
            Todo.due_date >= from_date,
            Todo.due_date <= to_date,
            Todo.is_completed == False
        )
    ).order_by(Todo.due_date)
    
    return session.exec(stmt).all()


def create_task_event(session: Session, event_type: EventType, task_id: UUID, user_id: UUID, task_data: Optional[str] = None) -> TaskEvent:
    """Create a task event for audit logging"""
    event = TaskEvent(
        event_type=event_type,
        task_id=task_id,
        user_id=user_id,
        task_data=task_data
    )
    session.add(event)
    session.commit()
    session.refresh(event)
    return event


def schedule_reminder(session: Session, task_id: UUID, user_id: UUID, reminder_time: datetime) -> ReminderQueue:
    """Schedule a reminder for a task"""
    reminder = ReminderQueue(
        task_id=task_id,
        user_id=user_id,
        reminder_time=reminder_time
    )
    session.add(reminder)
    session.commit()
    session.refresh(reminder)
    return reminder