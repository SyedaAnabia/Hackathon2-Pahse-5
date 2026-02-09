import asyncio
import json
import logging
import os
import uuid
from typing import Dict, Set
from contextlib import asynccontextmanager

import jwt
from aiokafka import AIOKafkaConsumer
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import HTMLResponse
from pydantic import BaseModel


# Set up logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Security
security = HTTPBearer()


class ConnectionManager:
    def __init__(self):
        # Dictionary mapping user_id to a set of WebSocket connections
        self.connections: Dict[str, Set[WebSocket]] = {}
        # Lock to protect access to the connections dictionary
        self.lock = asyncio.Lock()
        # Queue for backpressure handling
        self.message_queue = asyncio.Queue(maxsize=1000)

    async def connect(self, websocket: WebSocket, user_id: str):
        """Add a WebSocket connection for a user"""
        await websocket.accept()
        async with self.lock:
            if user_id not in self.connections:
                self.connections[user_id] = set()
            self.connections[user_id].add(websocket)
        logger.info(f"User {user_id} connected. Total connections: {sum(len(conns) for conns in self.connections.values())}")

    async def disconnect(self, websocket: WebSocket, user_id: str):
        """Remove a WebSocket connection for a user"""
        async with self.lock:
            if user_id in self.connections:
                self.connections[user_id].discard(websocket)
                # Clean up empty user sets
                if not self.connections[user_id]:
                    del self.connections[user_id]
        logger.info(f"User {user_id} disconnected. Total connections: {sum(len(conns) for conns in self.connections.values())}")

    async def broadcast_to_user(self, user_id: str, message: dict):
        """Broadcast a message to all connections of a specific user"""
        async with self.lock:
            if user_id not in self.connections:
                return

            # Create a copy of the connections to avoid modification during iteration
            connections_copy = self.connections[user_id].copy()

        disconnected_clients = set()
        for connection in connections_copy:
            try:
                await connection.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error broadcasting to user {user_id} connection: {e}")
                disconnected_clients.add((connection, user_id))

        # Remove disconnected clients
        if disconnected_clients:
            async with self.lock:
                for conn, uid in disconnected_clients:
                    if uid in self.connections and conn in self.connections[uid]:
                        self.connections[uid].discard(conn)
                        if not self.connections[uid]:
                            del self.connections[uid]
                        logger.info(f"Removed disconnected connection for user {uid}")

    async def broadcast_to_all(self, message: dict):
        """Broadcast a message to all connected clients"""
        async with self.lock:
            # Create a copy of the connections to avoid modification during iteration
            all_connections = {}
            for user_id, connections in self.connections.items():
                all_connections[user_id] = connections.copy()

        disconnected_clients = set()
        for user_id, connections in all_connections.items():
            for connection in connections:
                try:
                    await connection.send_text(json.dumps(message))
                except Exception as e:
                    logger.error(f"Error broadcasting to user {user_id} connection: {e}")
                    disconnected_clients.add((connection, user_id))

        # Remove disconnected clients
        if disconnected_clients:
            async with self.lock:
                for conn, uid in disconnected_clients:
                    if uid in self.connections and conn in self.connections[uid]:
                        self.connections[uid].discard(conn)
                        if not self.connections[uid]:
                            del self.connections[uid]
                        logger.info(f"Removed disconnected connection for user {uid}")


# Initialize the connection manager
manager = ConnectionManager()


