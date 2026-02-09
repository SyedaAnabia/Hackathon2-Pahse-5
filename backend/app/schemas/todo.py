from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid
from enum import Enum


class PriorityEnum(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RecurrenceRuleEnum(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class TodoBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    is_completed: bool = False
    
    # Advanced features
    due_date: Optional[datetime] = None
    priority: PriorityEnum = PriorityEnum.MEDIUM
    recurrence_rule: Optional[RecurrenceRuleEnum] = None
    parent_task_id: Optional[uuid.UUID] = None


class TodoCreate(TodoBase):
    tag_names: Optional[List[str]] = Field(default=[])


class TodoUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    is_completed: Optional[bool] = None
    due_date: Optional[datetime] = None
    priority: Optional[PriorityEnum] = None
    recurrence_rule: Optional[RecurrenceRuleEnum] = None
    parent_task_id: Optional[uuid.UUID] = None
    tag_names: Optional[List[str]] = None


class TodoResponse(TodoBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    tag_names: List[str] = []
    
    class Config:
        from_attributes = True