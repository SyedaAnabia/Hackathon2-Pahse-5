from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from typing import List
from uuid import UUID

from ..database.session import get_session
from ..models import Todo, TodoCreate, TodoUpdate, TodoResponse, Tag, TagCreate, TodoTagLink
from ..crud.todo_crud import create_todo_with_tags, update_todo_with_tags


router = APIRouter(prefix="/todos", tags=["todos"])


@router.post("/", response_model=TodoResponse)
async def create_todo(
    todo: TodoCreate,
    session: Session = Depends(get_session)
):
    """
    Create a new todo with associated tags.
    If tags don't exist, they will be created.
    """
    db_todo = create_todo_with_tags(session, todo)
    return db_todo


@router.get("/{todo_id}", response_model=TodoResponse)
async def get_todo(
    todo_id: UUID,
    session: Session = Depends(get_session)
):
    """Get a specific todo by ID."""
    todo = session.get(Todo, todo_id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    # Convert to response model with tag names
    tag_names = [tag.name for tag in todo.tags]
    response = TodoResponse.from_orm(todo)
    response.tag_names = tag_names
    return response


@router.put("/{todo_id}", response_model=TodoResponse)
async def update_todo(
    todo_id: UUID,
    todo_update: TodoUpdate,
    session: Session = Depends(get_session)
):
    """
    Update a todo with new tags.
    If new tags are provided, they will be created if they don't exist.
    """
    updated_todo = update_todo_with_tags(session, todo_id, todo_update)
    if not updated_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    return updated_todo


@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_todo(
    todo_id: UUID,
    session: Session = Depends(get_session)
):
    """Delete a specific todo."""
    todo = session.get(Todo, todo_id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    
    session.delete(todo)
    session.commit()
    return


# Helper functions for tag management would be in crud/todo_crud.py
# Here's an example of how they might look:

def create_todo_with_tags(session: Session, todo_create: TodoCreate):
    """Create a todo and associate it with tags."""
    # Create the todo
    db_todo = Todo.model_validate(todo_create, exclude={'tag_names'})
    session.add(db_todo)
    session.flush()  # Get the ID for the new todo
    
    # Process tags
    if todo_create.tag_names:
        for tag_name in todo_create.tag_names:
            # Check if tag already exists
            existing_tag = session.exec(select(Tag).where(Tag.name == tag_name)).first()
            
            if not existing_tag:
                # Create new tag if it doesn't exist
                new_tag = Tag(name=tag_name)
                session.add(new_tag)
                session.flush()
                tag_to_add = new_tag
            else:
                tag_to_add = existing_tag
            
            # Create the association
            todo_tag_link = TodoTagLink(todo_id=db_todo.id, tag_id=tag_to_add.id)
            session.add(todo_tag_link)
    
    session.commit()
    session.refresh(db_todo)
    
    # Add tag names to the response
    db_todo.tag_names = todo_create.tag_names
    return db_todo


def update_todo_with_tags(session: Session, todo_id: UUID, todo_update: TodoUpdate):
    """Update a todo and its associated tags."""
    db_todo = session.get(Todo, todo_id)
    if not db_todo:
        return None
    
    # Update todo fields
    update_data = todo_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        if field != 'tag_names':  # Handle tags separately
            setattr(db_todo, field, value)
    
    # Handle tag updates if provided
    if todo_update.tag_names is not None:
        # Remove existing associations
        existing_links = session.exec(
            select(TodoTagLink).where(TodoTagLink.todo_id == todo_id)
        ).all()
        
        for link in existing_links:
            session.delete(link)
        
        # Create new associations
        for tag_name in todo_update.tag_names:
            # Check if tag already exists
            existing_tag = session.exec(select(Tag).where(Tag.name == tag_name)).first()
            
            if not existing_tag:
                # Create new tag if it doesn't exist
                new_tag = Tag(name=tag_name)
                session.add(new_tag)
                session.flush()
                tag_to_add = new_tag
            else:
                tag_to_add = existing_tag
            
            # Create the association
            todo_tag_link = TodoTagLink(todo_id=db_todo.id, tag_id=tag_to_add.id)
            session.add(todo_tag_link)
    
    session.commit()
    session.refresh(db_todo)
    
    # Add tag names to the response
    tag_names = [tag.name for tag in db_todo.tags]
    db_todo.tag_names = tag_names
    return db_todo