FROM python:3.11-slim

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install -r requirements.txt

COPY backend/src/ ./src/
COPY backend/microservices/notification_service/main.py ./

CMD ["python", "main.py"]