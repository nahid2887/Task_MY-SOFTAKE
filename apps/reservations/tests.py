"""
Tests for Reservation app.
"""
import unittest
from decimal import Decimal
from datetime import timedelta
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from django.db import connection
from concurrent.futures import ThreadPoolExecutor, as_completed

from apps.products.models import Product
from apps.reservations.models import Reservation, ReservationStatus
from apps.reservations.services import (
    ReservationService,
    InsufficientStockError,
    InvalidReservationStateError
)


class ReservationServiceTests(TestCase):
    """Tests for ReservationService."""
    
    def setUp(self):
        """Set up test data."""
        self.product = Product.objects.create(
            name='Test Product',
            sku='TEST-001',
            price=Decimal('99.99'),
            total_stock=10,
            available_stock=10,
            reserved_stock=0
        )
    
    def test_create_reservation_success(self):
        """Test successful reservation creation."""
        reservation = ReservationService.create_reservation(
            product_id=self.product.id,
            quantity=3,
            user_identifier='test-user'
        )
        
        self.assertEqual(reservation.quantity, 3)
        self.assertEqual(reservation.status, ReservationStatus.ACTIVE)
        
        # Verify stock was updated
        self.product.refresh_from_db()
        self.assertEqual(self.product.available_stock, 7)
        self.assertEqual(self.product.reserved_stock, 3)
    
    def test_create_reservation_insufficient_stock(self):
        """Test reservation fails when stock is insufficient."""
        with self.assertRaises(InsufficientStockError):
            ReservationService.create_reservation(
                product_id=self.product.id,
                quantity=15,  # More than available
                user_identifier='test-user'
            )
        
        # Verify stock unchanged
        self.product.refresh_from_db()
        self.assertEqual(self.product.available_stock, 10)
        self.assertEqual(self.product.reserved_stock, 0)
    
    def test_cancel_reservation_releases_stock(self):
        """Test cancelling a reservation releases stock."""
        reservation = ReservationService.create_reservation(
            product_id=self.product.id,
            quantity=5,
            user_identifier='test-user'
        )
        
        # Cancel
        cancelled = ReservationService.cancel_reservation(reservation.id)
        
        self.assertEqual(cancelled.status, ReservationStatus.CANCELLED)
        
        # Verify stock released
        self.product.refresh_from_db()
        self.assertEqual(self.product.available_stock, 10)
        self.assertEqual(self.product.reserved_stock, 0)
    
    def test_confirm_reservation_deducts_stock(self):
        """Test confirming a reservation deducts from total stock."""
        reservation = ReservationService.create_reservation(
            product_id=self.product.id,
            quantity=3,
            user_identifier='test-user'
        )
        
        # Confirm
        confirmed = ReservationService.confirm_reservation(reservation.id)
        
        self.assertEqual(confirmed.status, ReservationStatus.CONFIRMED)
        
        # Verify total stock reduced
        self.product.refresh_from_db()
        self.assertEqual(self.product.total_stock, 7)  # 10 - 3
        self.assertEqual(self.product.available_stock, 7)
        self.assertEqual(self.product.reserved_stock, 0)
    
    def test_expire_reservation_releases_stock(self):
        """Test expiring a reservation releases stock."""
        reservation = ReservationService.create_reservation(
            product_id=self.product.id,
            quantity=4,
            user_identifier='test-user'
        )
        
        # Expire
        expired = ReservationService.expire_reservation(reservation.id)
        
        self.assertEqual(expired.status, ReservationStatus.EXPIRED)
        
        # Verify stock released
        self.product.refresh_from_db()
        self.assertEqual(self.product.available_stock, 10)
        self.assertEqual(self.product.reserved_stock, 0)
    
    def test_stock_invariant_maintained(self):
        """Test that stock invariant is always maintained."""
        # Create reservation
        reservation = ReservationService.create_reservation(
            product_id=self.product.id,
            quantity=5,
            user_identifier='test-user'
        )
        
        self.product.refresh_from_db()
        self.assertEqual(
            self.product.available_stock + self.product.reserved_stock,
            self.product.total_stock
        )
        
        # Cancel
        ReservationService.cancel_reservation(reservation.id)
        
        self.product.refresh_from_db()
        self.assertEqual(
            self.product.available_stock + self.product.reserved_stock,
            self.product.total_stock
        )


class ReservationConcurrencyTests(TransactionTestCase):
    """Tests for concurrent reservation handling."""
    
    @unittest.skipIf(
        connection.vendor == 'sqlite',
        'SQLite does not support row-level locking (select_for_update). '
        'Run with PostgreSQL for concurrency tests, or use scripts/chaos_test.py'
    )
    def test_concurrent_reservations_no_overselling(self):
        """Test that concurrent reservations don't oversell stock."""
        # Create product with limited stock
        product = Product.objects.create(
            name='Limited Stock Product',
            sku='LIMITED-001',
            price=Decimal('50.00'),
            total_stock=5,
            available_stock=5,
            reserved_stock=0
        )
        
        def attempt_reservation(attempt_num):
            """Attempt a single reservation."""
            connection.close()  # Close connection for thread safety
            try:
                ReservationService.create_reservation(
                    product_id=product.id,
                    quantity=1,
                    user_identifier=f'user-{attempt_num}'
                )
                return True
            except InsufficientStockError:
                return False
        
        # Fire 20 concurrent attempts for 5 items
        results = []
        with ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(attempt_reservation, i) for i in range(20)]
            for future in as_completed(futures):
                results.append(future.result())
        
        successes = sum(1 for r in results if r)
        
        # Exactly 5 should succeed
        self.assertEqual(successes, 5)
        
        # Verify final stock state
        product.refresh_from_db()
        self.assertEqual(product.available_stock, 0)
        self.assertEqual(product.reserved_stock, 5)
        self.assertGreaterEqual(product.available_stock, 0)  # Never negative
