"""
Order views with filtering, sorting, and cursor pagination (Task 4).
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Count
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import Order, OrderItem
from .serializers import (
    OrderSerializer, 
    OrderListSerializer,
    CreateOrderSerializer, 
    UpdateStatusSerializer
)
from .services import OrderService
from .state_machine import InvalidTransitionError
from .pagination import CursorPagination
from .filters import OrderFilter


class OrderViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Order operations with filtering, sorting, and cursor pagination.
    
    ## Filtering
    - `status`: Filter by order status (pending, confirmed, processing, shipped, delivered, cancelled)
    - `created_after`: Filter orders created after this datetime (ISO format)
    - `created_before`: Filter orders created before this datetime (ISO format)
    - `min_total`: Minimum total amount
    - `max_total`: Maximum total amount
    
    ## Sorting
    - `ordering=created_at`: Oldest first
    - `ordering=-created_at`: Newest first (default)
    - `ordering=total_amount`: Lowest value first
    - `ordering=-total_amount`: Highest value first
    
    ## State Machine
    Valid transitions:
    - pending → confirmed → processing → shipped → delivered
    - pending/confirmed → cancelled
    - shipped/delivered cannot be cancelled
    """
    serializer_class = OrderSerializer
    pagination_class = CursorPagination
    filterset_class = OrderFilter
    
    # Allowed ordering fields
    ordering_fields = ['created_at', 'total_amount', 'updated_at']
    ordering = ['-created_at']  # Default: newest first
    
    def get_queryset(self):
        """
        Optimized queryset with prefetch_related.
        
        Query optimization:
        - prefetch_related('items'): Prevents N+1 on order items
        - prefetch_related('items__product'): Prevents N+1 on products
        - This reduces queries from O(n) to O(1)
        """
        return Order.objects.prefetch_related(
            'items',
            'items__product'
        ).order_by('-created_at')
    
    def get_serializer_class(self):
        """Use lightweight serializer for list view."""
        if self.action == 'list':
            return OrderListSerializer
        return OrderSerializer
    
    def _response(self, data, request, status_code=status.HTTP_200_OK):
        """Helper to add request_id to response."""
        if isinstance(data, dict):
            data['request_id'] = getattr(request, 'request_id', None)
        return Response(data, status=status_code)
    
    def list(self, request, *args, **kwargs):
        """
        List orders with filtering, sorting, and pagination.
        
        Query Parameters:
        - status: Filter by status (e.g., pending, confirmed)
        - created_after: Filter orders created after this date
        - created_before: Filter orders created before this date
        - min_total: Minimum total amount
        - max_total: Maximum total amount
        - ordering: Sort field (created_at, -created_at, total_amount, -total_amount)
        - cursor: Cursor for pagination
        """
        queryset = self.filter_queryset(self.get_queryset())
        
        # Apply ordering
        ordering = request.query_params.get('ordering', '-created_at')
        if ordering in ['created_at', '-created_at', 'total_amount', '-total_amount']:
            queryset = queryset.order_by(ordering)
        
        # Paginate
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            response = self.get_paginated_response(serializer.data)
            response.data['request_id'] = getattr(request, 'request_id', None)
            return response
        
        serializer = self.get_serializer(queryset, many=True)
        return self._response({'results': serializer.data}, request)
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return self._response(serializer.data, request)
    
    @swagger_auto_schema(
        operation_description="Create a new order",
        request_body=CreateOrderSerializer,
        responses={201: OrderSerializer}
    )
    def create(self, request, *args, **kwargs):
        """Create a new order."""
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        order = OrderService.create_order(
            customer_email=serializer.validated_data.get('customer_email', ''),
            customer_name=serializer.validated_data.get('customer_name', ''),
            items=serializer.validated_data.get('items', []),
            notes=serializer.validated_data.get('notes', '')
        )
        
        return self._response(
            OrderSerializer(order).data,
            request,
            status.HTTP_201_CREATED
        )
    
    @swagger_auto_schema(
        operation_description="Update order status using state machine validation",
        request_body=UpdateStatusSerializer,
        responses={
            200: OrderSerializer,
            400: "Invalid transition",
            404: "Order not found"
        }
    )
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """
        Update order status using state machine.
        
        POST /api/orders/{id}/update_status/
        Body: {"status": "confirmed"}
        """
        serializer = UpdateStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            order = OrderService.update_status(
                order_id=int(pk),
                new_status=serializer.validated_data['status'],
                actor=request.user.email if request.user.is_authenticated else ''
            )
            return self._response(OrderSerializer(order).data, request)
            
        except Order.DoesNotExist:
            return self._response(
                {'error': 'Order not found'},
                request,
                status.HTTP_404_NOT_FOUND
            )
        except InvalidTransitionError as e:
            return self._response(
                {'error': str(e)},
                request,
                status.HTTP_400_BAD_REQUEST
            )
    
    @swagger_auto_schema(
        operation_description="Confirm an order (shortcut for update_status to 'confirmed')",
        responses={
            200: OrderSerializer,
            400: "Invalid transition",
            404: "Order not found"
        }
    )
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """Confirm an order."""
        try:
            order = OrderService.confirm_order(int(pk))
            return self._response(OrderSerializer(order).data, request)
        except InvalidTransitionError as e:
            return self._response({'error': str(e)}, request, status.HTTP_400_BAD_REQUEST)
    
    @swagger_auto_schema(
        operation_description="Cancel an order (shortcut for update_status to 'cancelled')",
        responses={
            200: OrderSerializer,
            400: "Invalid transition",
            404: "Order not found"
        }
    )
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel an order."""
        try:
            order = OrderService.cancel_order(int(pk))
            return self._response(OrderSerializer(order).data, request)
        except InvalidTransitionError as e:
            return self._response({'error': str(e)}, request, status.HTTP_400_BAD_REQUEST)
