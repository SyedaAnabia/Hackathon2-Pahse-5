import asyncio
import json
import os
from aiokafka import AIOKafkaConsumer
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
from typing import Dict, Any
import time


class NotificationService:
    def __init__(self):
        self.kafka_bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
        self.smtp_host = os.getenv("SMTP_HOST", "localhost")
        self.smtp_port = int(os.getenv("SMTP_PORT", 587))
        self.smtp_user = os.getenv("SMTP_USER", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")

    async def send_email(self, to_email: str, subject: str, body: str):
        """Send an email notification"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.smtp_user
            msg['To'] = to_email
            msg['Subject'] = subject

            msg.attach(MIMEText(body, 'html'))

            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            text = msg.as_string()
            server.sendmail(self.smtp_user, to_email, text)
            server.quit()
            print(f"Email sent to {to_email}")
        except Exception as e:
            print(f"Error sending email: {str(e)}")

    async def process_notification_message(self, message: Dict[str, Any]):
        """Process a notification message from Kafka"""
        notification_type = message.get("type")
        recipient = message.get("recipient")
        subject = message.get("subject")
        body = message.get("body", "")

        if notification_type == "email":
            await self.send_email(recipient, subject, body)
        elif notification_type == "sms":
            # In a real implementation, this would send an SMS
            print(f"SMS to {recipient}: {body}")
        elif notification_type == "push":
            # In a real implementation, this would send a push notification
            print(f"Push notification to {recipient}: {body}")

    async def start_consumer(self):
        """Start consuming messages from Kafka"""
        # Retry logic for connecting to Kafka
        max_retries = 30
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                consumer = AIOKafkaConsumer(
                    'notifications',
                    bootstrap_servers=self.kafka_bootstrap_servers,
                    value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                    group_id="notification-service-group"
                )

                await consumer.start()
                print("Notification Service started, listening for messages...")
                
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
                    print(f"Received notification message: {msg.value}")
                    await self.process_notification_message(msg.value)
                except Exception as e:
                    print(f"Error processing message: {str(e)}")
        finally:
            await consumer.stop()

    async def run(self):
        """Run the notification service"""
        await self.start_consumer()


if __name__ == "__main__":
    service = NotificationService()
    asyncio.run(service.run())