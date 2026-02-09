from sqlmodel import SQLModel, Field, Relationship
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


class TodoBase(SQLModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    is_completed: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Advanced features
    due_date: Optional[datetime] = Field(default=None)
    priority: PriorityEnum = Field(default=PriorityEnum.MEDIUM)
    recurrence_rule: Optional[RecurrenceRuleEnum] = Field(default=None)
    parent_task_id: Optional[uuid.UUID] = Field(default=None, foreign_key="todo.id")


class Todo(TodoBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    
    # Foreign key relationships
    user_id: uuid.UUID = Field(foreign_key="user.id")
    
    # Relationships
    user: Optional["User"] = Relationship(back_populates="todos")
    children: List["Todo"] = Relationship(back_populates="parent", sa_relationship_kwargs={
        "remote_side": "[Todo.id]"
    })
    parent: Optional["Todo"] = Relationship(back_populates="children", sa_relationship_kwargs={
        "remote_side": "[Todo.id]"
    })
    tags: List["Tag"] = Relationship(back_populates="todos", link_model="TodoTagLink")
    
    # Update the updated_at field automatically
    @Field(default=None)
    def updated_at(self) -> datetime:
        return datetime.utcnow()


class TodoCreate(TodoBase):
    tag_names: Optional[List[str]] = Field(default=[])


class TodoUpdate(SQLModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    is_completed: Optional[bool] = None
    due_date: Optional[datetime] = None
    priority: Optional[PriorityEnum] = None
    recurrence_rule: Optional[RecurrenceRuleEnum] = None
    parent_task_id: Optional[uuid.UUID] = None
    tag_names: Optional[List[str]] = Field(default=None)


class TodoResponse(TodoBase):
    id: uuid.UUID
    user_id: uuid.UUID
    tag_names: List[str] = Field(default=[])
    
    class Config:
        from_attributes = True