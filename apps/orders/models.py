"""
Order models.
"""
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal

from apps.products.models import Product
from .state_machine import (
    OrderStatus, 
    validate_transition, 
    get_allowed_transitions,
    InvalidTransitionError
)


class Order(models.Model):
    """
    Order model with state machine validation.
    
    Status transitions are validated using the TRANSITION_MAP defined
    in state_machine.py - no if-else chains.
    """
    status = models.CharField(
        max_length=20,
        choices=OrderStatus.CHOICES,
        default=OrderStatus.PENDING
    )
    
    # Customer info
    customer_email = models.EmailField(blank=True)
    customer_name = models.CharField(max_length=255, blank=True)
    
    # Financial
    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    
    # Optional notes
    notes = models.TextField(blank=True)
    
    class Meta:
        db_table = 'orders'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['customer_email']),
            models.Index(fields=['total_amount']),
            # Composite indexes for common queries
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['created_at', 'total_amount']),
        ]
    
    def __str__(self):
        return f"Order {self.id} - {self.status} - ${self.total_amount}"
    
    def get_allowed_transitions(self) -> list:
        """Get list of allowed next statuses."""
        return get_allowed_transitions(self.status)
    
    def can_transition_to(self, new_status: str) -> bool:
        """Check if transition to new_status is allowed."""
        from .state_machine import can_transition
        return can_transition(self.status, new_status)
    
    def transition_to(self, new_status: str) -> None:
        """
        Transition order to new status.
        
        This method validates the transition using the state machine
        and raises InvalidTransitionError if not allowed.
        
        Args:
            new_status: The new status to transition to
            
        Raises:
            InvalidTransitionError: If transition is not valid
        """
        validate_transition(self.status, new_status)
        self.status = new_status


class OrderItem(models.Model):
    """
    Order line item.
    """
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='order_items'
    )
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    
    class Meta:
        db_table = 'order_items'
    
    def __str__(self):
        return f"{self.product.name} x{self.quantity} @ ${self.unit_price}"
    
    @property
    def line_total(self) -> Decimal:
        """Calculate line item total."""
        return self.quantity * self.unit_price
