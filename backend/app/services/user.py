from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User
from app.core.enums import UserRole
from app.core.security import hash_password

from app.schemas.user import (
    UserCreate,
    UserUpdate,
)


MANAGEABLE_ROLES = {
    UserRole.ADMIN,
    UserRole.MANAGER,
    UserRole.VIEWER,
}


class UserNotFoundError(Exception):
    pass


class UserManagementError(ValueError):
    pass


def validate_assignable_role(role: UserRole):

    if role not in MANAGEABLE_ROLES:
        raise UserManagementError(
            "This role cannot be assigned."
        )


def get_managed_user(
    db: Session,
    user_id: UUID,
) -> User:

    statement = (
        select(User)
        .where(
            User.id == user_id,
            User.role != UserRole.SUPERADMIN,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    user = db.scalar(statement)

    if user is None:
        raise UserNotFoundError("User not found.")

    return user

def create_user(
    db: Session,
    data: UserCreate,
) -> User:

    validate_assignable_role(data.role)

    email = str(data.email).strip().lower()

    existing_user = db.scalar(
        select(User).where(
            User.email == email
        )
    )

    if existing_user is not None:
        raise UserManagementError(
            "A user with this email already exists."
        )

    user = User(
        full_name=data.full_name,
        email=email,
        phone=data.phone,

        hashed_password=hash_password(
            data.password.get_secret_value()
        ),

        role=data.role,
        is_active=True,
    )

    db.add(user)

    return user

def get_users(
    db: Session,
    current_user: User,
    role: UserRole | None = None,
    is_active: bool | None = None,
) -> list[User]:

    statement = select(User)

    if current_user.role == UserRole.ADMIN:

        statement = statement.where(
            User.role != UserRole.SUPERADMIN
        )

    elif current_user.role != UserRole.SUPERADMIN:

        raise UserManagementError(
            "Permission denied."
        )

    if role is not None:
        statement = statement.where(
            User.role == role
        )

    if is_active is not None:
        statement = statement.where(
            User.is_active == is_active
        )

    statement = statement.order_by(
        User.created_at.desc(),
        User.id,
    )

    return list(
        db.scalars(statement).all()
    )

def get_user_by_id(
    db: Session,
    user_id: UUID,
    current_user: User,
) -> User:

    statement = select(User).where(
        User.id == user_id
    )

    if current_user.role == UserRole.ADMIN:

        statement = statement.where(
            User.role != UserRole.SUPERADMIN
        )

    elif current_user.role != UserRole.SUPERADMIN:

        raise UserManagementError(
            "Permission denied."
        )

    user = db.scalar(statement)

    if user is None:
        raise UserNotFoundError("User not found.")

    return user

def deactivate_user(
    db: Session,
    user_id: UUID,
) -> User:

    user = get_managed_user(
        db,
        user_id,
    )

    user.is_active = False

    return user

def reset_user_password(
    db: Session,
    user_id: UUID,
    new_password: str,
) -> User:

    user = get_managed_user(
        db,
        user_id,
    )

    if not 12 <= len(new_password) <= 128:
        raise UserManagementError(
            "Password must contain "
            "12 to 128 characters."
        )

    user.hashed_password = hash_password(
        new_password
    )

    return user