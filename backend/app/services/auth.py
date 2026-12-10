from sqlalchemy.orm import Session

from app.repositories.user import get_user_by_email
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.schemas.auth import LoginResponse


DUMMY_HASH = hash_password("dummy-password-not-used")


def authenticate_user(
    db: Session,
    email: str,
    password: str
):
    user = get_user_by_email(db, email)

    if user is None:
        verify_password(password, DUMMY_HASH)
        return None

    if not verify_password(
        password,
        user.hashed_password
    ):
        return None

    if not user.is_active:
        return None

    return user


def login_user(
    db: Session,
    email: str,
    password: str
):
    user = authenticate_user(db, email, password)

    if user is None:
        return None

    access_token = create_access_token(
        str(user.id)
    )

    return LoginResponse(
        access_token=access_token,
        user_id=user.id,
        full_name=user.full_name,
        role=user.role,
        dashboard_url=f"/dashboard/{user.role.value}"
    )