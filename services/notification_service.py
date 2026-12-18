"""
Background notification service using FastAPI BackgroundTasks.
Keeps notification logic simple and beginner-friendly without external brokers.
"""

import logging

logger = logging.getLogger("bloghub.notifications")

# Simple in-memory log of recent notifications (useful for learning & Pytest checks)
recent_notifications: list[str] = []


def _record_notification(message: str) -> None:
    """Log notification and keep only the latest 100 messages in memory."""
    logger.info("[BackgroundTask] %s", message)
    recent_notifications.append(message)
    if len(recent_notifications) > 100:
        recent_notifications.pop(0)


def send_welcome_notification(username: str, email: str) -> None:
    """Background task triggered after a new user registers."""
    _record_notification(f"Welcome notification sent to {username} ({email})")


def send_post_created_notification(post_title: str, author_username: str) -> None:
    """Background task triggered after a user publishes a new blog post."""
    _record_notification(
        f"New post notification: '{post_title}' created by {author_username}"
    )
