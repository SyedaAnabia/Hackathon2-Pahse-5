from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import Session, select, func
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from ..database.session import get_session
from ..models.todo import Todo, TodoCreate, TodoRead, TodoUpdate, PriorityEnum
from ..models.tag import Tag, TagCreate, TodoTagLink
from ..api.auth import get_current_user
from ..services.todo_service import (
    create_todo,
    get_todos_by_user,
    get_todo_by_id_and_user,
    update_todo_by_id_and_user,
    delete_todo_by_id_and_user,
    toggle_todo_completion
)
from ..kafka.event_publisher import EventPublisher
from ..services.todo_service import get_session_context


router = APIRouter(tags=["todos"])


@router.get("/todos", response_model=List[TodoRead])
async def read_todos(
    completed: Optional[bool] = None,
    priority: Optional[PriorityEnum] = None,
    due_date_from: Optional[datetime] = None,
    due_date_to: Optional[datetime] = None,
    tag: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: Optional[str] = Query(None, regex="^(created_at|due_date|priority)$"),
    sort_order: Optional[str] = Query("asc", regex="^(asc|desc)$"),
    skip: int = 0,
    limit: int = 100,
    current_user: dict = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Retrieve todos with advanced filtering, searching, and sorting."""
    user_id = UUID(current_user["user_id"])
    
    # Base query
    query = select(Todo).where(Todo.user_id == user_id)
    
    # Apply filters
    if completed is not None:
        query = query.where(Todo.is_completed == completed)
    
    if priority is not None:
        query = query.where(Todo.priority == priority)
    
    if due_date_from:
        query = query.where(Todo.due_date >= due_date_from)
    
    if due_date_to:
        query = query.where(Todo.due_date <= due_date_to)
    
    if search:
        query = query.where(func.lower(Todo.title).contains(search.lower()) | 
                           func.lower(Todo.description).contains(search.lower()))
    
    # Apply tag filter
    if tag:
        query = query.join(TodoTagLink).join(Tag).where(Tag.name == tag)
    
    # Apply sorting
    if sort_by:
        if sort_by == "created_at":
            query = query.order_by(Todo.created_at.desc() if sort_order == "desc" else Todo.created_at.asc())
        elif sort_by == "due_date":
            query = query.order_by(Todo.due_date.desc() if sort_order == "desc" else Todo.due_date.asc())
        elif sort_by == "priority":
            query = query.order_by(Todo.priority.desc() if sort_order == "desc" else Todo.priority.asc())
    
    # Apply pagination
    query = query.offset(skip).limit(limit)
    
    todos = session.exec(query).all()
    return todos


@router.post("/todos", response_model=TodoRead, status_code=status.HTTP_201_CREATED)
async def create_todo_endpoint(
    todo: TodoCreate,
    current_user: dict = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Create a new todo for the authenticated user."""
    user_id = UUID(current_user["user_id"])
    created_todo = create_todo(session, todo, user_id)
    
    # Publish event for audit service
    await EventPublisher.publish_task_created(
        str(created_todo.id),
        str(user_id),
        created_todo.title
    )
    
    # If due date is set, schedule a reminder
    if created_todo.due_date:
        await EventPublisher.publish_reminder_needed(
            str(created_todo.id),
            str(user_id),
            created_todo.due_date,
            created_todo.title
        )
    
    return created_todo


@router.get("/todos/{todo_id}", response_model=TodoRead)
async def read_todo(
    todo_id: UUID,
    current_user: dict = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Retrieve a specific todo by ID for the authenticated user."""
    user_id = UUID(current_user["user_id"])
    db_todo = get_todo_by_id_and_user(session, todo_id, user_id)
    if not db_todo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Todo not found"
        )

    return db_todo


@router.put("/todos/{todo_id}", response_model=TodoRead)
async def update_todo(
    todo_id: UUID,
    todo_update: TodoUpdate,
    current_user: dict = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Update a specific todo by ID for the authenticated user."""
    user_id = UUID(current_user["user_id"])
    updated_todo = update_todo_by_id_and_user(session, todo_id, user_id, todo_update)
    if not updated_todo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Todo not found"
        )
    
    # Publish event for audit service
    changes = {}
    for field, value in todo_update.dict(exclude_unset=True).items():
        if hasattr(updated_todo, field):
            old_value = getattr(updated_todo, field)
            if old_value != value:
                changes[field] = {"old": old_value, "new": value}
    
    if changes:
        await EventPublisher.publish_task_updated(
            str(todo_id),
            str(user_id),
            changes
        )
    
    # If due date is updated, schedule a new reminder
    if todo_update.due_date:
        await EventPublisher.publish_reminder_needed(
            str(todo_id),
            str(user_id),
            todo_update.due_date,
            updated_todo.title
        )

    return updated_todo


@router.patch("/todos/{todo_id}/complete", response_model=TodoRead)
async def toggle_todo_complete(
    todo_id: UUID,
    current_user: dict = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Toggle the completion status of a specific todo."""
    user_id = UUID(current_user["user_id"])
    toggled_todo = toggle_todo_completion(session, todo_id, user_id)
    if not toggled_todo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Todo not found"
        )
    
    # Publish event for audit service and recurring task service
    await EventPublisher.publish_task_completed(str(todo_id), str(user_id))
    
    # If the task has recurrence, trigger the recurring task service
    if toggled_todo.recurrence_pattern:
        await EventPublisher.publish_recurring_task_generated(
            str(toggled_todo.id),
            str(toggled_todo.id)  # Placeholder - in real implementation, this would be the new task ID
        )

    return toggled_todo


@router.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_todo(
    todo_id: UUID,
    current_user: dict = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Delete a specific todo by ID for the authenticated user."""
    user_id = UUID(current_user["user_id"])
    success = delete_todo_by_id_and_user(session, todo_id, user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Todo not found"
        )
    
    # Publish event for audit service
    await EventPublisher.publish_task_deleted(str(todo_id), str(user_id))

    return


@router.post("/todos/tags", response_model=Tag)
def create_tag(
    tag: TagCreate,
    current_user: dict = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Create a new tag."""
    # Check if tag already exists
    existing_tag = session.exec(select(Tag).where(Tag.name == tag.name)).first()
    if existing_tag:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tag with this name already exists"
        )
    
    db_tag = Tag.model_validate(tag)
    session.add(db_tag)
    session.commit()
    session.refresh(db_tag)
    return db_tag


@router.get("/todos/tags", response_model=List[str])
def get_tags(
    current_user: dict = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Get all tags."""
    tags = session.exec(select(Tag.name)).all()
    return tags