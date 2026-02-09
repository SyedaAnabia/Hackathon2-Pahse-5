import asyncio
import json
import logging
import os
from datetime import datetime
from aiokafka import AIOKafkaConsumer


# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Import the models from the backend
import sys
import os

# Get the current working directory
current_dir = os.path.dirname(os.path.abspath(__file__))
# Get the parent directory (root)
parent_dir = os.path.dirname(current_dir)
# Add the backend/src path to sys.path
backend_src_path = os.path.join(parent_dir, 'backend', 'src')
sys.path.insert(0, backend_src_path)


async def consume_reminder_events():
    """
    Consume reminder events from Kafka and simulate notifications
    """
    kafka_bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    consumer = AIOKafkaConsumer(
        'reminder-events',
        bootstrap_servers=kafka_bootstrap_servers,
        value_deserializer=lambda x: json.loads(x.decode('utf-8')),
        group_id="notification-service-group"
    )

    await consumer.start()
    logger.info("Started consuming reminder events")

    try:
        async for msg in consumer:
            try:
                event_data = msg.value
                event_type = event_data.get("event_type")
                
                # Process reminder events
                if event_type == "reminder_created":
                    task_id = event_data.get("task_id")
                    user_id = event_data.get("user_id")
                    reminder_time_str = event_data.get("reminder_time")
                    notification_method = event_data.get("notification_method", "email")
                    
                    # Parse the reminder time
                    reminder_time = datetime.fromisoformat(reminder_time_str.replace('Z', '+00:00'))
                    
                    # Check if it's time to send the reminder
                    if reminder_time <= datetime.now(reminder_time.tzinfo if reminder_time.tzinfo else datetime.now().astimezone().tzinfo):
                        # Simulate sending a notification
                        logger.info(f"Sending {notification_method} notification for task {task_id} to user {user_id}")
                        print(f"NOTIFICATION: Task '{task_id}' reminder triggered for user '{user_id}' via {notification_method}")
                        
                        # In a real implementation, you would send an actual notification here
                        # For example, sending an email, push notification, etc.
                    else:
                        logger.debug(f"Reminder for task {task_id} is in the future, skipping")
                        
            except Exception as e:
                logger.error(f"Error processing reminder message: {e}")
                
    finally:
        await consumer.stop()


if __name__ == "__main__":
    logger.info("Starting Notification Service")
    try:
        asyncio.run(consume_reminder_events())
    except KeyboardInterrupt:
        logger.info("Notification Service shutting down")