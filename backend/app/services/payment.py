from uuid import UUID
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.models.payment_allocation import PaymentAllocation

from app.core.enums import (
    TransactionType,
    PaymentMethod,
)

from app.services.sale import SaleResult
from app.services.transaction import record_transaction
from sqlalchemy import select, func

from app.models.sale import Sale, SaleItem
from app.core.enums import SaleStatus

from app.services.transaction import (
    validate_transaction_amount,
)


def record_initial_sale_payment(
    db: Session,
    result: SaleResult,
    payment_method: PaymentMethod | None,
    created_by: UUID,
) -> Transaction | None:

    if result.paid_amount == 0:
        return None

    if payment_method is None:
        raise ValueError("Payment method is required.")

    transaction = record_transaction(
        db=db,
        transaction_type=TransactionType.SALE_PAYMENT,
        amount=result.paid_amount,
        payment_method=payment_method,
        customer_id=result.sale.customer_id,
        sale_id=result.sale.id,
        created_by=created_by,
        description=(
            f"Payment for {result.sale.sale_number}"
        ),
    )

    remaining = result.paid_amount

    for item in result.items:

        if remaining <= 0:
            break

        allocated = min(
            remaining,
            item.total_amount
        )

        if allocated > 0:

            allocation = PaymentAllocation(
                transaction_id=transaction.id,
                sale_item_id=item.id,
                allocated_amount=allocated,
            )

            db.add(allocation)
            remaining -= allocated

    if remaining != Decimal("0"):
        raise ValueError("Payment allocation failed.")

    db.flush()

    return transaction

def record_customer_payment(
    db: Session,
    customer_id: UUID,
    sale_id: UUID,
    allocations: dict[UUID, Decimal],
    payment_method: PaymentMethod,
    created_by: UUID,
) -> Transaction:

    if not allocations:
        raise ValueError("Payment allocations are required.")

    # 1. Lock the sale to prevent concurrent overpayments.

    sale = db.scalar(
        select(Sale)
        .where(Sale.id == sale_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if sale is None:
        raise ValueError("Sale not found.")

    if sale.customer_id != customer_id:
        raise ValueError(
            "Sale does not belong to this customer."
        )

    if sale.status != SaleStatus.COMPLETED:
        raise ValueError("Sale is not completed.")

    # 2. Fetch all sale items.

    sale_items = db.scalars(
        select(SaleItem)
        .where(SaleItem.sale_id == sale_id)
    ).all()

    items = {
        item.id: item
        for item in sale_items
    }

    # 3. Calculate existing payments per item.

    statement = (
        select(
            PaymentAllocation.sale_item_id,
            func.sum(
                PaymentAllocation.allocated_amount
            ),
        )
        .where(
            PaymentAllocation.sale_item_id.in_(
                list(items.keys())
            )
        )
        .group_by(
            PaymentAllocation.sale_item_id
        )
    )

    existing_payments = dict(
        db.execute(statement).all()
    )

    # 4. Validate the requested allocations.

    total_payment = Decimal("0")

    for item_id, amount in allocations.items():

        validate_transaction_amount(amount)

        if item_id not in items:
            raise ValueError(
                "Sale item does not belong to this sale."
            )

        item = items[item_id]

        already_paid = existing_payments.get(
            item_id,
            Decimal("0")
        )

        pending = item.total_amount - already_paid

        if amount > pending:
            raise ValueError(
                f"Payment exceeds pending amount "
                f"for sale item {item_id}."
            )

        total_payment += amount

    # 5. Record incoming money.

    transaction = record_transaction(
        db=db,
        transaction_type=TransactionType.CUSTOMER_PAYMENT,
        amount=total_payment,
        payment_method=payment_method,
        customer_id=customer_id,
        sale_id=sale_id,
        created_by=created_by,
        description=(
            f"Due payment for {sale.sale_number}"
        ),
    )

    # 6. Allocate payment to the selected items.

    for item_id, amount in allocations.items():

        allocation = PaymentAllocation(
            transaction_id=transaction.id,
            sale_item_id=item_id,
            allocated_amount=amount,
        )

        db.add(allocation)

    db.flush()

    return transaction