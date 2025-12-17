"""
Reservation views.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from apps.products.models import Product
from .models import Reservation
from .serializers import ReservationSerializer, CreateReservationSerializer
from .services import (
    ReservationService,
    InsufficientStockError,
    ReservationNotFoundError,
    InvalidReservationStateError
)


class ReservationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Reservation operations.
    
    Reservations are time-limited holds on product stock (default: 10 minutes).
    Uses database-level locking (select_for_update) to prevent race conditions.
    
    list:
    Return all reservations.
    
    create:
    Create a new reservation. Stock is immediately reserved.
    
    retrieve:
    Get details of a specific reservation.
    """
    queryset = Reservation.objects.all().select_related('product')
    serializer_class = ReservationSerializer
    
    def _response(self, data, request, status_code=status.HTTP_200_OK):
        """Helper to add request_id to response."""
        if isinstance(data, dict):
            data['request_id'] = getattr(request, 'request_id', None)
        return Response(data, status=status_code)
    
    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return self._response({
            'results': serializer.data
        }, request)
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return self._response(serializer.data, request)
    
    @swagger_auto_schema(
        operation_description="Create a new stock reservation (expires in 10 minutes)",
        request_body=CreateReservationSerializer,
        responses={
            201: ReservationSerializer,
            400: "Insufficient stock",
            404: "Product not found"
        }
    )
    def create(self, request, *args, **kwargs):
        """
        Create a new reservation.
        
        Uses select_for_update + transaction.atomic to prevent race conditions.
        """
        serializer = CreateReservationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            reservation = ReservationService.create_reservation(
                product_id=serializer.validated_data['product_id'],
                quantity=serializer.validated_data['quantity'],
                user_identifier=serializer.validated_data.get('user_identifier', '')
            )
            
            return self._response(
                ReservationSerializer(reservation).data,
                request,
                status.HTTP_201_CREATED
            )
            
        except Product.DoesNotExist:
            return self._response(
                {'error': 'Product not found'},
                request,
                status.HTTP_404_NOT_FOUND
            )
        except InsufficientStockError as e:
            return self._response(
                {'error': str(e)},
                request,
                status.HTTP_400_BAD_REQUEST
            )
    
    @swagger_auto_schema(
        operation_description="Cancel a reservation and release the reserved stock back to available",
        responses={
            200: ReservationSerializer,
            400: "Invalid reservation state",
            404: "Reservation not found"
        }
    )
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a reservation and release stock."""
        try:
            reservation = ReservationService.cancel_reservation(int(pk))
            return self._response(
                ReservationSerializer(reservation).data,
                request
            )
        except ReservationNotFoundError as e:
            return self._response(
                {'error': str(e)},
                request,
                status.HTTP_404_NOT_FOUND
            )
        except InvalidReservationStateError as e:
            return self._response(
                {'error': str(e)},
                request,
                status.HTTP_400_BAD_REQUEST
            )
    
    @swagger_auto_schema(
        operation_description="Confirm a reservation (deducts from total stock)",
        responses={
            200: ReservationSerializer,
            400: "Invalid reservation state or expired",
            404: "Reservation not found"
        }
    )
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """Confirm a reservation (convert to order)."""
        try:
            reservation = ReservationService.confirm_reservation(int(pk))
            return self._response(
                ReservationSerializer(reservation).data,
                request
            )
        except ReservationNotFoundError as e:
            return self._response(
                {'error': str(e)},
                request,
                status.HTTP_404_NOT_FOUND
            )
        except InvalidReservationStateError as e:
            return self._response(
                {'error': str(e)},
                request,
                status.HTTP_400_BAD_REQUEST
            )
