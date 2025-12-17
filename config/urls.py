"""
URL configuration for Inventory Reservation System.
"""
from django.contrib import admin
from django.urls import path, include, re_path
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

# Swagger/OpenAPI Schema
schema_view = get_schema_view(
    openapi.Info(
        title="Inventory Reservation System API",
        default_version='v1',
        description="""
## Inventory Reservation System

A Django REST API for managing inventory with stock reservations and order management.

### Features:
- **Products**: CRUD operations with stock tracking
- **Reservations**: Time-limited stock reservations with automatic expiration
- **Orders**: Order management with state machine validation
- **Audit Logs**: Complete audit trail of all operations

### Stock Invariant
`available_stock + reserved_stock = total_stock` (always maintained)

### Order State Machine
```
pending → confirmed → processing → shipped → delivered
pending/confirmed → cancelled
```
        """,
        terms_of_service="https://www.example.com/terms/",
        contact=openapi.Contact(email="contact@example.com"),
        license=openapi.License(name="MIT License"),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    # Swagger UI
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    
    # Admin
    path('admin/', admin.site.urls),
    
    # API endpoints
    path('api/', include('apps.products.urls')),
    path('api/', include('apps.reservations.urls')),
    path('api/', include('apps.orders.urls')),
    path('api/', include('apps.audit.urls')),
]
