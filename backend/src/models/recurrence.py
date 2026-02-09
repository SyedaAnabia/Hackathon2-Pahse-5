from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime
import uuid

class RecurringTaskPatternBase(SQLModel):
    pattern: str = Field(max_length=20)  # daily, weekly, monthly, yearly
    interval: int = Field(default=1)  # e.g., every 2 weeks
    end_date: Optional[datetime] = None
    ends_after_occurrences: Optional[int] = None  # Max number of occurrences


class RecurringTaskPattern(RecurringTaskPatternBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    pattern: str = Field(sa_column_kwargs={"nullable": False}, max_length=20)
    interval: int = Field(default=1)
    end_date: Optional[datetime] = None
    ends_after_occurrences: Optional[int] = None
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Foreign key to the original task
    original_task_id: uuid.UUID = Field(foreign_key="todo.id")


class RecurringTaskPatternCreate(RecurringTaskPatternBase):
    original_task_id: uuid.UUID


class RecurringTaskPatternRead(RecurringTaskPatternBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    original_task_id: uuid.UUID