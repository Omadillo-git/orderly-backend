class DomainError(Exception):
    pass


class InvalidStatusTransitionError(DomainError):
    pass


class AuthorizationError(DomainError):
    pass


class ValidationError(DomainError):
    pass


class NotFoundError(DomainError):
    pass
