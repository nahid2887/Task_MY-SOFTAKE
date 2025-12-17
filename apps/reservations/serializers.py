"""
Reservation serializers.
"""
from rest_framework import serializers
from .models import Reservation


class ReservationSerializer(serializers.ModelSerializer):
    """Serializer for Reservation model."""
    
    product_name = serializers.CharField(source='product.name', read_only=True)
    time_remaining_seconds = serializers.SerializerMethodField()
    
    class Meta:
        model = Reservation
        fields = [
            'id', 'product', 'product_name', 'quantity', 'status',
            'created_at', 'expires_at', 'confirmed_at', 'expired_at',
            'cancelled_at', 'user_identifier', 'time_remaining_seconds'
        ]
        read_only_fields = [
            'id', 'status', 'created_at', 'expires_at', 
            'confirmed_at', 'expired_at', 'cancelled_at'
        ]
    
    def get_time_remaining_seconds(self, obj):
        """Get remaining time in seconds."""
        return int(obj.time_remaining.total_seconds())


class CreateReservationSerializer(serializers.Serializer):
    """Serializer for creating a reservation."""
    
    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)
    user_identifier = serializers.CharField(max_length=255, required=False, default='')
    
    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Quantity must be positive")
        return value
