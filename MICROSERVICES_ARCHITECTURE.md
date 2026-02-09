# Event-Driven Todo Application with Microservices

This project implements a todo application with an event-driven architecture using microservices and Apache Kafka.

## Architecture Overview

The application consists of the following services:

### 1. Backend Service
- Main FastAPI application
- Handles REST API requests
- Publishes events to Kafka topics
- Connects to the shared database

### 2. Recurring Task Service
- Consumes `task-events` topic
- Listens for `COMPLETED` events
- If a completed task is recurring, creates the next occurrence
- Connects to the shared database

### 3. Notification Service
- Consumes `reminder-events` topic
- Checks if reminder time has arrived
- Simulates sending notifications (email, push, etc.)

### 4. Audit Service
- Consumes `task-events` topic
- Stores all events in an audit log table
- Maintains a complete history of task operations

### 5. WebSocket Service
- Consumes `task-updates` topic
- Maintains WebSocket connections with clients
- Broadcasts real-time updates to all connected clients
- Enables real-time UI updates

## Technologies Used

- Python 3.11
- FastAPI
- SQLAlchemy
- Apache Kafka (with Zookeeper)
- SQLite database
- Docker & Docker Compose

## Folder Structure

```
├── backend/                  # Main FastAPI application
│   ├── src/
│   │   ├── models/          # Database models and schemas
│   │   ├── api/             # API routes
│   │   ├── services/        # Business logic
│   │   ├── crud/            # Database operations
│   │   └── kafka/           # Kafka producer
│   └── requirements.txt
├── recurring-task-service/   # Recurring task microservice
│   ├── main.py              # Kafka consumer for recurring tasks
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env
├── notification-service/     # Notification microservice
│   ├── main.py              # Kafka consumer for reminders
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env
├── audit-service/           # Audit microservice
│   ├── main.py              # Kafka consumer for audit trail
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env
├── websocket-service/       # WebSocket microservice
│   ├── main.py              # WebSocket server with Kafka consumer
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env
├── docker-compose.yml       # Docker orchestration
└── todo_app.db              # Shared SQLite database
```

## Running the Application

### Prerequisites
- Docker
- Docker Compose

### Starting the Services

```bash
docker-compose up --build
```

This will start all services:
- Zookeeper (Kafka dependency)
- Kafka broker
- Backend service (on port 8000)
- Frontend (on port 3001)
- Recurring task service
- Notification service
- Audit service

### Accessing the Application

- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Frontend: http://localhost:3001

## Event Flow

1. User interacts with the backend API
2. Backend publishes events to Kafka:
   - `task-events` topic for task operations (created, updated, completed, deleted)
   - `task-updates` topic for real-time UI updates
   - `reminder-events` topic for reminder notifications
3. Services consume relevant events:
   - Recurring task service: processes completed tasks to create recurring ones
   - Notification service: sends reminders when due
   - Audit service: logs all task events for historical tracking
   - WebSocket service: broadcasts updates to connected clients in real-time

## Configuration

Each service can be configured using environment variables defined in the `.env` files or in the `docker-compose.yml` file:

- `KAFKA_BOOTSTRAP_SERVERS`: Kafka broker address
- `DATABASE_URL`: Database connection string
- `LOG_LEVEL`: Logging level (INFO, DEBUG, ERROR)
- `PORT`: Service port (for WebSocket service)

## Scaling

Each microservice can be scaled independently based on demand. Multiple instances of a service can consume from the same Kafka topic using consumer groups.