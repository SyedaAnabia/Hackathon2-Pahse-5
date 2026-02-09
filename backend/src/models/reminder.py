from sqlmodel import SQLModel, Field, Relationship
from typing import Optional
from datetime import datetime
import uuid

class ReminderQueueBase(SQLModel):
    task_id: uuid.UUID
    user_id: uuid.UUID
    reminder_time: datetime
    is_sent: bool = Field(default=False)
    notification_method: str = Field(default="email", max_length=20)


class ReminderQueue(ReminderQueueBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    task_id: uuid.UUID = Field(foreign_key="todo.id")
    user_id: uuid.UUID = Field(foreign_key="user.id")
    reminder_time: datetime
    is_sent: bool = Field(default=False)
    notification_method: str = Field(default="email", max_length=20)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationship to task
    task: Optional["Todo"] = Relationship(back_populates="reminders")


class ReminderQueueCreate(ReminderQueueBase):
    pass


class ReminderQueueRead(ReminderQueueBase):
    id: uuid.UUID
    created_at: datetime