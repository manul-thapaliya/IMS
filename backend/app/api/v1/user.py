from uuid import UUID
from typing import Callable

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.db.session import get_db
from app.models.user import User
from app.core.enums import UserRole

from app.api.dependencies import (
    get_current_user,
    require_user_management,
)
from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserPasswordReset,
)

from app.services.user import (
    create_user,
    get_users,
    get_user_by_id,
    update_user,
    deactivate_user,
    reset_user_password,
    UserNotFoundError,
    UserManagementError,
)


router = APIRouter(
    prefix="/users",
    tags=["Users"],
)

def execute_user_write(
    db: Session,
    operation: Callable[[], User],
) -> UserResponse:

    try:

        user = operation()

        db.flush()
        db.refresh(user)

        response = UserResponse.model_validate(
            user
        )

        db.commit()

        return response

    except UserNotFoundError as error:
        db.rollback()

        raise HTTPException(
            status_code=404,
            detail=str(error),
        )

    except UserManagementError as error:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email already exists or "
                   "user constraint violation.",
        )

    except Exception:
        db.rollback()
        raise
    
@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user_management),
):

    return execute_user_write(
        db,
        lambda: create_user(
            db=db,
            data=data,
        ),
    )
    
@router.get(
    "",
    response_model=list[UserResponse],
)
def list_users(
    role: UserRole | None = None,
    is_active: bool | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user_management),
):

    return get_users(
        db=db,
        current_user=current_user,
        role=role,
        is_active=is_active,
    )
    
@router.get(
    "/me",
    response_model=UserResponse,
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):

    return current_user

@router.get(
    "/{user_id}",
    response_model=UserResponse,
)
@router.get(
    "/{user_id}",
    response_model=UserResponse,
)
def get_single_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user_management),
):

    try:

        return get_user_by_id(
            db=db,
            user_id=user_id,
            current_user=current_user,
        )

    except UserNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error),
        )
        
@router.patch(
    "/{user_id}",
    response_model=UserResponse,
)
def edit_user(
    user_id: UUID,
    data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user_management),
):

    return execute_user_write(
        db,
        lambda: update_user(
            db=db,
            user_id=user_id,
            data=data,
        ),
    )   
    
    
@router.delete(
    "/{user_id}",
    response_model=UserResponse,
)
def delete_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_user_management),
):

    return execute_user_write(
        db,
        lambda: deactivate_user(
            db=db,
            user_id=user_id,
        ),
    )

@router.post(
    "/{user_id}/reset-password",
    response_model=UserResponse,
)
def change_user_password(
    user_id: UUID,
    data: UserPasswordReset,
    db: Session = Depends(get_db),
    current_user: User =Depends(require_user_management),
):

    return execute_user_write(
        db,
        lambda: reset_user_password(
            db=db,
            user_id=user_id,
            new_password=(
                data.new_password.get_secret_value()
            ),
        ),
    )                        
        