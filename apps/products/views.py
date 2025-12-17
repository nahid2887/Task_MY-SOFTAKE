"""
Product views.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import Product
from .serializers import ProductSerializer


class ProductViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Product CRUD operations.
    
    list:
    Return a list of all products.
    
    create:
    Create a new product with initial stock.
    
    retrieve:
    Get details of a specific product.
    
    update:
    Update a product's information.
    
    destroy:
    Delete a product.
    """
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    
    def _add_request_id(self, data, request):
        """Add request_id to response data."""
        if isinstance(data, dict):
            data['request_id'] = getattr(request, 'request_id', None)
        return data
    
    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        response.data = {
            'request_id': getattr(request, 'request_id', None),
            'results': response.data
        }
        return response
    
    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        response.data = self._add_request_id(response.data, request)
        return response
    
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        response.data = self._add_request_id(response.data, request)
        return response
    
    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        response.data = self._add_request_id(response.data, request)
        return response
    
    def destroy(self, request, *args, **kwargs):
        super().destroy(request, *args, **kwargs)
        return Response(
            {'request_id': getattr(request, 'request_id', None), 'message': 'Deleted'},
            status=status.HTTP_200_OK
        )
    
    @swagger_auto_schema(
        operation_description="Get stock summary for a product",
        responses={
            200: openapi.Response(
                description="Stock summary",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'request_id': openapi.Schema(type=openapi.TYPE_STRING, format='uuid'),
                        'total_stock': openapi.Schema(type=openapi.TYPE_INTEGER),
                        'available_stock': openapi.Schema(type=openapi.TYPE_INTEGER),
                        'reserved_stock': openapi.Schema(type=openapi.TYPE_INTEGER),
                    }
                )
            )
        }
    )
    @action(detail=True, methods=['get'])
    def stock(self, request, pk=None):
        """Get stock summary for a product."""
        product = self.get_object()
        return Response({
            'request_id': getattr(request, 'request_id', None),
            **product.get_stock_summary()
        })
