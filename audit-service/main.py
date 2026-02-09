import asyncio
import json
import logging
import os
import uuid
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from aiokafka import AIOKafkaConsumer


# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./todo_app.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# AuditLog model
class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(String(32), primary_key=True)
    event_type = Column(String, nullable=False)
    task_id = Column(String(32), nullable=True)
    user_id = Column(String(32), nullable=True)
    task_data = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)


# Create the table if it doesn't exist
Base.metadata.create_all(bind=engine)


async def consume_task_events():
    """
    Consume task events from Kafka and store them in the audit log
    """
    kafka_bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    consumer = AIOKafkaConsumer(
        'task-events',
        bootstrap_servers=kafka_bootstrap_servers,
        value_deserializer=lambda x: json.loads(x.decode('utf-8')),
        group_id="audit-service-group"
    )

    await consumer.start()
    logger.info("Started consuming task events for audit")

    try:
        async for msg in consumer:
            try:
                event_data = msg.value
                event_type = event_data.get("event_type")
                task_id = event_data.get("task_id")
                user_id = event_data.get("user_id")
                task_data = event_data.get("task_data")
                timestamp = event_data.get("timestamp", datetime.utcnow().isoformat())

                # Create a new audit log entry
                db = SessionLocal()
                try:
                    audit_entry = AuditLog(
                        id=str(uuid.uuid4().hex),  # Generate a new ID
                        event_type=event_type,
                        task_id=task_id,
                        user_id=user_id,
                        task_data=json.dumps(task_data) if task_data else None,
                        timestamp=datetime.fromisoformat(timestamp.replace('Z', '+00:00')) if isinstance(timestamp, str) else timestamp,
                        created_at=datetime.utcnow()
                    )
                    
                    db.add(audit_entry)
                    db.commit()
                    logger.info(f"Audit log created for event: {event_type} for task: {task_id}")
                    
                except Exception as e:
                    logger.error(f"Error saving audit log: {e}")
                    db.rollback()
                finally:
                    db.close()
                    
            except Exception as e:
                logger.error(f"Error processing task event message: {e}")
                
    finally:
        await consumer.stop()


if __name__ == "__main__":
    import uuid
    logger.info("Starting Audit Service")
    try:
        asyncio.run(consume_task_events())
    except KeyboardInterrupt:
        logger.info("Audit Service shutting down")