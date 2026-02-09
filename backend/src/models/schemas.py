from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from .enums import Priority, RecurrencePattern, EventType


# User Schemas
class UserBase(BaseModel):
    email: str


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True


# Tag Schemas
class TagBase(BaseModel):
    name: str
    color: Optional[str] = "#gray"


class TagCreate(TagBase):
    pass


class TagResponse(TagBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True


# Task Event Schemas
class TaskEventBase(BaseModel):
    event_type: EventType
    task_id: Optional[str] = None
    task_data: Optional[str] = None
    user_id: Optional[str] = "default_user"


class TaskEventCreate(TaskEventBase):
    pass


class TaskEventResponse(TaskEventBase):
    id: str
    timestamp: datetime

    class Config:
        from_attributes = True


# Reminder Queue Schemas
class ReminderBase(BaseModel):
    task_id: str
    reminder_time: datetime
    sent: bool = False


class ReminderCreate(ReminderBase):
    pass


class ReminderResponse(ReminderBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True


# Todo Schemas
class TodoBase(BaseModel):
    title: str
    description: Optional[str] = None
    is_completed: bool = False
    user_id: str
    
    # Phase V fields
    priority: Optional[Priority] = Priority.MEDIUM
    due_date: Optional[datetime] = None
    reminder_time: Optional[datetime] = None
    reminder_sent: bool = False
    recurrence_pattern: Optional[RecurrencePattern] = RecurrencePattern.NONE
    recurrence_frequency: Optional[int] = 1
    next_occurrence: Optional[datetime] = None
    recurrence_end_date: Optional[datetime] = None
    parent_task_id: Optional[str] = None


class TodoCreate(TodoBase):
    tags: Optional[List[str]] = []  # List of tag IDs


class TodoUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    is_completed: Optional[bool] = None
    priority: Optional[Priority] = None
    due_date: Optional[datetime] = None
    reminder_time: Optional[datetime] = None
    reminder_sent: Optional[bool] = None
    recurrence_pattern: Optional[RecurrencePattern] = None
    recurrence_frequency: Optional[int] = None
    next_occurrence: Optional[datetime] = None
    recurrence_end_date: Optional[datetime] = None
    parent_task_id: Optional[str] = None
    tags: Optional[List[str]] = None  # List of tag IDs


class TodoResponse(TodoBase):
    id: str
    created_at: datetime
    updated_at: datetime
    tags: List[TagResponse] = []
    events: List[TaskEventResponse] = []
    reminders: List[ReminderResponse] = []
    
    # Computed properties
    is_overdue: bool = False
    is_recurring: bool = False

    class Config:
        from_attributes = True