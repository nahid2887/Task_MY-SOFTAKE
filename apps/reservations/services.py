"""
Reservation service layer.

Contains business logic for reservations with proper locking and transactions.
This is where the audit logging is called explicitly (not via signals).
"""
from django.db import transaction
from django.utils import timezone

from apps.products.models import Product
from apps.reservations.models import Reservation, ReservationStatus


class InsufficientStockError(Exception):
    """Raised when there's not enough stock to reserve."""
    pass


class ReservationNotFoundError(Exception):
    """Raised when reservation is not found."""
    pass


class InvalidReservationStateError(Exception):
    """Raised when reservation is in invalid state for operation."""
    pass


class ReservationService:
    """
    Service class for reservation operations.
    
    All stock modifications use select_for_update with transaction.atomic
    to ensure data integrity under concurrency.
    """
    
    @staticmethod
    @transaction.atomic
    def create_reservation(product_id: int, quantity: int, user_identifier: str = '') -> Reservation:
        """
        Create a new reservation with proper locking.
        
        Uses select_for_update to lock the product row during the transaction.
        This prevents race conditions when multiple requests try to reserve
        the same stock simultaneously.
        
        Args:
            product_id: ID of the product to reserve
            quantity: Number of items to reserve
            user_identifier: Optional identifier for the user
            
        Returns:
            Created Reservation instance
            
        Raises:
            InsufficientStockError: If not enough stock available
            Product.DoesNotExist: If product not found
        """
        # Lock the product row for update
        product = Product.objects.select_for_update().get(id=product_id)
        
        # Check available stock
        if product.available_stock < quantity:
            raise InsufficientStockError(
                f"Requested {quantity}, but only {product.available_stock} available"
            )
        
        # Update stock - maintain invariant
        product.available_stock -= quantity
        product.reserved_stock += quantity
        product.save()
        
        # Create reservation
        reservation = Reservation.objects.create(
            product=product,
            quantity=quantity,
            user_identifier=user_identifier,
            status=ReservationStatus.ACTIVE
        )
        
        # Audit logging is called here explicitly (Task 5)
        from apps.audit.services import AuditService
        AuditService.log_reservation_created(reservation, user_identifier)
        
        return reservation
    
    @staticmethod
    @transaction.atomic
    def cancel_reservation(reservation_id: int) -> Reservation:
        """
        Cancel a reservation and release the stock.
        
        Args:
            reservation_id: ID of the reservation to cancel
            
        Returns:
            Updated Reservation instance
            
        Raises:
            ReservationNotFoundError: If reservation not found
            InvalidReservationStateError: If reservation cannot be cancelled
        """
        try:
            reservation = Reservation.objects.select_for_update().get(id=reservation_id)
        except Reservation.DoesNotExist:
            raise ReservationNotFoundError(f"Reservation {reservation_id} not found")
        
        if reservation.status != ReservationStatus.ACTIVE:
            raise InvalidReservationStateError(
                f"Cannot cancel reservation in '{reservation.status}' status"
            )
        
        # Lock the product and release stock
        product = Product.objects.select_for_update().get(id=reservation.product_id)
        product.available_stock += reservation.quantity
        product.reserved_stock -= reservation.quantity
        product.save()
        
        # Update reservation status
        old_status = reservation.status
        reservation.status = ReservationStatus.CANCELLED
        reservation.cancelled_at = timezone.now()
        reservation.save()
        
        # Audit logging
        from apps.audit.services import AuditService
        AuditService.log_reservation_cancelled(reservation)
        
        return reservation
    
    @staticmethod
    @transaction.atomic
    def confirm_reservation(reservation_id: int) -> Reservation:
        """
        Confirm a reservation (convert to order).
        
        This moves stock from reserved to sold (decrements total_stock).
        
        Args:
            reservation_id: ID of the reservation to confirm
            
        Returns:
            Updated Reservation instance
        """
        try:
            reservation = Reservation.objects.select_for_update().get(id=reservation_id)
        except Reservation.DoesNotExist:
            raise ReservationNotFoundError(f"Reservation {reservation_id} not found")
        
        if reservation.status != ReservationStatus.ACTIVE:
            raise InvalidReservationStateError(
                f"Cannot confirm reservation in '{reservation.status}' status"
            )
        
        # Check if expired
        if reservation.is_expired:
            raise InvalidReservationStateError("Reservation has expired")
        
        # Lock the product and adjust stock
        product = Product.objects.select_for_update().get(id=reservation.product_id)
        product.reserved_stock -= reservation.quantity
        product.total_stock -= reservation.quantity
        product.save()
        
        # Update reservation
        old_status = reservation.status
        reservation.status = ReservationStatus.CONFIRMED
        reservation.confirmed_at = timezone.now()
        reservation.save()
        
        # Audit logging
        from apps.audit.services import AuditService
        AuditService.log_reservation_confirmed(reservation)
        
        return reservation
    
    @staticmethod
    @transaction.atomic
    def expire_reservation(reservation_id: int) -> Reservation:
        """
        Mark a reservation as expired and release stock.
        
        Args:
            reservation_id: ID of the reservation to expire
            
        Returns:
            Updated Reservation instance
        """
        try:
            reservation = Reservation.objects.select_for_update().get(id=reservation_id)
        except Reservation.DoesNotExist:
            raise ReservationNotFoundError(f"Reservation {reservation_id} not found")
        
        if reservation.status != ReservationStatus.ACTIVE:
            return reservation  # Already processed
        
        # Lock the product and release stock
        product = Product.objects.select_for_update().get(id=reservation.product_id)
        product.available_stock += reservation.quantity
        product.reserved_stock -= reservation.quantity
        product.save()
        
        # Update reservation
        reservation.status = ReservationStatus.EXPIRED
        reservation.expired_at = timezone.now()
        reservation.save()
        
        # Audit logging
        from apps.audit.services import AuditService
        AuditService.log_reservation_expired(reservation)
        
        return reservation
    
    @staticmethod
    def cleanup_expired_reservations() -> int:
        """
        Find and expire all reservations that have passed their expiry time.
        
        This is called by the Celery beat task or management command.
        
        Returns:
            Number of reservations expired
        """
        expired_reservations = Reservation.objects.filter(
            status=ReservationStatus.ACTIVE,
            expires_at__lt=timezone.now()
        )
        
        count = 0
        for reservation in expired_reservations:
            try:
                ReservationService.expire_reservation(reservation.id)
                count += 1
            except Exception:
                # Log error but continue processing others
                pass
        
        return count
