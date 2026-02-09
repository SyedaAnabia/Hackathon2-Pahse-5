from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
import uuid
from datetime import datetime


# Association table for many-to-many relationship between Todo and Tag
class TodoTagLink(SQLModel, table=True):
    todo_id: uuid.UUID = Field(foreign_key="todo.id", primary_key=True)
    tag_id: uuid.UUID = Field(foreign_key="tag.id", primary_key=True)


class TagBase(SQLModel):
    name: str = Field(min_length=1, max_length=50, unique=True)


class Tag(TagBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(sa_column_kwargs={"nullable": False}, min_length=1, max_length=50, unique=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Many-to-many relationship with Todo through TodoTagLink
    todos: List["Todo"] = Relationship(back_populates="tags", link_model=TodoTagLink)


class TagCreate(TagBase):
    pass


class TagResponse(TagBase):
    id: uuid.UUID
    created_at: datetime