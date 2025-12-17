"""
Audit log serializers.
"""
from rest_framework import serializers
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    """Serializer for AuditLog model."""
    
    class Meta:
        model = AuditLog
        fields = [
            'id', 'actor', 'action', 'object_type', 'object_id',
            'old_value', 'new_value', 'metadata', 'timestamp'
        ]
        read_only_fields = fields
