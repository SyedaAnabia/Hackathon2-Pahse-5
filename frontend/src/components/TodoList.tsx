'use client';

import React, { useState } from 'react';
import { Todo } from '@/types';

interface TodoListProps {
  todos: Todo[];
  onUpdateTodo?: (id: string, updates: Partial<Todo>) => void;
  onDeleteTodo?: (id: string) => void;
  onToggleComplete?: (id: string) => void;
  onReorder?: (reorderedTodos: Todo[]) => void;
}

const TodoList: React.FC<TodoListProps> = ({
  todos,
  onUpdateTodo,
  onDeleteTodo,
  onToggleComplete,
  onReorder
}) => {
  const [draggedTodo, setDraggedTodo] = useState<Todo | null>(null);

  const handleDragStart = (e: React.DragEvent<HTMLDivElement>, todo: Todo) => {
    setDraggedTodo(todo);
    e.dataTransfer.setData('text/plain', todo.id);
  };

  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault(); // Necessary to allow dropping
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>, targetTodo: Todo) => {
    e.preventDefault();
    if (!draggedTodo || !onReorder) return;

    const draggedIndex = todos.findIndex(t => t.id === draggedTodo.id);
    const targetIndex = todos.findIndex(t => t.id === targetTodo.id);

    if (draggedIndex === -1 || targetIndex === -1) return;

    const newTodos = [...todos];
    const [removed] = newTodos.splice(draggedIndex, 1);
    newTodos.splice(targetIndex, 0, removed);

    onReorder(newTodos);
    setDraggedTodo(null);
  };

  const handleDelete = (id: string) => {
    if (onDeleteTodo) {
      onDeleteTodo(id);
    }
  };

  const handleToggleComplete = (id: string) => {
    if (onToggleComplete) {
      onToggleComplete(id);
    }
  };

  return (
    <div className="todo-list bg-gray-800 rounded-xl p-4 border border-[#3c3c3c]">
      <div className="space-y-3">
        {todos.length === 0 ? (
          <p className="text-center text-gray-400 py-4">No tasks yet. Add one!</p>
        ) : (
          todos.map(todo => (
            <div 
              key={todo.id}
              draggable
              onDragStart={(e) => handleDragStart(e, todo)}
              onDragOver={handleDragOver}
              onDrop={(e) => handleDrop(e, todo)}
              className={`todo-item p-4 rounded-lg border border-[#3c3c3c] bg-black flex justify-between items-center ${
                todo.is_completed ? 'opacity-70' : ''
              }`}
            >
              <div className="flex items-center">
                <input
                  type="checkbox"
                  checked={todo.is_completed}
                  onChange={() => handleToggleComplete(todo.id)}
                  className="h-5 w-5 text-[#BB86FC] rounded focus:ring-[#BB86FC]/50"
                />
                <span className={`ml-3 ${todo.is_completed ? 'line-through text-gray-500' : 'text-white'}`}>
                  {todo.title}
                </span>
              </div>
              <div className="flex space-x-2">
                <button
                  onClick={() => handleDelete(todo.id)}
                  className="px-3 py-1 text-sm bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
                >
                  Delete
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default TodoList;