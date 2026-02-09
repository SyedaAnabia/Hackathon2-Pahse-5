'use client';

import { useState } from 'react';
import { TodoCreate } from '@/types';

interface TodoFormProps {
  onAddTodo: (todoData: TodoCreate) => void;
}

const TodoForm: React.FC<TodoFormProps> = ({ onAddTodo }) => {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!title.trim()) {
      setError('Title is required');
      return;
    }

    const newTodo: TodoCreate = {
      title: title.trim(),
      description: description.trim() || undefined,
      priority: 'medium',
      recurrence_pattern: undefined,
      recurrence_end_date: undefined,
      tag_names: [],
    };

    onAddTodo(newTodo);
    
    // Reset form
    setTitle('');
    setDescription('');
    setError(null);
  };

  return (
    <form onSubmit={handleSubmit} className="bg-black rounded-xl p-4 border border-[#3c3c3c]">
      <div className="mb-4">
        <label htmlFor="title" className="block text-sm font-medium text-gray-300 mb-2">
          Task Title *
        </label>
        <input
          type="text"
          id="title"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="w-full px-4 py-3 bg-gray-800 text-white border border-[#3c3c3c] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#BB86FC]/50"
          placeholder="What needs to be done?"
        />
      </div>

      <div className="mb-4">
        <label htmlFor="description" className="block text-sm font-medium text-gray-300 mb-2">
          Description
        </label>
        <textarea
          id="description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={3}
          className="w-full px-4 py-3 bg-gray-800 text-white border border-[#3c3c3c] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#BB86FC]/50"
          placeholder="Add details..."
        />
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-900/30 text-red-200 rounded-lg">
          {error}
        </div>
      )}

      <button
        type="submit"
        className="w-full px-4 py-3 bg-[#BB86FC] text-black font-medium rounded-lg hover:bg-[#BB86FC]/90 transition-colors focus:outline-none focus:ring-2 focus:ring-[#BB86FC]/50"
      >
        Add Task
      </button>
    </form>
  );
};

export default TodoForm;