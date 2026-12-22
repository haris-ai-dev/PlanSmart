from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserUpdate


def _token_for(user: User) -> TokenResponse:
    return TokenResponse(access_token=create_access_token(user.id), user=user)


def register(db: Session, data: RegisterRequest) -> TokenResponse:
    if db.scalar(select(User).where(User.email == data.email)):
        raise ConflictError("An account with this email already exists. Sign in instead.", code="EMAIL_ALREADY_REGISTERED")
    user = User(name=data.name, email=data.email, hashed_password=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return _token_for(user)


def authenticate(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None or not verify_password(password, user.hashed_password):
        # Same message for both cases so accounts cannot be probed.
        raise UnauthorizedError("Email or password is incorrect.", code="INVALID_CREDENTIALS")
    return user


def login(db: Session, data: LoginRequest) -> TokenResponse:
    return _token_for(authenticate(db, data.email, data.password))


def update_profile(db: Session, user: User, data: UserUpdate) -> User:
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user
