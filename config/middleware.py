"""
Custom middleware for the application.
"""
import uuid


class RequestIDMiddleware:
    """
    Middleware to add a unique request_id (UUID) to every request.
    This request_id is included in all API responses for tracing.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Generate unique request ID
        request.request_id = str(uuid.uuid4())
        
        # Process request
        response = self.get_response(request)
        
        # Add request_id to response header
        response['X-Request-ID'] = request.request_id
        
        return response
