from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, DataError

from app.db.session import get_db

from app.models.user import User
from app.models.purchase import Purchase, PurchaseItem

from app.schemas.purchase import (
    PurchaseCreate,
    PurchaseResponse,
    PurchaseDetailResponse,
)

from app.services.purchase import create_purchase

from app.api.dependencies import (
    get_current_user,
    require_inventory_write,
)
from decimal import DecimalException

from app.services.transaction import record_purchase_payment

router = APIRouter(
    prefix="/purchases",
    tags=["Purchases"],
)


@router.post(
    "",
    response_model=PurchaseResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_purchase(
    data: PurchaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_inventory_write),
):

    items = [
        (
            item.inventory_id,
            item.quantity,
            item.unit_cost,
        )
        for item in data.items
    ]

    try:

        purchase = create_purchase(
            db=db,
            purchase_number=data.purchase_number,
            items=items,
            created_by=current_user.id,
            supplier_name=data.supplier_name,
            notes=data.notes,
        )

        record_purchase_payment(
            db=db,
            purchase_id=purchase.id,
            payment_method=data.payment_method,
            created_by=current_user.id,
        )

        response = PurchaseResponse.model_validate(
            purchase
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
            detail="Duplicate purchase number or constraint violation.",
        )

    except (DataError, DecimalException):
        db.rollback()

        raise HTTPException(
            status_code=422,
            detail="Purchase values exceed supported limits.",
        )


@router.get(
    "",
    response_model=list[PurchaseResponse],
)
def get_purchases(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    statement = select(Purchase).order_by(
        Purchase.purchase_date.desc()
    )

    return db.scalars(statement).all()


@router.get(
    "/{purchase_id}",
    response_model=PurchaseDetailResponse,
)
def get_purchase_by_id(
    purchase_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    purchase = db.get(Purchase, purchase_id)

    if purchase is None:
        raise HTTPException(
            status_code=404,
            detail="Purchase not found",
        )

    items = db.scalars(
        select(PurchaseItem).where(
            PurchaseItem.purchase_id == purchase_id
        )
    ).all()

    return PurchaseDetailResponse(
        **PurchaseResponse.model_validate(
            purchase
        ).model_dump(),
        items=items,
    )