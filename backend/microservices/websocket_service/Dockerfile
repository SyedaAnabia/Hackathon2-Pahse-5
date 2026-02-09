FROM python:3.11-slim

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install -r requirements.txt

COPY backend/src/ ./src/
COPY backend/microservices/websocket_service/main.py ./

EXPOSE 8001

CMD ["python", "main.py"]