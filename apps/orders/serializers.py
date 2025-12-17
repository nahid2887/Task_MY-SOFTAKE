"""
Order serializers.
"""
from rest_framework import serializers
from .models import Order, OrderItem
from .state_machine import get_allowed_transitions


class OrderItemSerializer(serializers.ModelSerializer):
    """Serializer for OrderItem model."""
    
    product_name = serializers.CharField(source='product.name', read_only=True)
    line_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    
    class Meta:
        model = OrderItem
        fields = [
            'id', 'product', 'product_name', 'quantity', 
            'unit_price', 'line_total'
        ]
        read_only_fields = ['unit_price', 'line_total']


class OrderSerializer(serializers.ModelSerializer):
    """Serializer for Order model."""
    
    items = OrderItemSerializer(many=True, read_only=True)
    allowed_transitions = serializers.SerializerMethodField()
    
    class Meta:
        model = Order
        fields = [
            'id', 'status', 'customer_email', 'customer_name',
            'total_amount', 'notes', 'items', 'allowed_transitions',
            'created_at', 'updated_at', 'confirmed_at', 
            'shipped_at', 'delivered_at', 'cancelled_at'
        ]
        read_only_fields = [
            'total_amount', 'created_at', 'updated_at',
            'confirmed_at', 'shipped_at', 'delivered_at', 'cancelled_at'
        ]
    
    def get_allowed_transitions(self, obj):
        """Get list of allowed next statuses."""
        return get_allowed_transitions(obj.status)


class CreateOrderSerializer(serializers.Serializer):
    """Serializer for creating an order."""
    
    customer_email = serializers.EmailField(required=False, default='')
    customer_name = serializers.CharField(max_length=255, required=False, default='')
    notes = serializers.CharField(required=False, default='')
    items = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list
    )
    
    def validate_items(self, value):
        """Validate order items."""
        for item in value:
            if 'product_id' not in item:
                raise serializers.ValidationError("Each item must have product_id")
            if 'quantity' not in item or item['quantity'] <= 0:
                raise serializers.ValidationError("Each item must have positive quantity")
        return value


class UpdateStatusSerializer(serializers.Serializer):
    """Serializer for updating order status."""
    
    status = serializers.CharField()
    
    def validate_status(self, value):
        """Validate status is a valid choice."""
        from .state_machine import OrderStatus
        valid_statuses = [s[0] for s in OrderStatus.CHOICES]
        if value not in valid_statuses:
            raise serializers.ValidationError(
                f"Invalid status. Must be one of: {valid_statuses}"
            )
        return value


class OrderListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for order listing."""
    
    items_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Order
        fields = [
            'id', 'status', 'customer_email', 'customer_name',
            'total_amount', 'items_count', 'created_at'
        ]
    
    def get_items_count(self, obj):
        # Use prefetched data if available
        if hasattr(obj, 'items_count_cached'):
            return obj.items_count_cached
        return obj.items.count()
