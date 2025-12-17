"""
Reservation models for inventory reservation system.

Reservations are temporary holds on stock that expire after a configured time.
"""
from django.db import models
from django.utils import timezone
from datetime import timedelta
from django.conf import settings

from apps.products.models import Product


class ReservationStatus(models.TextChoices):
    """Reservation status choices."""
    ACTIVE = 'active', 'Active'
    CONFIRMED = 'confirmed', 'Confirmed'
    EXPIRED = 'expired', 'Expired'
    CANCELLED = 'cancelled', 'Cancelled'


class Reservation(models.Model):
    """
    Reservation model for holding stock temporarily.
    
    When created:
    - Decrements available_stock
    - Increments reserved_stock
    
    When expired/cancelled:
    - Increments available_stock
    - Decrements reserved_stock
    
    When confirmed (converted to order):
    - Decrements reserved_stock
    - Decrements total_stock
    """
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='reservations'
    )
    quantity = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=ReservationStatus.choices,
        default=ReservationStatus.ACTIVE
    )
    
    # Expiration tracking
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    confirmed_at = models.DateTimeField(null=True, blank=True)
    expired_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    
    # Optional user tracking
    user_identifier = models.CharField(max_length=255, blank=True)
    
    class Meta:
        db_table = 'reservations'
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['expires_at']),
            models.Index(fields=['product', 'status']),
        ]
    
    def __str__(self):
        return f"Reservation {self.id} - {self.product.name} x{self.quantity} ({self.status})"
    
    def save(self, *args, **kwargs):
        # Set expiration time if not set (default: 10 minutes)
        if not self.expires_at:
            expiry_minutes = getattr(settings, 'RESERVATION_EXPIRY_MINUTES', 10)
            self.expires_at = timezone.now() + timedelta(minutes=expiry_minutes)
        super().save(*args, **kwargs)
    
    @property
    def is_expired(self) -> bool:
        """Check if reservation has expired."""
        return (
            self.status == ReservationStatus.ACTIVE and 
            timezone.now() > self.expires_at
        )
    
    @property
    def time_remaining(self) -> timedelta:
        """Get remaining time before expiration."""
        if self.status != ReservationStatus.ACTIVE:
            return timedelta(0)
        remaining = self.expires_at - timezone.now()
        return max(remaining, timedelta(0))
