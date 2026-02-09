FROM python:3.11-slim

WORKDIR /app

# Copy requirements from the parent backend directory
COPY ../requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "main.py"]