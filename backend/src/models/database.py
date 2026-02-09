from datetime import datetime
import uuid
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func
import sqlalchemy.types as types


Base = declarative_base()


# Custom type to handle both SQLite and PostgreSQL UUIDs
class GUID(types.TypeDecorator):
    impl = String(32)
    
    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(UUID(as_uuid=False))
        else:
            return dialect.type_descriptor(String(32))


# Association table for many-to-many relationship between Todo and Tag
task_tag = Table(
    'task_tag',
    Base.metadata,
    Column('task_id', GUID, ForeignKey('todo.id')),
    Column('tag_id', GUID, ForeignKey('tag.id'))
)


class User(Base):
    __tablename__ = 'user'

    id = Column(GUID, primary_key=True, default=lambda: uuid.uuid4().hex)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to todos
    todos = relationship("Todo", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id='{self.id}', email='{self.email}')>"


class Todo(Base):
    __tablename__ = 'todo'

    id = Column(GUID, primary_key=True, default=lambda: uuid.uuid4().hex)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    is_completed = Column(Boolean, default=False)
    user_id = Column(GUID, ForeignKey('user.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Phase V fields
    priority = Column(String, default="MEDIUM")
    due_date = Column(DateTime, nullable=True)
    reminder_time = Column(DateTime, nullable=True)
    reminder_sent = Column(Boolean, default=False)
    recurrence_pattern = Column(String, default="NONE")
    recurrence_frequency = Column(Integer, default=1)
    next_occurrence = Column(DateTime, nullable=True)
    recurrence_end_date = Column(DateTime, nullable=True)
    parent_task_id = Column(GUID, ForeignKey('todo.id'), nullable=True)

    # Relationships
    user = relationship("User", back_populates="todos")
    tags = relationship("Tag", secondary=task_tag, back_populates="todos")
    events = relationship("TaskEvent", back_populates="todo", cascade="all, delete-orphan")
    reminders = relationship("ReminderQueue", back_populates="todo", cascade="all, delete-orphan")
    children = relationship("Todo", back_populates="parent", remote_side=[id])
    parent = relationship("Todo", back_populates="children", remote_side=[id])
    
    @property
    def is_overdue(self):
        """Check if the task is overdue."""
        if self.is_completed or not self.due_date:
            return False
        return datetime.utcnow() > self.due_date

    @property
    def is_recurring(self):
        """Check if the task has a recurrence pattern."""
        return self.recurrence_pattern != "NONE"

    def __repr__(self):
        return f"<Todo(id='{self.id}', title='{self.title}', completed={self.is_completed})>"


class Tag(Base):
    __tablename__ = 'tag'

    id = Column(GUID, primary_key=True, default=lambda: uuid.uuid4().hex)
    name = Column(String, unique=True, nullable=False)
    color = Column(String, default="#gray")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to todos
    todos = relationship("Todo", secondary=task_tag, back_populates="tags")

    def __repr__(self):
        return f"<Tag(id='{self.id}', name='{self.name}', color='{self.color}')>"


class TaskEvent(Base):
    __tablename__ = 'task_event'

    id = Column(GUID, primary_key=True, default=lambda: uuid.uuid4().hex)
    event_type = Column(String, nullable=False)  # Using string instead of enum for simplicity
    task_id = Column(GUID, ForeignKey('todo.id'), nullable=True)
    task_data = Column(Text, nullable=True)
    user_id = Column(String, default='default_user')  # Default value as per schema
    timestamp = Column(DateTime, default=datetime.utcnow)

    # Relationship to todo
    todo = relationship("Todo", back_populates="events")

    def __repr__(self):
        return f"<TaskEvent(id='{self.id}', event_type='{self.event_type}', task_id='{self.task_id}')>"


class ReminderQueue(Base):
    __tablename__ = 'reminder_queue'

    id = Column(GUID, primary_key=True, default=lambda: uuid.uuid4().hex)
    task_id = Column(GUID, ForeignKey('todo.id'), nullable=False)
    reminder_time = Column(DateTime, nullable=False)
    sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to todo
    todo = relationship("Todo", back_populates="reminders")

    def __repr__(self):
        return f"<ReminderQueue(id='{self.id}', task_id='{self.task_id}', sent={self.sent})>"