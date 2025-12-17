"""
Cursor-based pagination for orders (Task 4).

Cursor pagination is more efficient than offset pagination for large datasets:
1. Consistent results even when data changes
2. Better performance (no COUNT(*) query)
3. Can't jump to arbitrary pages (but better for infinite scroll)
"""
import base64
from rest_framework.pagination import CursorPagination as DRFCursorPagination


class CursorPagination(DRFCursorPagination):
    """
    Cursor-based pagination for orders.
    
    Usage:
    - GET /api/orders/?cursor=<encoded_cursor>
    - Response includes 'next' and 'previous' cursor links
    
    Why cursor pagination?
    - O(1) performance regardless of page number
    - Stable results when data is being modified
    - Better for real-time feeds and infinite scroll
    """
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
    ordering = '-created_at'  # Default ordering
    cursor_query_param = 'cursor'
    
    def get_paginated_response(self, data):
        """Override to customize response format."""
        from rest_framework.response import Response
        
        return Response({
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data,
        })
