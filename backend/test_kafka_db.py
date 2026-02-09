from src.config.database import engine
from src.models.database import Base
from src.kafka.kafka_producer import init_kafka_producer

# Initialize Kafka producer
init_kafka_producer()

# Create database tables
Base.metadata.create_all(bind=engine)
print("Database created successfully!")
print("Kafka producer initialized!")