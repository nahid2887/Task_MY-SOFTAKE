"""
Product models for inventory management.

Key invariant: available_stock + reserved_stock = total_stock (always)
"""
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError


class Product(models.Model):
    """
    Product model with stock management.
    
    Maintains the invariant: available_stock + reserved_stock = total_stock
    """
    name = models.CharField(max_length=255)
    sku = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    # Stock fields - Critical invariant: available + reserved = total
    total_stock = models.PositiveIntegerField(default=0)
    available_stock = models.PositiveIntegerField(default=0)
    reserved_stock = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'products'
        indexes = [
            models.Index(fields=['sku']),
            models.Index(fields=['available_stock']),
        ]
    
    def __str__(self):
        return f"{self.name} (SKU: {self.sku})"
    
    def clean(self):
        """Validate the stock invariant."""
        if self.available_stock + self.reserved_stock != self.total_stock:
            raise ValidationError(
                f"Stock invariant violated: available({self.available_stock}) + "
                f"reserved({self.reserved_stock}) != total({self.total_stock})"
            )
        if self.available_stock < 0:
            raise ValidationError("Available stock cannot be negative")
        if self.reserved_stock < 0:
            raise ValidationError("Reserved stock cannot be negative")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    def can_reserve(self, quantity: int) -> bool:
        """Check if the requested quantity can be reserved."""
        return self.available_stock >= quantity
    
    def get_stock_summary(self) -> dict:
        """Return stock summary for API responses."""
        return {
            'total_stock': self.total_stock,
            'available_stock': self.available_stock,
            'reserved_stock': self.reserved_stock,
        }
