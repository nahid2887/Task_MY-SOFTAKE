"""
Tests for Audit app.
"""
from decimal import Decimal
from django.test import TestCase

from apps.products.models import Product
from apps.reservations.services import ReservationService
from apps.orders.services import OrderService
from apps.audit.models import AuditLog, AuditAction


class AuditLogTests(TestCase):
    """Tests for audit logging."""
    
    def setUp(self):
        """Set up test data."""
        self.product = Product.objects.create(
            name='Test Product',
            sku='TEST-001',
            price=Decimal('50.00'),
            total_stock=100,
            available_stock=100,
            reserved_stock=0
        )
    
    def test_reservation_created_logged(self):
        """Test that reservation creation is logged."""
        ReservationService.create_reservation(
            product_id=self.product.id,
            quantity=5,
            user_identifier='test-user'
        )
        
        log = AuditLog.objects.filter(
            action=AuditAction.RESERVATION_CREATED
        ).first()
        
        self.assertIsNotNone(log)
        self.assertEqual(log.object_type, 'Reservation')
    
    def test_reservation_expired_logged(self):
        """Test that reservation expiration is logged."""
        reservation = ReservationService.create_reservation(
            product_id=self.product.id,
            quantity=5,
            user_identifier='test-user'
        )
        
        ReservationService.expire_reservation(reservation.id)
        
        log = AuditLog.objects.filter(
            action=AuditAction.RESERVATION_EXPIRED
        ).first()
        
        self.assertIsNotNone(log)
    
    def test_order_created_logged(self):
        """Test that order creation is logged."""
        OrderService.create_order(
            customer_email='test@example.com',
            items=[{'product_id': self.product.id, 'quantity': 1}]
        )
        
        log = AuditLog.objects.filter(
            action=AuditAction.ORDER_CREATED
        ).first()
        
        self.assertIsNotNone(log)
        self.assertEqual(log.object_type, 'Order')
    
    def test_order_status_change_logged(self):
        """Test that order status changes are logged."""
        order = OrderService.create_order(customer_email='test@example.com')
        
        # Clear previous logs
        AuditLog.objects.all().delete()
        
        # Change status
        OrderService.confirm_order(order.id)
        
        log = AuditLog.objects.filter(
            action=AuditAction.ORDER_STATUS_CHANGED
        ).first()
        
        self.assertIsNotNone(log)
        self.assertEqual(log.old_value['status'], 'pending')
        self.assertEqual(log.new_value['status'], 'confirmed')
