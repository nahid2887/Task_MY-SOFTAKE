"""
Tests for Product app.
"""
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError

from apps.products.models import Product


class ProductModelTests(TestCase):
    """Tests for Product model."""
    
    def test_create_product_with_stock(self):
        """Test creating a product with initial stock."""
        product = Product.objects.create(
            name='Test Product',
            sku='TEST-001',
            price=Decimal('29.99'),
            total_stock=100,
            available_stock=100,
            reserved_stock=0
        )
        
        self.assertEqual(product.total_stock, 100)
        self.assertEqual(product.available_stock, 100)
        self.assertEqual(product.reserved_stock, 0)
    
    def test_stock_invariant_violation_raises_error(self):
        """Test that violating stock invariant raises ValidationError."""
        product = Product(
            name='Bad Product',
            sku='BAD-001',
            price=Decimal('10.00'),
            total_stock=100,
            available_stock=50,  # 50 + 30 != 100
            reserved_stock=30
        )
        
        with self.assertRaises(ValidationError):
            product.clean()
    
    def test_can_reserve_with_sufficient_stock(self):
        """Test can_reserve returns True when stock is available."""
        product = Product.objects.create(
            name='Test Product',
            sku='TEST-002',
            price=Decimal('10.00'),
            total_stock=10,
            available_stock=10,
            reserved_stock=0
        )
        
        self.assertTrue(product.can_reserve(5))
        self.assertTrue(product.can_reserve(10))
        self.assertFalse(product.can_reserve(11))
