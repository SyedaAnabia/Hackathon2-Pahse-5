from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
import uuid

# Join table for many-to-many relationship
class TodoTagLink(SQLModel, table=True):
    todo_id: uuid.UUID = Field(foreign_key="todo.id", primary_key=True)
    tag_id: uuid.UUID = Field(foreign_key="tag.id", primary_key=True)


class TagBase(SQLModel):
    name: str = Field(min_length=1, max_length=50, unique=True)
    color: Optional[str] = Field(default="#000000", max_length=7)  # Hex color code


class Tag(TagBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(sa_column_kwargs={"nullable": False}, min_length=1, max_length=50, unique=True)
    color: Optional[str] = Field(default="#000000", max_length=7)

    # Relationship to todos through join table
    todos: List["Todo"] = Relationship(back_populates="tags", link_model=TodoTagLink)


class TagCreate(TagBase):
    pass


class TagRead(TagBase):
    id: uuid.UUID