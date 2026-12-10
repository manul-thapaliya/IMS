from uuid import UUID
from decimal import Decimal, DecimalException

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
from app.models.sale import Sale, SaleItem
from app.models.payment_allocation import PaymentAllocation

from app.schemas.sale import (
    SaleCreate,
    SaleHeaderResponse,
    SaleResponse,
    SaleItemResponse,
    SaleDetailResponse,
)

from app.services.sale import create_sale
from app.services.payment import record_initial_sale_payment

from app.api.dependencies import (
    get_current_user,
    require_inventory_write,
)


router = APIRouter(
    prefix="/sales",
    tags=["Sales"],
)

def build_sale_response(
    sale: Sale,
    paid_amount: Decimal,
) -> SaleResponse:

    pending_amount = sale.total_amount - paid_amount

    if pending_amount == 0:
        payment_status = "paid"

    elif paid_amount == 0:
        payment_status = "unpaid"

    else:
        payment_status = "partial"

    return SaleResponse(
        **SaleHeaderResponse.model_validate(
            sale
        ).model_dump(),

        paid_amount=paid_amount,
        pending_amount=pending_amount,
        payment_status=payment_status,
    )
    
@router.post(
    "",
    response_model=SaleResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_sale(
    data: SaleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_inventory_write),
):

    items = [
        (
            item.inventory_id,
            item.quantity,
            item.unit_selling_price,
        )
        for item in data.items
    ]

    try:

        result = create_sale(
            db=db,
            sale_number=data.sale_number,
            items=items,
            paid_amount=data.paid_amount,
            customer_id=data.customer_id,
            created_by=current_user.id,
            notes=data.notes,
        )

        record_initial_sale_payment(
            db=db,
            result=result,
            payment_method=data.payment_method,
            created_by=current_user.id,
        )

        response = build_sale_response(
            result.sale,
            result.paid_amount,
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
            detail="Duplicate sale number or constraint violation",
        )

    except (DataError, DecimalException):
        db.rollback()

        raise HTTPException(
            status_code=422,
            detail="Sale values exceed supported limits",
        )
        
@router.get(
    "",
    response_model=list[SaleResponse],
)
def get_sales(
    customer_id: UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    payment_totals = (
        select(
            SaleItem.sale_id.label("sale_id"),

            func.sum(
                PaymentAllocation.allocated_amount
            ).label("paid_amount"),
        )
        .join(
            PaymentAllocation,
            PaymentAllocation.sale_item_id == SaleItem.id,
        )
        .group_by(SaleItem.sale_id)
        .subquery()
    )

    statement = (
        select(
            Sale,
            func.coalesce(
                payment_totals.c.paid_amount,
                Decimal("0")
            ),
        )
        .outerjoin(
            payment_totals,
            payment_totals.c.sale_id == Sale.id,
        )
        .order_by(Sale.sale_date.desc())
    )

    if customer_id is not None:
        statement = statement.where(
            Sale.customer_id == customer_id
        )

    rows = db.execute(statement).all()

    return [
        build_sale_response(sale, paid_amount)
        for sale, paid_amount in rows
    ]

@router.get(
    "/{sale_id}",
    response_model=SaleDetailResponse,
)
def get_sale(
    sale_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    sale = db.get(Sale, sale_id)

    if sale is None:
        raise HTTPException(
            status_code=404,
            detail="Sale not found",
        )

    payment_totals = (
        select(
            PaymentAllocation.sale_item_id.label("item_id"),

            func.sum(
                PaymentAllocation.allocated_amount
            ).label("paid_amount"),
        )
        .join(
            SaleItem,
            SaleItem.id == PaymentAllocation.sale_item_id,
        )
        .where(SaleItem.sale_id == sale_id)
        .group_by(PaymentAllocation.sale_item_id)
        .subquery()
    )

    statement = (
        select(
            SaleItem,

            func.coalesce(
                payment_totals.c.paid_amount,
                Decimal("0")
            ),
        )
        .outerjoin(
            payment_totals,
            payment_totals.c.item_id == SaleItem.id,
        )
        .where(SaleItem.sale_id == sale_id)
        .order_by(SaleItem.id)
    )

    rows = db.execute(statement).all()

    items = []
    total_paid = Decimal("0")

    for item, paid in rows:

        items.append(
            SaleItemResponse(
                id=item.id,
                inventory_id=item.inventory_id,
                quantity=item.quantity,
                unit_selling_price=item.unit_selling_price,
                total_amount=item.total_amount,
                paid_amount=paid,
                pending_amount=item.total_amount - paid,
            )
        )

        total_paid += paid

    response = build_sale_response(
        sale,
        total_paid
    )

    return SaleDetailResponse(
        **response.model_dump(),
        items=items,
    )            