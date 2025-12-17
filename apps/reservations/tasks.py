"""
Celery tasks for reservation management.
"""
from celery import shared_task
from .services import ReservationService


@shared_task
def cleanup_expired_reservations():
    """
    Celery task to cleanup expired reservations.
    
    This task is scheduled to run every 60 seconds by Celery Beat.
    It finds all active reservations that have passed their expiry time
    and releases their reserved stock back to available stock.
    """
    count = ReservationService.cleanup_expired_reservations()
    return f"Cleaned up {count} expired reservations"
