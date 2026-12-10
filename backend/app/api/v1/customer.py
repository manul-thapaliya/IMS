from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.db.session import get_db
from app.models.customer import Customer
from app.models.user import User

from app.schemas.customer import (
    CustomerCreate,
    CustomerResponse,
)

from app.api.dependencies import (
    get_current_user,
    require_inventory_write,
)
from decimal import Decimal, DecimalException
from sqlalchemy import func
from sqlalchemy.exc import DataError

from app.schemas.payment import CustomerPaymentCreate
from app.schemas.transaction import TransactionResponse

from app.services.payment import record_customer_payment
from app.models.sale import Sale, SaleItem
from app.models.inventory import Inventory
from app.models.payment_allocation import PaymentAllocation

from app.core.enums import SaleStatus

from app.schemas.customer import (
    CustomerAccountItem,
    CustomerAccountResponse,
)

router = APIRouter(
    prefix="/customers",
    tags=["Customers"],
)


@router.post(
    "",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_customer(
    data: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_inventory_write),
):

    customer = Customer(
        **data.model_dump(),
        created_by=current_user.id,
    )

    try:
        db.add(customer)
        db.commit()
        db.refresh(customer)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Unable to register customer",
        )

    return customer


@router.get(
    "",
    response_model=list[CustomerResponse],
)
def get_customers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    statement = select(Customer).order_by(
        Customer.name
    )

    return db.scalars(statement).all()


@router.get(
    "/{customer_id}",
    response_model=CustomerResponse,
)
def get_customer(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    customer = db.get(Customer, customer_id)

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found",
        )

    return customer

@router.post(
    "/{customer_id}/payments",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
)
def receive_customer_payment(
    customer_id: UUID,
    data: CustomerPaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_inventory_write),
):

    allocations = {
        item.sale_item_id: item.amount
        for item in data.allocations
    }

    if len(allocations) != len(data.allocations):
        raise HTTPException(
            status_code=400,
            detail="Duplicate sale items in payment.",
        )

    try:

        transaction = record_customer_payment(
            db=db,
            customer_id=customer_id,
            sale_id=data.sale_id,
            allocations=allocations,
            payment_method=data.payment_method,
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
            detail="Payment constraint violation.",
        )

    except (DataError, DecimalException):
        db.rollback()

        raise HTTPException(
            status_code=422,
            detail="Payment amount exceeds supported limits.",
        )
        
@router.get(
    "/{customer_id}/account",
    response_model=CustomerAccountResponse,
)
def get_customer_account(
    customer_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    customer = db.get(Customer, customer_id)

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found.",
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
        .join(
            Sale,
            Sale.id == SaleItem.sale_id,
        )
        .where(
            Sale.customer_id == customer_id,
            Sale.status == SaleStatus.COMPLETED,
        )
        .group_by(PaymentAllocation.sale_item_id)
        .subquery()
    )

    statement = (
        select(
            Sale,
            SaleItem,
            Inventory.name,

            func.coalesce(
                payment_totals.c.paid_amount,
                Decimal("0"),
            ),
        )
        .join(
            SaleItem,
            SaleItem.sale_id == Sale.id,
        )
        .join(
            Inventory,
            Inventory.id == SaleItem.inventory_id,
        )
        .outerjoin(
            payment_totals,
            payment_totals.c.item_id == SaleItem.id,
        )
        .where(
            Sale.customer_id == customer_id,
            Sale.status == SaleStatus.COMPLETED,
        )
        .order_by(
            Sale.sale_date.desc(),
            SaleItem.id,
        )
    )

    rows = db.execute(statement).all()

    items = []

    total_sales = Decimal("0")
    total_paid = Decimal("0")

    for sale, item, material_name, paid in rows:

        pending = item.total_amount - paid

        items.append(
            CustomerAccountItem(
                sale_id=sale.id,
                sale_number=sale.sale_number,
                sale_date=sale.sale_date,
                sale_item_id=item.id,
                inventory_id=item.inventory_id,
                material_name=material_name,
                quantity=item.quantity,
                unit_selling_price=item.unit_selling_price,
                total_amount=item.total_amount,
                paid_amount=paid,
                pending_amount=pending,
            )
        )

        total_sales += item.total_amount
        total_paid += paid

    return CustomerAccountResponse(
        customer=CustomerResponse.model_validate(customer),
        total_sales=total_sales,
        total_paid=total_paid,
        total_pending=total_sales - total_paid,
        items=items,
    )        