"""
Custom exception handler to include request_id in all responses.
"""
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """
    Custom exception handler that includes request_id in error responses.
    """
    response = exception_handler(exc, context)
    
    if response is not None:
        request = context.get('request')
        request_id = getattr(request, 'request_id', None)
        
        if request_id:
            response.data['request_id'] = request_id
    
    return response
