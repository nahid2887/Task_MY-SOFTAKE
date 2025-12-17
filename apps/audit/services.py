"""
Audit service layer.

This service is called EXPLICITLY from other services, NOT via signals.
This is the recommended approach as per Task 5 requirements.

Benefits of explicit audit logging:
1. Full control over what gets logged
2. Can include context not available in signals (e.g., actor, request_id)
3. Clear code flow - easy to understand what triggers logging
4. Can batch or skip logging when needed
5. Easier to test
"""
from typing import Optional, Any
from .models import AuditLog, AuditAction


class AuditService:
    """
    Service class for creating audit log entries.
    
    All methods are static and can be called directly from other services.
    """
    
    @staticmethod
    def log(
        action: str,
        object_type: str,
        object_id: Any,
        actor: str = '',
        old_value: dict = None,
        new_value: dict = None,
        metadata: dict = None
    ) -> AuditLog:
        """
        Create a generic audit log entry.
        
        Args:
            action: The action performed (use AuditAction choices)
            object_type: Type of object (e.g., 'Reservation', 'Order')
            object_id: ID of the affected object
            actor: User or system performing the action
            old_value: Previous state as dict
            new_value: New state as dict
            metadata: Additional context
            
        Returns:
            Created AuditLog instance
        """
        return AuditLog.objects.create(
            action=action,
            object_type=object_type,
            object_id=str(object_id),
            actor=actor,
            old_value=old_value,
            new_value=new_value,
            metadata=metadata
        )
    
    # ==================== Reservation Audit Methods ====================
    
    @staticmethod
    def log_reservation_created(reservation, actor: str = '') -> AuditLog:
        """Log reservation creation."""
        return AuditService.log(
            action=AuditAction.RESERVATION_CREATED,
            object_type='Reservation',
            object_id=reservation.id,
            actor=actor or reservation.user_identifier or 'system',
            new_value={
                'product_id': reservation.product_id,
                'quantity': reservation.quantity,
                'status': reservation.status,
                'expires_at': reservation.expires_at.isoformat(),
            },
            metadata={
                'product_name': reservation.product.name,
                'product_sku': reservation.product.sku,
            }
        )
    
    @staticmethod
    def log_reservation_confirmed(reservation) -> AuditLog:
        """Log reservation confirmation."""
        return AuditService.log(
            action=AuditAction.RESERVATION_CONFIRMED,
            object_type='Reservation',
            object_id=reservation.id,
            actor=reservation.user_identifier or 'system',
            old_value={'status': 'active'},
            new_value={
                'status': reservation.status,
                'confirmed_at': reservation.confirmed_at.isoformat() if reservation.confirmed_at else None,
            }
        )
    
    @staticmethod
    def log_reservation_cancelled(reservation) -> AuditLog:
        """Log reservation cancellation."""
        return AuditService.log(
            action=AuditAction.RESERVATION_CANCELLED,
            object_type='Reservation',
            object_id=reservation.id,
            actor=reservation.user_identifier or 'system',
            old_value={'status': 'active'},
            new_value={
                'status': reservation.status,
                'cancelled_at': reservation.cancelled_at.isoformat() if reservation.cancelled_at else None,
            }
        )
    
    @staticmethod
    def log_reservation_expired(reservation) -> AuditLog:
        """Log reservation expiration."""
        return AuditService.log(
            action=AuditAction.RESERVATION_EXPIRED,
            object_type='Reservation',
            object_id=reservation.id,
            actor='system',
            old_value={'status': 'active'},
            new_value={
                'status': reservation.status,
                'expired_at': reservation.expired_at.isoformat() if reservation.expired_at else None,
            },
            metadata={
                'original_expiry': reservation.expires_at.isoformat(),
            }
        )
    
    # ==================== Order Audit Methods ====================
    
    @staticmethod
    def log_order_created(order, actor: str = '') -> AuditLog:
        """Log order creation."""
        return AuditService.log(
            action=AuditAction.ORDER_CREATED,
            object_type='Order',
            object_id=order.id,
            actor=actor or 'system',
            new_value={
                'status': order.status,
                'total_amount': str(order.total_amount),
                'items_count': order.items.count() if hasattr(order, 'items') else 0,
            }
        )
    
    @staticmethod
    def log_order_status_changed(order, old_status: str, new_status: str, actor: str = '') -> AuditLog:
        """Log order status change."""
        return AuditService.log(
            action=AuditAction.ORDER_STATUS_CHANGED,
            object_type='Order',
            object_id=order.id,
            actor=actor or 'system',
            old_value={'status': old_status},
            new_value={'status': new_status}
        )
    
    # ==================== Stock Audit Methods ====================
    
    @staticmethod
    def log_stock_adjusted(
        product, 
        old_stock: dict, 
        new_stock: dict, 
        reason: str = '',
        actor: str = ''
    ) -> AuditLog:
        """Log stock adjustment."""
        return AuditService.log(
            action=AuditAction.STOCK_ADJUSTED,
            object_type='Product',
            object_id=product.id,
            actor=actor or 'system',
            old_value=old_stock,
            new_value=new_stock,
            metadata={'reason': reason}
        )
