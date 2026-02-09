from datetime import datetime
from typing import Dict, Any
from .kafka_client import kafka_client

class EventPublisher:
    @staticmethod
    async def publish_task_created(task_id: str, user_id: str, title: str):
        """Publish event when a task is created"""
        event = {
            "event_type": "task_created",
            "task_id": task_id,
            "user_id": user_id,
            "title": title,
            "timestamp": datetime.utcnow().isoformat()
        }
        await kafka_client.send_message("task-events", event)

    @staticmethod
    async def publish_task_updated(task_id: str, user_id: str, changes: Dict[str, Any]):
        """Publish event when a task is updated"""
        event = {
            "event_type": "task_updated",
            "task_id": task_id,
            "user_id": user_id,
            "changes": changes,
            "timestamp": datetime.utcnow().isoformat()
        }
        await kafka_client.send_message("task-events", event)

    @staticmethod
    async def publish_task_completed(task_id: str, user_id: str):
        """Publish event when a task is completed"""
        event = {
            "event_type": "task_completed",
            "task_id": task_id,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        }
        await kafka_client.send_message("task-completed", event)

    @staticmethod
    async def publish_task_deleted(task_id: str, user_id: str):
        """Publish event when a task is deleted"""
        event = {
            "event_type": "task_deleted",
            "task_id": task_id,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        }
        await kafka_client.send_message("task-events", event)

    @staticmethod
    async def publish_reminder_needed(task_id: str, user_id: str, due_date: datetime, title: str):
        """Publish event when a reminder is needed"""
        event = {
            "event_type": "reminder_needed",
            "task_id": task_id,
            "user_id": user_id,
            "due_date": due_date.isoformat(),
            "title": title,
            "timestamp": datetime.utcnow().isoformat()
        }
        await kafka_client.send_message("reminders", event)

    @staticmethod
    async def publish_recurring_task_generated(original_task_id: str, new_task_id: str):
        """Publish event when a recurring task is generated"""
        event = {
            "event_type": "recurring_task_generated",
            "original_task_id": original_task_id,
            "new_task_id": new_task_id,
            "timestamp": datetime.utcnow().isoformat()
        }
        await kafka_client.send_message("recurring-tasks", event)

    @staticmethod
    async def publish_audit_log(event_type: str, user_id: str, resource_type: str, resource_id: str, details: Dict[str, Any]):
        """Publish audit log event"""
        event = {
            "event_type": event_type,
            "user_id": user_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "details": details,
            "timestamp": datetime.utcnow().isoformat()
        }
        await kafka_client.send_message("audit-log", event)