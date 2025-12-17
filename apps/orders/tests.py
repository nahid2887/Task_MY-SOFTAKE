"""
Tests for Order app - State Machine.
"""
from decimal import Decimal
from django.test import TestCase

from apps.products.models import Product
from apps.orders.models import Order, OrderItem
from apps.orders.state_machine import (
    OrderStatus,
    TRANSITION_MAP,
    can_transition,
    validate_transition,
    InvalidTransitionError
)
from apps.orders.services import OrderService


class StateMachineTests(TestCase):
    """Tests for order state machine transitions."""
    
    def test_valid_transition_pending_to_confirmed(self):
        """Test valid transition from pending to confirmed."""
        self.assertTrue(can_transition(OrderStatus.PENDING, OrderStatus.CONFIRMED))
    
    def test_valid_transition_pending_to_cancelled(self):
        """Test valid transition from pending to cancelled."""
        self.assertTrue(can_transition(OrderStatus.PENDING, OrderStatus.CANCELLED))
    
    def test_valid_transition_confirmed_to_processing(self):
        """Test valid transition from confirmed to processing."""
        self.assertTrue(can_transition(OrderStatus.CONFIRMED, OrderStatus.PROCESSING))
    
    def test_valid_transition_shipped_to_delivered(self):
        """Test valid transition from shipped to delivered."""
        self.assertTrue(can_transition(OrderStatus.SHIPPED, OrderStatus.DELIVERED))
    
    def test_invalid_transition_shipped_to_cancelled(self):
        """Test that shipped orders cannot be cancelled."""
        self.assertFalse(can_transition(OrderStatus.SHIPPED, OrderStatus.CANCELLED))
    
    def test_invalid_transition_delivered_immutable(self):
        """Test that delivered orders cannot transition to any state."""
        for status in [s[0] for s in OrderStatus.CHOICES]:
            self.assertFalse(can_transition(OrderStatus.DELIVERED, status))
    
    def test_invalid_transition_raises_error(self):
        """Test that invalid transitions raise InvalidTransitionError."""
        with self.assertRaises(InvalidTransitionError) as context:
            validate_transition(OrderStatus.SHIPPED, OrderStatus.CANCELLED)
        
        self.assertIn('shipped', str(context.exception))
        self.assertIn('cancelled', str(context.exception))
    
    def test_cannot_skip_states(self):
        """Test that you cannot skip intermediate states."""
        # Cannot go from pending directly to shipped
        self.assertFalse(can_transition(OrderStatus.PENDING, OrderStatus.SHIPPED))
        
        # Cannot go from pending directly to delivered
        self.assertFalse(can_transition(OrderStatus.PENDING, OrderStatus.DELIVERED))


class OrderServiceTests(TestCase):
    """Tests for OrderService."""
    
    def setUp(self):
        """Set up test data."""
        self.product = Product.objects.create(
            name='Test Product',
            sku='TEST-001',
            price=Decimal('25.00'),
            total_stock=100,
            available_stock=100,
            reserved_stock=0
        )
    
    def test_create_order(self):
        """Test creating a new order."""
        order = OrderService.create_order(
            customer_email='test@example.com',
            customer_name='Test User',
            items=[{'product_id': self.product.id, 'quantity': 2}]
        )
        
        self.assertEqual(order.status, OrderStatus.PENDING)
        self.assertEqual(order.customer_email, 'test@example.com')
        self.assertEqual(order.total_amount, Decimal('50.00'))  # 2 * 25.00
    
    def test_order_state_transitions(self):
        """Test full order lifecycle transitions."""
        order = OrderService.create_order(
            customer_email='test@example.com',
            items=[{'product_id': self.product.id, 'quantity': 1}]
        )
        
        # pending -> confirmed
        order = OrderService.confirm_order(order.id)
        self.assertEqual(order.status, OrderStatus.CONFIRMED)
        
        # confirmed -> processing
        order = OrderService.process_order(order.id)
        self.assertEqual(order.status, OrderStatus.PROCESSING)
        
        # processing -> shipped
        order = OrderService.ship_order(order.id)
        self.assertEqual(order.status, OrderStatus.SHIPPED)
        
        # shipped -> delivered
        order = OrderService.deliver_order(order.id)
        self.assertEqual(order.status, OrderStatus.DELIVERED)
    
    def test_cancel_order_from_pending(self):
        """Test cancelling order from pending status."""
        order = OrderService.create_order(customer_email='test@example.com')
        
        cancelled = OrderService.cancel_order(order.id)
        self.assertEqual(cancelled.status, OrderStatus.CANCELLED)
    
    def test_cancel_order_from_confirmed(self):
        """Test cancelling order from confirmed status."""
        order = OrderService.create_order(customer_email='test@example.com')
        order = OrderService.confirm_order(order.id)
        
        cancelled = OrderService.cancel_order(order.id)
        self.assertEqual(cancelled.status, OrderStatus.CANCELLED)
    
    def test_cannot_cancel_shipped_order(self):
        """Test that shipped orders cannot be cancelled."""
        order = OrderService.create_order(customer_email='test@example.com')
        order = OrderService.confirm_order(order.id)
        order = OrderService.process_order(order.id)
        order = OrderService.ship_order(order.id)
        
        with self.assertRaises(InvalidTransitionError):
            OrderService.cancel_order(order.id)
