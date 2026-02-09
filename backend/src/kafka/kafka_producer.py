import asyncio
import json
import logging
from typing import Dict, Any, Optional
from contextlib import asynccontextmanager
import os
from aiokafka import AIOKafkaProducer
import time

logger = logging.getLogger(__name__)

class KafkaProducerSingleton:
    _instance: Optional['KafkaProducerSingleton'] = None
    _producer: Optional[AIOKafkaProducer] = None
    _configured = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def configure(self, bootstrap_servers: str = "localhost:9092", **kwargs):
        """Configure the Kafka producer with provided settings"""
        if self._configured:
            logger.warning("KafkaProducer already configured, skipping...")
            return

        self.bootstrap_servers = bootstrap_servers
        self.producer_config = {
            'bootstrap_servers': self.bootstrap_servers,
            'value_serializer': lambda v: json.dumps(v).encode('utf-8'),
            'acks': 'all',  # Wait for all replicas to acknowledge
            'retries': 3,
            'retry_backoff_ms': 100,
            'request_timeout_ms': 30000,
            'max_block_ms': 5000,
            **kwargs
        }
        self._configured = True

    async def get_producer(self) -> AIOKafkaProducer:
        """Get or create the Kafka producer instance"""
        if self._producer is None:
            if not self._configured:
                # Configure with defaults if not configured yet
                self.configure()
            
            self._producer = AIOKafkaProducer(**self.producer_config)
            await self._producer.start()
            logger.info(f"KafkaProducer started with bootstrap servers: {self.bootstrap_servers}")
        
        return self._producer

    async def publish_event(self, topic: str, key: str, value: Dict[str, Any], 
                           headers: Optional[Dict[str, bytes]] = None, 
                           retry_count: int = 3) -> bool:
        """Publish an event to Kafka with retry mechanism"""
        if headers is None:
            headers = {}
        
        # Add timestamp header
        headers['timestamp'] = str(int(time.time() * 1000)).encode('utf-8')
        
        attempt = 0
        while attempt <= retry_count:
            try:
                producer = await self.get_producer()
                
                # Publish message asynchronously
                future = await producer.send_and_wait(
                    topic=topic,
                    key=key.encode('utf-8') if isinstance(key, str) else key,
                    value=value,
                    headers=headers
                )
                
                logger.info(f"Message published to topic {topic} partition [{future.partition}] offset [{future.offset}]")
                return True
                
            except Exception as e:
                attempt += 1
                logger.error(f"Failed to publish message to {topic} (attempt {attempt}/{retry_count + 1}): {str(e)}")
                
                if attempt <= retry_count:
                    # Exponential backoff
                    await asyncio.sleep(min(0.1 * (2 ** attempt), 1.0))  # Max 1 second backoff
                else:
                    logger.error(f"All {retry_count + 1} attempts failed to publish message to {topic}")
                    return False

        return False

    async def close(self):
        """Close the Kafka producer gracefully"""
        if self._producer:
            await self._producer.stop()
            logger.info("KafkaProducer stopped")


# Global instance
kafka_producer_singleton = KafkaProducerSingleton()


async def get_kafka_producer() -> KafkaProducerSingleton:
    """Dependency to get the Kafka producer instance"""
    return kafka_producer_singleton


# Initialize producer with environment variables
def init_kafka_producer():
    """Initialize the Kafka producer with environment variables"""
    bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    security_protocol = os.getenv("KAFKA_SECURITY_PROTOCOL", "PLAINTEXT")
    
    config = {
        'security_protocol': security_protocol
    }
    
    # Add SSL configuration if needed
    if security_protocol.upper() in ['SSL', 'SASL_SSL']:
        ssl_cafile = os.getenv("KAFKA_SSL_CAFILE")
        ssl_certfile = os.getenv("KAFKA_SSL_CERTFILE")
        ssl_keyfile = os.getenv("KAFKA_SSL_KEYFILE")
        
        if ssl_cafile:
            config['ssl_cafile'] = ssl_cafile
        if ssl_certfile:
            config['ssl_certfile'] = ssl_certfile
        if ssl_keyfile:
            config['ssl_keyfile'] = ssl_keyfile
    
    kafka_producer_singleton.configure(bootstrap_servers=bootstrap_servers, **config)


# Function to publish task events
async def publish_task_event(
    event_type: str,
    task_id: str,
    task_data: Dict[str, Any],
    user_id: str,
    topic: str = "task-events"
):
    """
    Publish a task event to Kafka
    """
    event_payload = {
        "event_type": event_type,
        "task_id": task_id,
        "task_data": task_data,
        "user_id": user_id,
        "timestamp": time.time()
    }
    
    success = await kafka_producer_singleton.publish_event(
        topic=topic,
        key=f"{event_type}-{task_id}",
        value=event_payload
    )
    
    if success:
        logger.info(f"Published {event_type} event for task {task_id}")
    else:
        logger.error(f"Failed to publish {event_type} event for task {id}")
    
    return success


# Function to publish task updates to WebSocket consumers
async def publish_task_update(
    event_type: str,
    task_id: str,
    task_data: Dict[str, Any],
    user_id: str,
    topic: str = "task-updates"
):
    """
    Publish a task update to Kafka for WebSocket consumers
    """
    event_payload = {
        "event_type": event_type,
        "task_id": task_id,
        "task_data": task_data,
        "user_id": user_id,
        "timestamp": time.time()
    }
    
    success = await kafka_producer_singleton.publish_event(
        topic=topic,
        key=f"{event_type}-{task_id}",
        value=event_payload
    )
    
    if success:
        logger.info(f"Published {event_type} update for task {task_id} to WebSocket consumers")
    else:
        logger.error(f"Failed to publish {event_type} update for task {id} to WebSocket consumers")
    
    return success


# Function to publish reminder events
async def publish_reminder_event(
    task_id: str,
    user_id: str,
    reminder_time: str,
    notification_method: str,
    topic: str = "reminder-events"
):
    """
    Publish a reminder event to Kafka
    """
    event_payload = {
        "event_type": "reminder_created",
        "task_id": task_id,
        "user_id": user_id,
        "reminder_time": reminder_time,
        "notification_method": notification_method,
        "timestamp": time.time()
    }
    
    success = await kafka_producer_singleton.publish_event(
        topic=topic,
        key=f"reminder-{task_id}",
        value=event_payload
    )
    
    if success:
        logger.info(f"Published reminder event for task {task_id}")
    else:
        logger.error(f"Failed to publish reminder event for task {id}")
    
    return success