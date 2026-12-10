from uuid import UUID
from decimal import DecimalException

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, DataError

from app.db.session import get_db

from app.models.user import User
from app.models.transaction import Transaction

from app.core.enums import (
    UserRole,
    TransactionDirection,
    TransactionType,
)

from app.schemas.transaction import (
    TransactionCreate,
    TransactionResponse,
    BalanceResponse,
)

from app.services.transaction import (
    record_manual_transaction,
    get_transaction_balance,
)

from app.api.dependencies import (
    get_current_user,
    require_inventory_write,
)


router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"],
)


SUPERADMIN_TRANSACTION_TYPES = {
    TransactionType.OPENING_BALANCE,
    TransactionType.CAPITAL_ADDITION,
    TransactionType.OWNER_WITHDRAWAL,
}

@router.get(
    "",
    response_model=list[TransactionResponse],
)
def get_transactions(
    direction: TransactionDirection | None = None,
    transaction_type: TransactionType | None = None,
    customer_id: UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    statement = select(Transaction)

    if direction is not None:
        statement = statement.where(
            Transaction.direction == direction
        )

    if transaction_type is not None:
        statement = statement.where(
            Transaction.transaction_type == transaction_type
        )

    if customer_id is not None:
        statement = statement.where(
            Transaction.customer_id == customer_id
        )

    statement = statement.order_by(
        Transaction.transaction_date.desc(),
        Transaction.id.desc(),
    )

    return db.scalars(statement).all()

@router.post(
    "",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_inventory_write),
):

    if (
        data.transaction_type
        in SUPERADMIN_TRANSACTION_TYPES
        and current_user.role != UserRole.SUPERADMIN
    ):
        raise HTTPException(
            status_code=403,
            detail="Only superadmin can perform this transaction.",
        )

    try:

        if data.transaction_type == TransactionType.OPENING_BALANCE:

            # PostgreSQL transaction-level advisory lock.
            # Prevents concurrent opening balance entries.
            db.execute(
                select(func.pg_advisory_xact_lock(810001))
            )

            existing = db.scalar(
                select(Transaction.id)
                .where(
                    Transaction.transaction_type
                    == TransactionType.OPENING_BALANCE
                )
                .limit(1)
            )

            if existing is not None:
                raise ValueError(
                    "Opening balance has already been recorded."
                )

        transaction = record_manual_transaction(
            db=db,
            transaction_type=data.transaction_type,
            amount=data.amount,
            payment_method=data.payment_method,
            description=data.description,
            created_by=current_user.id,
        )

        response = TransactionResponse.model_validate(
            transaction
        )

        db.commit()

        return response

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Transaction constraint violation.",
        )

    except (DataError, DecimalException):
        db.rollback()

        raise HTTPException(
            status_code=422,
            detail="Transaction values exceed supported limits.",
        )
        
@router.get(
    "/balance",
    response_model=BalanceResponse,
)
def get_balance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return get_transaction_balance(db)

@router.get(
    "/{transaction_id}",
    response_model=TransactionResponse,
)
def get_transaction(
    transaction_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    transaction = db.get(
        Transaction,
        transaction_id
    )

    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found.",
        )

    return transaction        
