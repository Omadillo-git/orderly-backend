from app.models.enums import UserRole
from app.services.errors import AuthorizationError


def ensure_role(role: UserRole, allowed_roles: set[UserRole]) -> None:
    if role not in allowed_roles:
        raise AuthorizationError("Insufficient permissions")
