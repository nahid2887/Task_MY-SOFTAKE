"""
Order State Machine Implementation.

This module implements order status transitions using a dict-based state machine.
NO if-else jungle - all transitions are defined in TRANSITION_MAP.

Allowed transitions:
- pending → confirmed → processing → shipped → delivered
- pending/confirmed → cancelled
- After shipped → cancel NOT allowed
- delivered is immutable (no transitions out)
"""


class OrderStatus:
    """Order status constants."""
    PENDING = 'pending'
    CONFIRMED = 'confirmed'
    PROCESSING = 'processing'
    SHIPPED = 'shipped'
    DELIVERED = 'delivered'
    CANCELLED = 'cancelled'
    
    CHOICES = [
        (PENDING, 'Pending'),
        (CONFIRMED, 'Confirmed'),
        (PROCESSING, 'Processing'),
        (SHIPPED, 'Shipped'),
        (DELIVERED, 'Delivered'),
        (CANCELLED, 'Cancelled'),
    ]


# ============================================================
# STATE MACHINE TRANSITION MAP
# ============================================================
# This is the single source of truth for all valid transitions.
# Format: { current_status: [allowed_next_statuses] }
# ============================================================

TRANSITION_MAP = {
    OrderStatus.PENDING: [
        OrderStatus.CONFIRMED,
        OrderStatus.CANCELLED,
    ],
    OrderStatus.CONFIRMED: [
        OrderStatus.PROCESSING,
        OrderStatus.CANCELLED,
    ],
    OrderStatus.PROCESSING: [
        OrderStatus.SHIPPED,
        # Note: Cannot cancel from processing
    ],
    OrderStatus.SHIPPED: [
        OrderStatus.DELIVERED,
        # Note: Cannot cancel after shipped
    ],
    OrderStatus.DELIVERED: [
        # Delivered is immutable - no transitions allowed
    ],
    OrderStatus.CANCELLED: [
        # Cancelled is terminal - no transitions allowed
    ],
}


class InvalidTransitionError(Exception):
    """Raised when an invalid state transition is attempted."""
    
    def __init__(self, current_status: str, new_status: str):
        self.current_status = current_status
        self.new_status = new_status
        allowed = TRANSITION_MAP.get(current_status, [])
        message = (
            f"Invalid transition: '{current_status}' → '{new_status}'. "
            f"Allowed transitions from '{current_status}': {allowed or 'none'}"
        )
        super().__init__(message)


def can_transition(current_status: str, new_status: str) -> bool:
    """
    Check if a transition is allowed.
    
    Args:
        current_status: Current order status
        new_status: Desired new status
        
    Returns:
        True if transition is valid, False otherwise
    """
    allowed_transitions = TRANSITION_MAP.get(current_status, [])
    return new_status in allowed_transitions


def validate_transition(current_status: str, new_status: str) -> None:
    """
    Validate a transition and raise exception if invalid.
    
    Args:
        current_status: Current order status
        new_status: Desired new status
        
    Raises:
        InvalidTransitionError: If transition is not allowed
    """
    if not can_transition(current_status, new_status):
        raise InvalidTransitionError(current_status, new_status)


def get_allowed_transitions(current_status: str) -> list:
    """
    Get list of allowed next statuses for a given status.
    
    Args:
        current_status: Current order status
        
    Returns:
        List of allowed next statuses
    """
    return TRANSITION_MAP.get(current_status, [])
