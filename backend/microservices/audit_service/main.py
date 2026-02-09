import asyncio
import json
import os
from datetime import datetime
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from sqlmodel import create_engine, Session, select
from uuid import UUID
import sys
import importlib.util

# Add the src directory to the path to import backend modules
sys.path.insert(0, '/app/backend/src')

# Import backend models and database modules
spec = importlib.util.spec_from_file_location("event", "/app/backend/src/models/event.py")
event_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(event_module)
TaskEvent = event_module.TaskEvent

spec = importlib.util.spec_from_file_location("database", "/app/backend/src/database/session.py")
database_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(database_module)
get_session = database_module.get_session


class AuditService:
    def __init__(self):
        self.kafka_bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./todo_app.db")
        self.engine = create_engine(self.database_url)

    async def store_audit_event(self, event_data: dict):
        """Store an audit event in the database"""
        with Session(self.engine) as session:
            # Create a new audit event record
            audit_event = TaskEvent(
                event_type=event_data.get("event_type"),
                task_id=event_data.get("task_id"),
                user_id=event_data.get("user_id"),
                task_data=json.dumps(event_data.get("changes", {})),
                timestamp=datetime.utcnow()
            )
            
            session.add(audit_event)
            session.commit()
            print(f"Audit event stored: {audit_event.id} - {event_data.get('event_type')}")

    async def process_audit_message(self, message: dict):
        """Process an audit message from Kafka"""
        event_type = message.get("event_type")
        print(f"Processing audit event: {event_type}")
        
        # Store the event in the audit log
        await self.store_audit_event(message)
        
        # In a real implementation, you might also:
        # - Send alerts for critical events
        # - Trigger compliance workflows
        # - Aggregate statistics
        
    async def start_consumer(self):
        """Start consuming messages from Kafka"""
        consumer = AIOKafkaConsumer(
            'audit-log',
            bootstrap_servers=self.kafka_bootstrap_servers,
            value_deserializer=lambda x: json.loads(x.decode('utf-8')),
            group_id="audit-service-group"
        )

        await consumer.start()
        print("Audit Service started, listening for messages...")

        try:
            async for msg in consumer:
                try:
                    print(f"Received audit message: {msg.value}")
                    await self.process_audit_message(msg.value)
                except Exception as e:
                    print(f"Error processing audit message: {str(e)}")
        finally:
            await consumer.stop()

    async def run(self):
        """Run the audit service"""
        await self.start_consumer()


if __name__ == "__main__":
    service = AuditService()
    asyncio.run(service.run())