from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token, hash_password, verify_password
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.errors import AuthorizationError, ValidationError


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.refresh_repo = RefreshTokenRepository(db)

    def register(self, payload: RegisterRequest) -> User:
        if self.user_repo.get_by_phone(payload.phone):
            raise ValidationError("Phone already registered")

        user = User(
            full_name=payload.full_name,
            phone=payload.phone,
            role=payload.role,
            hashed_password=hash_password(payload.password),
        )
        self.user_repo.create(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, payload: LoginRequest) -> tuple[str, str]:
        user = self.user_repo.get_by_phone(payload.phone)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise AuthorizationError("Invalid credentials")

        access_token = create_access_token(user_id=user.id, role=user.role.value)
        refresh_token = create_refresh_token(user_id=user.id)

        self.refresh_repo.create(
            RefreshToken(
                user_id=user.id,
                token=refresh_token,
                expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            )
        )
        self.db.commit()

        return access_token, refresh_token

    def refresh(self, token: str) -> str:
        token_record = self.refresh_repo.get_by_token(token)
        if not token_record or token_record.expires_at < datetime.utcnow():
            raise AuthorizationError("Invalid refresh token")

        user = self.user_repo.get_by_id(token_record.user_id)
        if not user:
            raise AuthorizationError("User not found")

        return create_access_token(user_id=user.id, role=user.role.value)
