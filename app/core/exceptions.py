"""Define application-specific exceptions."""


class ApplicationError(Exception):
    """Base exception for application errors."""


class CustomerNotFoundError(ApplicationError):
    """Raised when a customer cannot be found in the database."""


class CustomerInactiveError(ApplicationError):
    """Raised when a customer exists but is inactive."""


class ProductNotFoundError(ApplicationError):
    """Raised when a product cannot be found in the database."""


class ProductInactiveError(ApplicationError):
    """Raised when a product exists but is inactive."""


class DuplicateOrderProductError(ApplicationError):
    """Raised when an order contains the same product more than once."""


class OrderNotFoundError(ApplicationError):
    """Raised when an order cannot be found in the database."""


class OrderNotPayableError(ApplicationError):
    """Raised when an order cannot be paid in its current state."""


class InvalidPaymentAmountError(ApplicationError):
    """Raised when an order has an invalid payment amount."""