def decode_jwt_token(token: str) -> dict:
    """Decode and validate JWT token, returning user info"""
    try:
        # In a real application, you would use the actual secret and algorithm
        # For this demo, we'll simulate decoding
        payload = jwt.decode(token, os.getenv("JWT_SECRET", "secret"), algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Dependency to get current user from JWT token"""
    token = credentials.credentials
    user_data = decode_jwt_token(token)
    return user_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown"""
    # Startup
    logger.info("Starting WebSocket service and Kafka consumer")
    # Generate a unique consumer group ID for horizontal scaling
    consumer_group_id = f"websocket-service-group-{uuid.uuid4()}"
    asyncio.create_task(start_kafka_consumer(consumer_group_id))
    asyncio.create_task(broadcaster_task())
    yield
    # Shutdown
    logger.info("Shutting down WebSocket service")


app = FastAPI(lifespan=lifespan)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint with JWT authentication"""
    try:
        # Extract the token from query parameters or headers
        token = websocket.query_params.get("token")
        if not token:
            await websocket.close(code=1008, reason="Authentication token required")
            return

        # Decode and validate the token
        try:
            user_data = decode_jwt_token(token)
            user_id = user_data.get("user_id") or user_data.get("sub")
            if not user_id:
                await websocket.close(code=1008, reason="Invalid user ID in token")
                return
        except HTTPException:
            await websocket.close(code=1008, reason="Invalid authentication token")
            return

        # Add the connection
        await manager.connect(websocket, user_id)

        try:
            # Keep the connection alive
            while True:
                try:
                    # Receive any messages from the client (optional)
                    data = await websocket.receive_text()
                    # Process client messages if needed
                    logger.debug(f"Received message from user {user_id}: {data}")
                except WebSocketDisconnect:
                    break
                except Exception as e:
                    logger.error(f"Error receiving message from user {user_id}: {e}")
                    break
        except Exception as e:
            logger.error(f"Error in WebSocket connection for user {user_id}: {e}")
        finally:
            # Ensure cleanup happens
            await manager.disconnect(websocket, user_id)

    except Exception as e:
        logger.error(f"Error establishing WebSocket connection: {e}")
        try:
            await websocket.close(code=1011, reason="Internal server error")
        except:
            pass  # Connection might already be closed


async def start_kafka_consumer(consumer_group_id: str):
    """Start the Kafka consumer to listen for task updates"""
    kafka_bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    
    consumer = AIOKafkaConsumer(
        'task-updates',  # Topic to consume from
        bootstrap_servers=kafka_bootstrap_servers,
        value_deserializer=lambda x: json.loads(x.decode('utf-8')),
        group_id=consumer_group_id  # Unique group ID for horizontal scaling
    )
    
    await consumer.start()
    logger.info(f"Started Kafka consumer, listening to topic 'task-updates' on {kafka_bootstrap_servers}")

    try:
        async for msg in consumer:
            try:
                # Get the message value
                message_data = msg.value
                logger.debug(f"Received message from Kafka: {message_data}")
                
                # Push message to the queue for backpressure handling
                try:
                    manager.message_queue.put_nowait(message_data)
                except asyncio.QueueFull:
                    logger.warning("Message queue is full, dropping oldest message")
                    try:
                        # Remove the oldest message to make space
                        manager.message_queue.get_nowait()
                        manager.message_queue.put_nowait(message_data)
                    except asyncio.QueueEmpty:
                        # Queue became empty between checks, put the message anyway
                        manager.message_queue.put_nowait(message_data)
                
            except Exception as e:
                logger.error(f"Error processing Kafka message: {e}")
                
    except Exception as e:
        logger.error(f"Error in Kafka consumer: {e}")
    finally:
        await consumer.stop()


async def broadcaster_task():
    """Background task that reads from the message queue and broadcasts to clients"""
    logger.info("Starting broadcaster task")
    while True:
        try:
            # Get a message from the queue (blocks until available)
            message = await manager.message_queue.get()
            
            # Extract user_id from the message if available
            user_id = message.get("user_id")
            if user_id:
                # Broadcast to specific user
                await manager.broadcast_to_user(user_id, message)
            else:
                # Broadcast to all users
                await manager.broadcast_to_all(message)
                
            # Mark the task as done
            manager.message_queue.task_done()
        except Exception as e:
            logger.error(f"Error in broadcaster task: {e}")


@app.get("/")
async def get():
    """Simple HTML page to test WebSocket connection"""
    html = """
    <!DOCTYPE html>
    <html>
        <head>
            <title>WebSocket Test</title>
        </head>
        <body>
            <h1>WebSocket Test Page</h1>
            <p>Connect with a valid JWT token as a query parameter: ?token=your_token</p>
            <form action="" onsubmit="sendMessage(event)">
                <input type="text" id="messageText" autocomplete="off"/>
                <button>Send</button>
            </form>
            <ul id='messages'>
            </ul>
            <script>
                // In a real app, you would obtain a valid JWT token
                var token = "fake-token"; // This is just for testing
                var ws = new WebSocket(`ws://localhost:8001/ws?token=${token}`);
                
                ws.onmessage = function(event) {
                    var messages = document.getElementById('messages');
                    var message = document.createElement('li');
                    var content = document.createTextNode(event.data);
                    message.appendChild(content);
                    messages.appendChild(message);
                };
                
                function sendMessage(event) {
                    var input = document.getElementById('messageText');
                    ws.send(input.value);
                    input.value = '';
                    event.preventDefault();
                }
            </script>
        </body>
    </html>
    """
    return HTMLResponse(html)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8001)))