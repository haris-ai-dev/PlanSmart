"""Authentication dependency: resolves the signed-in student from the Bearer token."""
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.database import get_db
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    user = db.get(User, decode_access_token(token))
    if user is None:
        raise UnauthorizedError("Your session is invalid or has expired. Please sign in again.")
    if not user.is_active:
        raise ForbiddenError("This account is disabled.")
    return user
