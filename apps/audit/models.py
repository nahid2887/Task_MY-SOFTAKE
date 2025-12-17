"""
Audit log models.

Records all important actions in the system with:
- actor: who performed the action
- action: what was done
- object_type: type of object affected
- object_id: ID of the object
- old_value/new_value: JSON of changes
- timestamp: when it happened
"""
from django.db import models


class AuditAction(models.TextChoices):
    """Audit action types."""
    # Reservation actions
    RESERVATION_CREATED = 'reservation_created', 'Reservation Created'
    RESERVATION_CONFIRMED = 'reservation_confirmed', 'Reservation Confirmed'
    RESERVATION_CANCELLED = 'reservation_cancelled', 'Reservation Cancelled'
    RESERVATION_EXPIRED = 'reservation_expired', 'Reservation Expired'
    
    # Order actions
    ORDER_CREATED = 'order_created', 'Order Created'
    ORDER_STATUS_CHANGED = 'order_status_changed', 'Order Status Changed'
    
    # Stock actions
    STOCK_ADJUSTED = 'stock_adjusted', 'Stock Adjusted'
    STOCK_RESERVED = 'stock_reserved', 'Stock Reserved'
    STOCK_RELEASED = 'stock_released', 'Stock Released'


class AuditLog(models.Model):
    """
    Audit log entry.
    
    This is explicitly called from the service layer, NOT via signals.
    This gives us full control over what gets logged and when.
    """
    actor = models.CharField(
        max_length=255,
        blank=True,
        help_text="User or system that performed the action"
    )
    action = models.CharField(
        max_length=50,
        choices=AuditAction.choices,
        help_text="Type of action performed"
    )
    object_type = models.CharField(
        max_length=100,
        help_text="Type of object affected (e.g., 'Reservation', 'Order')"
    )
    object_id = models.CharField(
        max_length=50,
        help_text="ID of the affected object"
    )
    
    # JSON fields for tracking changes
    old_value = models.JSONField(
        null=True,
        blank=True,
        help_text="Previous state (JSON)"
    )
    new_value = models.JSONField(
        null=True,
        blank=True,
        help_text="New state (JSON)"
    )
    
    # Additional metadata
    metadata = models.JSONField(
        null=True,
        blank=True,
        help_text="Additional context (e.g., request_id, IP)"
    )
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'audit_logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['object_type', 'object_id']),
            models.Index(fields=['action']),
            models.Index(fields=['timestamp']),
            models.Index(fields=['actor']),
        ]
    
    def __str__(self):
        return f"{self.action} on {self.object_type}:{self.object_id} by {self.actor or 'system'}"
