import asyncio
import json
import os
from datetime import datetime, timedelta
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from sqlmodel import create_engine, Session, select
from uuid import UUID
import sys
import importlib.util

# Add the src directory to the path to import backend modules
sys.path.insert(0, '/app/backend/src')

# Import backend models and database modules
spec = importlib.util.spec_from_file_location("todo", "/app/backend/src/models/todo.py")
todo_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(todo_module)
Todo = todo_module.Todo

spec = importlib.util.spec_from_file_location("database", "/app/backend/src/database/session.py")
database_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(database_module)
get_session = database_module.get_session


class RecurringTaskService:
    def __init__(self):
        self.kafka_bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./todo_app.db")
        self.engine = create_engine(self.database_url)
        
    async def create_recurring_task_instance(self, original_task_id: str):
        """Create a new instance of a recurring task"""
        with Session(self.engine) as session:
            # Get the original task
            original_task = session.get(Todo, UUID(original_task_id))
            
            if not original_task:
                print(f"Original task {original_task_id} not found")
                return
                
            # Create a new task instance based on the original
            new_task_data = {
                "title": original_task.title,
                "description": original_task.description,
                "is_completed": False,
                "priority": original_task.priority,
                "due_date": self.calculate_next_due_date(original_task),
                "recurrence_pattern": original_task.recurrence_pattern,
                "parent_task_id": original_task.id,
                "user_id": original_task.user_id
            }
            
            # Create new task instance
            new_task = Todo(**new_task_data)
            session.add(new_task)
            session.commit()
            session.refresh(new_task)
            
            print(f"Created new recurring task instance: {new_task.id}")
            
            # Publish event to Kafka
            producer = AIOKafkaProducer(
                bootstrap_servers=self.kafka_bootstrap_servers
            )
            await producer.start()
            
            event_data = {
                "event_type": "recurring_task_created",
                "task_id": str(new_task.id),
                "original_task_id": original_task_id,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            await producer.send_and_wait("task_events", json.dumps(event_data).encode('utf-8'))
            await producer.stop()
    
    def calculate_next_due_date(self, task):
        """Calculate the next due date based on recurrence pattern"""
        if not task.due_date:
            return None
            
        due_date = task.due_date
        if task.recurrence_pattern == "DAILY":
            return due_date + timedelta(days=1)
        elif task.recurrence_pattern == "WEEKLY":
            return due_date + timedelta(weeks=1)
        elif task.recurrence_pattern == "MONTHLY":
            # Simple monthly calculation (adding ~30 days)
            return due_date + timedelta(days=30)
        else:
            return due_date  # No change for unknown patterns
    
    async def process_recurring_task_message(self, message: dict):
        """Process a recurring task message from Kafka"""
        task_id = message.get("task_id")
        action = message.get("action")
        
        if action == "generate_next_instance":
            await self.create_recurring_task_instance(task_id)
        else:
            print(f"Unknown action: {action}")
    
    async def start_consumer(self):
        """Start consuming messages from Kafka"""
        consumer = AIOKafkaConsumer(
            'recurring-tasks',
            bootstrap_servers=self.kafka_bootstrap_servers,
            value_deserializer=lambda x: json.loads(x.decode('utf-8')),
            group_id="recurring-task-service-group"
        )

        await consumer.start()
        print("Recurring Task Service started, listening for messages...")

        try:
            async for msg in consumer:
                try:
                    print(f"Received recurring task message: {msg.value}")
                    await self.process_recurring_task_message(msg.value)
                except Exception as e:
                    print(f"Error processing message: {str(e)}")
        finally:
            await consumer.stop()

    async def run(self):
        """Run the recurring task service"""
        await self.start_consumer()


if __name__ == "__main__":
    service = RecurringTaskService()
    asyncio.run(service.run())