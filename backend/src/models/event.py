from sqlmodel import SQLModel, Field, Relationship
from typing import Optional
from datetime import datetime
import uuid
from .enums import EventType

class TaskEventBase(SQLModel):
    event_type: EventType
    task_id: uuid.UUID
    user_id: uuid.UUID
    task_data: Optional[str] = Field(default=None)  # JSON string for task snapshot


class TaskEvent(TaskEventBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    event_type: EventType
    task_id: uuid.UUID = Field(foreign_key="todo.id")
    user_id: uuid.UUID = Field(foreign_key="user.id")
    task_data: Optional[str] = Field(default=None)  # JSON string for task snapshot
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationship to task
    task: Optional["Todo"] = Relationship(back_populates="events")


class TaskEventCreate(TaskEventBase):
    pass


class TaskEventRead(TaskEventBase):
    id: uuid.UUID
    created_at: datetime