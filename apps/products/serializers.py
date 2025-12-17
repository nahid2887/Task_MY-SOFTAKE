"""
Product serializers.
"""
from rest_framework import serializers
from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    """Serializer for Product model."""
    
    class Meta:
        model = Product
        fields = [
            'id', 'name', 'sku', 'description', 'price',
            'total_stock', 'available_stock', 'reserved_stock',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['available_stock', 'reserved_stock', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        """When creating a product, available_stock equals total_stock."""
        validated_data['available_stock'] = validated_data.get('total_stock', 0)
        validated_data['reserved_stock'] = 0
        return super().create(validated_data)


class ProductStockSerializer(serializers.Serializer):
    """Serializer for stock adjustment operations."""
    quantity = serializers.IntegerField(min_value=1)
    
    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be positive")
        return value
