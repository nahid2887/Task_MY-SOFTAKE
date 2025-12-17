"""
Order filters for Task 4 performance optimization.

Supports:
- Date range filtering (created_after, created_before)
- Status filtering
- Total amount range (min_total, max_total)
"""
import django_filters
from .models import Order


class OrderFilter(django_filters.FilterSet):
    """
    Filter class for Order model.
    
    Supports filtering by:
    - status: exact match
    - created_after: orders created after this datetime
    - created_before: orders created before this datetime
    - min_total: minimum total_amount
    - max_total: maximum total_amount
    
    These filters utilize the database indexes we've added:
    - Index on 'status' for status filtering
    - Index on 'created_at' for date range queries
    - Index on 'total_amount' for amount filtering
    - Composite index on 'status, created_at' for combined filters
    """
    
    # Date range filters
    created_after = django_filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='gte',
        help_text='Filter orders created after this datetime (ISO format)'
    )
    created_before = django_filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='lte',
        help_text='Filter orders created before this datetime (ISO format)'
    )
    
    # Amount range filters
    min_total = django_filters.NumberFilter(
        field_name='total_amount',
        lookup_expr='gte',
        help_text='Minimum total amount'
    )
    max_total = django_filters.NumberFilter(
        field_name='total_amount',
        lookup_expr='lte',
        help_text='Maximum total amount'
    )
    
    # Status filter
    status = django_filters.ChoiceFilter(
        choices=Order._meta.get_field('status').choices,
        help_text='Filter by order status'
    )
    
    class Meta:
        model = Order
        fields = ['status', 'created_after', 'created_before', 'min_total', 'max_total']
