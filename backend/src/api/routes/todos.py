from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from src.config.database import get_db
from src.models.schemas import TodoCreate, TodoUpdate, TodoResponse
from src.crud.todos import get_todos, get_todo_by_id, create_todo, update_todo, delete_todo, search_todos
from src.services.event_service import publish_task_event
from src.models.enums import EventType
import asyncio
from src.kafka.kafka_producer import publish_reminder_event

router = APIRouter()


@router.post("/", response_model=TodoResponse)
async def create_todo_endpoint(todo: TodoCreate, db: Session = Depends(get_db)):
    db_todo = create_todo(db, todo, "default_user")
    await publish_task_event(EventType.CREATED, db_todo.id, todo.model_dump(), "default_user", db)
    return db_todo


@router.get("/", response_model=List[TodoResponse])
async def get_todos_endpoint(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, le=100),
    priority: Optional[str] = Query(None),
    tags: List[str] = Query([]),
    completed: Optional[bool] = Query(None),
    due_date_start: Optional[datetime] = Query(None),
    due_date_end: Optional[datetime] = Query(None),
    db: Session = Depends(get_db)
):
    filters = {
        "skip": skip,
        "limit": limit,
        "priority": priority,
        "tags": tags,
        "completed": completed,
        "due_date_start": due_date_start,
        "due_date_end": due_date_end
    }
    return get_todos(db, **filters)


@router.get("/upcoming", response_model=List[TodoResponse])
async def get_upcoming_todos_endpoint(db: Session = Depends(get_db)):
    # Get todos due in the next 7 days
    start_date = datetime.utcnow()
    end_date = start_date + timedelta(days=7)
    
    filters = {
        "skip": 0,
        "limit": 100,
        "due_date_start": start_date,
        "due_date_end": end_date,
        "completed": False
    }
    return get_todos(db, **filters)


@router.get("/overdue", response_model=List[TodoResponse])
async def get_overdue_todos_endpoint(db: Session = Depends(get_db)):
    # Get todos that are past due and not completed
    now = datetime.utcnow()
    
    filters = {
        "skip": 0,
        "limit": 100,
        "due_date_end": now,
        "completed": False
    }
    return get_todos(db, **filters)


@router.get("/search", response_model=List[TodoResponse])
async def search_todos_endpoint(q: str, db: Session = Depends(get_db)):
    if not q:
        raise HTTPException(status_code=400, detail="Query parameter 'q' is required")
    return search_todos(db, q)


@router.get("/{todo_id}", response_model=TodoResponse)
async def get_todo_endpoint(todo_id: str, db: Session = Depends(get_db)):
    db_todo = get_todo_by_id(db, todo_id)
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return db_todo


@router.put("/{todo_id}", response_model=TodoResponse)
async def update_todo_endpoint(todo_id: str, todo: TodoUpdate, db: Session = Depends(get_db)):
    db_todo = update_todo(db, todo_id, todo)
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    await publish_task_event(EventType.UPDATED, db_todo.id, todo.model_dump(), "default_user", db)
    return db_todo


@router.delete("/{todo_id}")
async def delete_todo_endpoint(todo_id: str, db: Session = Depends(get_db)):
    success = delete_todo(db, todo_id)
    if not success:
        raise HTTPException(status_code=404, detail="Todo not found")
    await publish_task_event(EventType.DELETED, todo_id, {}, "default_user", db)
    return {"message": "Todo deleted successfully"}


@router.post("/{todo_id}/complete", response_model=TodoResponse)
async def complete_todo_endpoint(todo_id: str, db: Session = Depends(get_db)):
    db_todo = get_todo_by_id(db, todo_id)
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    # Update the todo as completed
    update_data = TodoUpdate(is_completed=True)
    updated_todo = update_todo(db, todo_id, update_data)
    
    # If it's a recurring task, create the next occurrence
    if updated_todo.is_recurring:
        from src.services.recurring_service import create_next_occurrence
        next_todo = create_next_occurrence(updated_todo, db)
        await publish_task_event(EventType.CREATED, next_todo.id, next_todo.__dict__, "default_user", db)
    
    await publish_task_event(EventType.COMPLETED, updated_todo.id, updated_todo.__dict__, "default_user", db)
    return updated_todo