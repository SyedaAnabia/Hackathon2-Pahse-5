from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime
import uuid
from pydantic import validator
from .enums import Priority, RecurrencePattern
from .tag import TodoTagLink  # Add this import


class TodoBase(SQLModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    is_completed: bool = Field(default=False)
    priority: Priority = Field(default=Priority.MEDIUM)
    due_date: Optional[datetime] = Field(default=None)
    reminder_sent: bool = Field(default=False)
    recurrence_pattern: Optional[RecurrencePattern] = Field(default=RecurrencePattern.NONE)
    recurrence_end_date: Optional[datetime] = Field(default=None)
    parent_task_id: Optional[uuid.UUID] = Field(default=None, foreign_key="todo.id")


class Todo(TodoBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    title: str = Field(sa_column_kwargs={"nullable": False}, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    is_completed: bool = Field(default=False)
    priority: Priority = Field(default=Priority.MEDIUM)
    due_date: Optional[datetime] = Field(default=None)
    reminder_sent: bool = Field(default=False)
    recurrence_pattern: Optional[RecurrencePattern] = Field(default=RecurrencePattern.NONE)
    recurrence_end_date: Optional[datetime] = Field(default=None)
    parent_task_id: Optional[uuid.UUID] = Field(default=None, foreign_key="todo.id")

    user_id: uuid.UUID = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: Optional["User"] = Relationship(back_populates="todos")
    messages: List["Message"] = Relationship(back_populates="todo")
    tags: List["Tag"] = Relationship(
        back_populates="todos",
        link_model=TodoTagLink
    )
    events: List["TaskEvent"] = Relationship(back_populates="task")
    reminders: List["ReminderQueue"] = Relationship(back_populates="task")
    child_tasks: List["Todo"] = Relationship(sa_relationship_kwargs={
        "remote_side": "Todo.id",
        "primaryjoin": "Todo.id == Todo.parent_task_id"
    })


class TodoCreate(TodoBase):
    tag_names: Optional[List[str]] = []


class TodoRead(TodoBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    tags: List["TagRead"] = []
    child_tasks: List["TodoRead"] = []


class TodoUpdate(SQLModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    is_completed: Optional[bool] = None
    priority: Optional[Priority] = None
    due_date: Optional[datetime] = None
    reminder_sent: Optional[bool] = None
    recurrence_pattern: Optional[RecurrencePattern] = None
    recurrence_end_date: Optional[datetime] = None
    tag_names: Optional[List[str]] = []