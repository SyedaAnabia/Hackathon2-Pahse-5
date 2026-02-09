import asyncio
import json
import os
from aiokafka import AIOKafkaConsumer
from typing import Dict, Any, Set
import websockets
from websockets.exceptions import ConnectionClosed


class WebSocketService:
    def __init__(self):
        self.kafka_bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        self.port = int(os.getenv("PORT", 8001))
        self.connected_clients: Set[websockets.WebSocketServerProtocol] = set()

    async def register_client(self, websocket):
        """Register a new client connection"""
        self.connected_clients.add(websocket)
        print(f"Client connected. Total clients: {len(self.connected_clients)}")

    async def unregister_client(self, websocket):
        """Unregister a client connection"""
        self.connected_clients.remove(websocket)
        print(f"Client disconnected. Total clients: {len(self.connected_clients)}")

    async def broadcast_message(self, message: Dict[str, Any]):
        """Broadcast a message to all connected clients"""
        if self.connected_clients:
            message_json = json.dumps(message)
            await asyncio.gather(
                *[client.send(message_json) for client in self.connected_clients],
                return_exceptions=True
            )
            print(f"Broadcasted message to {len(self.connected_clients)} clients")

    async def handle_websocket(self, websocket, path):
        """Handle incoming WebSocket connections"""
        await self.register_client(websocket)
        try:
            # Keep the connection alive
            async for message in websocket:
                # Echo the message back to the sender (optional)
                await websocket.send(f"Echo: {message}")
        except ConnectionClosed:
            pass
        finally:
            await self.unregister_client(websocket)

    async def process_kafka_message(self, message: Dict[str, Any]):
        """Process a message received from Kafka and broadcast to WebSocket clients"""
        # Prepare the message to send to WebSocket clients
        ws_message = {
            "type": "kafka_event",
            "data": message,
            "timestamp": asyncio.get_event_loop().time()
        }
        
        await self.broadcast_message(ws_message)

    async def start_kafka_consumer(self):
        """Start consuming messages from Kafka"""
        # Retry logic for connecting to Kafka
        max_retries = 30
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                consumer = AIOKafkaConsumer(
                    'websocket-events',  # Topic to listen for events to send via WebSocket
                    bootstrap_servers=self.kafka_bootstrap_servers,
                    value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                    group_id=f"websocket-service-group-{id(self)}"
                )

                await consumer.start()
                print("WebSocket Service Kafka consumer started, listening for messages...")
                
                # If we reach this point, the connection was successful
                break
            except Exception as e:
                print(f"Failed to connect to Kafka (attempt {retry_count + 1}/{max_retries}): {str(e)}")
                retry_count += 1
                await asyncio.sleep(5)  # Wait 5 seconds before retrying
        
        if retry_count >= max_retries:
            print("Max retries reached. Exiting.")
            return

        try:
            async for msg in consumer:
                try:
                    print(f"Received Kafka message for WebSocket: {msg.value}")
                    await self.process_kafka_message(msg.value)
                except Exception as e:
                    print(f"Error processing Kafka message: {str(e)}")
        finally:
            await consumer.stop()

    async def start_websocket_server(self):
        """Start the WebSocket server"""
        server = await websockets.serve(
            self.handle_websocket,
            "0.0.0.0",  # Listen on all interfaces
            self.port
        )
        print(f"WebSocket server started on port {self.port}")
        await server.wait_closed()

    async def run(self):
        """Run both the Kafka consumer and WebSocket server concurrently"""
        await asyncio.gather(
            self.start_kafka_consumer(),
            self.start_websocket_server()
        )


if __name__ == "__main__":
    service = WebSocketService()
    asyncio.run(service.run())