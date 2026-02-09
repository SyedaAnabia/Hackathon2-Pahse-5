from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
import json
import asyncio
from typing import Dict, Any
import os

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")

class KafkaClient:
    def __init__(self):
        self.producer = None
        self.consumer = None

    async def get_producer(self):
        if self.producer is None:
            self.producer = AIOKafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )
            await self.producer.start()
        return self.producer

    async def send_message(self, topic: str, message: Dict[Any, Any]):
        producer = await self.get_producer()
        await producer.send_and_wait(topic, message)

    async def close_producer(self):
        if self.producer:
            await self.producer.stop()

    async def consume_messages(self, topic: str, callback):
        consumer = AIOKafkaConsumer(
            topic,
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
            value_deserializer=lambda x: json.loads(x.decode('utf-8')),
            group_id="todo_group"
        )
        await consumer.start()
        
        try:
            async for msg in consumer:
                await callback(msg.value)
        finally:
            await consumer.stop()

# Initialize global Kafka client
kafka_client = KafkaClient()