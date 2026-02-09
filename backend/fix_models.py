# Read the file
with open('src/models/database.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix 1: Parent relationship
content = content.replace(
    'parent = relationship("Todo", back_populates="children", remote_side=[id])',
    'parent = relationship("Todo", back_populates="children", remote_side=[parent_task_id])'
)

# Fix 2: TaskEvent foreign key
content = content.replace(
    "task_id = Column(String(32), nullable=True)",
    "task_id = Column(String(32), ForeignKey('todo.id'), nullable=True)",
    1  # Only replace first occurrence (in TaskEvent)
)

# Write back
with open('src/models/database.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Fixed database.py!")