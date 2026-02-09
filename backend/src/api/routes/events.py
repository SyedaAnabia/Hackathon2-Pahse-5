from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from src.config.database import get_db
from src.models.schemas import TaskEventResponse
from src.models.database import TaskEvent

router = APIRouter()


@router.get("/", response_model=List[TaskEventResponse])
async def get_events(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    events = db.query(TaskEvent).offset(skip).limit(limit).all()
    return events


@router.get("/task/{task_id}", response_model=List[TaskEventResponse])
async def get_events_for_task(task_id: str, db: Session = Depends(get_db)):
    events = db.query(TaskEvent).filter(TaskEvent.task_id == task_id).all()
    return events