from contextlib import asynccontextmanager
from fastapi import FastAPI
from src.api.routes import todos, tags, events
from src.kafka.kafka_producer import init_kafka_producer, kafka_producer_singleton

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_kafka_producer()  # Initialize Kafka producer with environment variables
    yield
    # Shutdown
    await kafka_producer_singleton.close()  # Close Kafka producer gracefully

app = FastAPI(
    title="Todo API with Phase V Features",
    lifespan=lifespan
)

# Include routers
app.include_router(todos.router, prefix="/todos", tags=["todos"])
app.include_router(tags.router, prefix="/tags", tags=["tags"])
app.include_router(events.router, prefix="/events", tags=["events"])

@app.get("/")
def read_root():
    return {"message": "Welcome to the Todo API with Phase V features!"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)