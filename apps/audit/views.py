"""
Audit log views.
"""
from rest_framework import viewsets
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing audit logs (read-only).
    
    GET /api/audit-logs/ - List all audit logs
    GET /api/audit-logs/{id}/ - Get audit log detail
    """
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    filterset_fields = ['action', 'object_type', 'object_id', 'actor']
    
    def _response(self, data, request):
        """Helper to add request_id to response."""
        if isinstance(data, dict):
            data['request_id'] = getattr(request, 'request_id', None)
        return data
    
    @swagger_auto_schema(
        operation_description="List all audit logs with optional filtering",
        manual_parameters=[
            openapi.Parameter('action', openapi.IN_QUERY, description="Filter by action type", type=openapi.TYPE_STRING),
            openapi.Parameter('object_type', openapi.IN_QUERY, description="Filter by object type", type=openapi.TYPE_STRING),
            openapi.Parameter('object_id', openapi.IN_QUERY, description="Filter by object ID", type=openapi.TYPE_INTEGER),
            openapi.Parameter('actor', openapi.IN_QUERY, description="Filter by actor", type=openapi.TYPE_STRING),
        ]
    )
    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset[:100], many=True)  # Limit to 100
        return Response(self._response({
            'results': serializer.data
        }, request))
    
    @swagger_auto_schema(
        operation_description="Retrieve a specific audit log entry"
    )
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response(self._response(serializer.data, request))
