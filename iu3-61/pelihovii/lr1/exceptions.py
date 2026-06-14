class AppError(Exception):
    """Base application exception."""


class ValidationError(AppError):
    """Raised when input data is invalid."""


class EntityNotFoundError(AppError):
    """Raised when entity was not found."""


class DuplicateEntityError(AppError):
    """Raised when trying to add an already existing logical entity."""


class BusinessRuleError(AppError):
    """Raised when a business rule is violated."""


class InvalidStatusTransitionError(BusinessRuleError):
    """Raised when status transition is not allowed."""
