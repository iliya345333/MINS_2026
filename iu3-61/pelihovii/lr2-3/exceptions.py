
class AppError(Exception):
    pass

class ValidationError(AppError):
    pass

class EntityNotFoundError(AppError):
    pass

class DuplicateEntityError(AppError):
    pass

class BusinessRuleError(AppError):
    pass
