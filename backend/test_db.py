from src.config.database import engine
from src.models.database import Base

Base.metadata.create_all(bind=engine)
print("Database created successfully!")