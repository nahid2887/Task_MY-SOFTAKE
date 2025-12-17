"""
Order service layer.

Handles business logic for order operations with audit logging.
"""
from django.db import transaction
from django.utils import timezone
from decimal import Decimal

from .models import Order, OrderItem
from .state_machine import OrderStatus, InvalidTransitionError
from apps.products.models import Product
from apps.audit.services import AuditService


class OrderService:
    """
    Service class for order operations.
    """
    
    @staticmethod
    @transaction.atomic
    def create_order(
        customer_email: str = '',
        customer_name: str = '',
        items: list = None,
        notes: str = ''
    ) -> Order:
        """
        Create a new order with items.
        
        Args:
            customer_email: Customer email
            customer_name: Customer name
            items: List of dicts with product_id, quantity
            notes: Optional order notes
            
        Returns:
            Created Order instance
        """
        order = Order.objects.create(
            customer_email=customer_email,
            customer_name=customer_name,
            notes=notes,
            status=OrderStatus.PENDING
        )
        
        total = Decimal('0.00')
        
        if items:
            for item_data in items:
                product = Product.objects.get(id=item_data['product_id'])
                quantity = item_data['quantity']
                unit_price = product.price
                
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    unit_price=unit_price
                )
                
                total += quantity * unit_price
        
        order.total_amount = total
        order.save()
        
        # Audit logging
        AuditService.log_order_created(order, customer_email)
        
        return order
    
    @staticmethod
    @transaction.atomic
    def update_status(order_id: int, new_status: str, actor: str = '') -> Order:
        """
        Update order status using state machine validation.
        
        Args:
            order_id: ID of the order
            new_status: New status to transition to
            actor: Who is making the change
            
        Returns:
            Updated Order instance
            
        Raises:
            Order.DoesNotExist: If order not found
            InvalidTransitionError: If transition is not allowed
        """
        order = Order.objects.select_for_update().get(id=order_id)
        old_status = order.status
        
        # Use state machine to validate and perform transition
        order.transition_to(new_status)
        
        # Set timestamps based on status
        now = timezone.now()
        if new_status == OrderStatus.CONFIRMED:
            order.confirmed_at = now
        elif new_status == OrderStatus.SHIPPED:
            order.shipped_at = now
        elif new_status == OrderStatus.DELIVERED:
            order.delivered_at = now
        elif new_status == OrderStatus.CANCELLED:
            order.cancelled_at = now
        
        order.save()
        
        # Audit logging
        AuditService.log_order_status_changed(order, old_status, new_status, actor)
        
        return order
    
    @staticmethod
    def confirm_order(order_id: int, actor: str = '') -> Order:
        """Shortcut to confirm an order."""
        return OrderService.update_status(order_id, OrderStatus.CONFIRMED, actor)
    
    @staticmethod
    def process_order(order_id: int, actor: str = '') -> Order:
        """Shortcut to start processing an order."""
        return OrderService.update_status(order_id, OrderStatus.PROCESSING, actor)
    
    @staticmethod
    def ship_order(order_id: int, actor: str = '') -> Order:
        """Shortcut to ship an order."""
        return OrderService.update_status(order_id, OrderStatus.SHIPPED, actor)
    
    @staticmethod
    def deliver_order(order_id: int, actor: str = '') -> Order:
        """Shortcut to mark an order as delivered."""
        return OrderService.update_status(order_id, OrderStatus.DELIVERED, actor)
    
    @staticmethod
    def cancel_order(order_id: int, actor: str = '') -> Order:
        """Shortcut to cancel an order."""
        return OrderService.update_status(order_id, OrderStatus.CANCELLED, actor)
