// frontend/types/todo.ts
export interface Todo {
  id: string;
  title: string;
  description?: string;
  is_completed: boolean;
  priority: 'low' | 'medium' | 'high';
  due_date?: string; // ISO string
  reminder_sent: boolean;
  recurrence_pattern?: 'daily' | 'weekly' | 'monthly' | 'yearly';
  recurrence_end_date?: string; // ISO string
  parent_task_id?: string;
  user_id: string;
  created_at: string;
  updated_at: string;
  tags: Tag[];
  child_tasks: Todo[];
}

export interface Tag {
  id: string;
  name: string;
  color: string;
}

export interface CreateTodoRequest {
  title: string;
  description?: string;
  priority?: 'low' | 'medium' | 'high';
  due_date?: string;
  recurrence_pattern?: 'daily' | 'weekly' | 'monthly' | 'yearly';
  recurrence_end_date?: string;
  tag_names?: string[];
}

export interface UpdateTodoRequest {
  title?: string;
  description?: string;
  is_completed?: boolean;
  priority?: 'low' | 'medium' | 'high';
  due_date?: string;
  reminder_sent?: boolean;
  recurrence_pattern?: 'daily' | 'weekly' | 'monthly' | 'yearly';
  recurrence_end_date?: string;
  tag_names?: string[];
}