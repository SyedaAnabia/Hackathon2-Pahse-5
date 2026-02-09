import sqlite3

# Connect to database
conn = sqlite3.connect('todo_app.db')
cursor = conn.cursor()

# Drop temporary table
cursor.execute("DROP TABLE IF EXISTS _alembic_tmp_todo")
conn.commit()
conn.close()

print("✅ Cleaned up temporary table!")
