from uuid import UUID, uuid4
from decimal import Decimal

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.models.purchase import Purchase

from app.core.enums import (
    TransactionDirection,
    TransactionType,
    PaymentMethod,
    PurchaseStatus,
)


TRANSACTION_DIRECTIONS = {
    TransactionType.SALE_PAYMENT: TransactionDirection.IN,
    TransactionType.CUSTOMER_PAYMENT: TransactionDirection.IN,
    TransactionType.OPENING_BALANCE: TransactionDirection.IN,
    TransactionType.CAPITAL_ADDITION: TransactionDirection.IN,

    TransactionType.PURCHASE_PAYMENT: TransactionDirection.OUT,
    TransactionType.TRANSPORTATION: TransactionDirection.OUT,
    TransactionType.LABOUR: TransactionDirection.OUT,
    TransactionType.OTHER_EXPENSE: TransactionDirection.OUT,
    TransactionType.OWNER_WITHDRAWAL: TransactionDirection.OUT,
}


def validate_transaction_amount(amount: Decimal):

    if not amount.is_finite():
        raise ValueError("Invalid transaction amount.")

    if amount <= 0:
        raise ValueError(
            "Transaction amount must be greater than zero."
        )

    if amount >= Decimal("10000000000000000"):
        raise ValueError("Transaction amount exceeds limit.")

    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError(
            "Amount supports up to 2 decimal places."
        )


def generate_transaction_number() -> str:

    return f"TXN-{uuid4().hex}"


def record_transaction(
    db: Session,
    transaction_type: TransactionType,
    amount: Decimal,
    payment_method: PaymentMethod,
    created_by: UUID,
    customer_id: UUID | None = None,
    sale_id: UUID | None = None,
    purchase_id: UUID | None = None,
    description: str | None = None,
) -> Transaction:

    validate_transaction_amount(amount)

    if payment_method is None:
        raise ValueError("Payment method is required.")

    direction = TRANSACTION_DIRECTIONS.get(
        transaction_type
    )

    if direction is None:
        raise ValueError("Invalid transaction type.")

    # Validate references according to transaction type.

    if transaction_type in (
        TransactionType.SALE_PAYMENT,
        TransactionType.CUSTOMER_PAYMENT,
    ):

        if sale_id is None or purchase_id is not None:
            raise ValueError("Invalid sale payment reference.")

        if (
            transaction_type == TransactionType.CUSTOMER_PAYMENT
            and customer_id is None
        ):
            raise ValueError("Customer is required.")

    elif transaction_type == TransactionType.PURCHASE_PAYMENT:

        if purchase_id is None:
            raise ValueError("Purchase ID is required.")

        if sale_id is not None or customer_id is not None:
            raise ValueError("Invalid purchase payment reference.")

    elif any(
        value is not None
        for value in (sale_id, purchase_id, customer_id)
    ):

        raise ValueError("Unexpected transaction reference.")

    transaction = Transaction(
        transaction_number=generate_transaction_number(),
        direction=direction,
        transaction_type=transaction_type,
        amount=amount,
        payment_method=payment_method,
        customer_id=customer_id,
        sale_id=sale_id,
        purchase_id=purchase_id,
        description=description,
        created_by=created_by,
    )

    db.add(transaction)
    db.flush()

    return transaction

def record_purchase_payment(
    db: Session,
    purchase_id: UUID,
    payment_method: PaymentMethod,
    created_by: UUID,
) -> Transaction | None:

    purchase = db.scalar(
        select(Purchase)
        .where(Purchase.id == purchase_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if purchase is None:
        raise ValueError("Purchase not found.")

    if purchase.status != PurchaseStatus.COMPLETED:
        raise ValueError("Purchase is not completed.")

    existing_payment = db.scalar(
        select(Transaction.id)
        .where(
            Transaction.purchase_id == purchase_id,
            Transaction.transaction_type
            == TransactionType.PURCHASE_PAYMENT,
        )
        .limit(1)
    )

    if existing_payment is not None:
        raise ValueError(
            "Payment for this purchase already exists."
        )

    if purchase.total_amount == 0:
        return None

    return record_transaction(
        db=db,
        transaction_type=TransactionType.PURCHASE_PAYMENT,
        amount=purchase.total_amount,
        payment_method=payment_method,
        purchase_id=purchase.id,
        created_by=created_by,
        description=(
            f"Payment for {purchase.purchase_number}"
        ),
    )
    
MANUAL_TRANSACTION_TYPES = {
    TransactionType.TRANSPORTATION,
    TransactionType.LABOUR,
    TransactionType.OTHER_EXPENSE,
    TransactionType.OPENING_BALANCE,
    TransactionType.CAPITAL_ADDITION,
    TransactionType.OWNER_WITHDRAWAL,
}


def record_manual_transaction(
    db: Session,
    transaction_type: TransactionType,
    amount: Decimal,
    payment_method: PaymentMethod,
    description: str,
    created_by: UUID,
) -> Transaction:

    if transaction_type not in MANUAL_TRANSACTION_TYPES:
        raise ValueError(
            "This transaction type cannot be "
            "recorded manually."
        )

    if not description.strip():
        raise ValueError("Description is required.")

    return record_transaction(
        db=db,
        transaction_type=transaction_type,
        amount=amount,
        payment_method=payment_method,
        description=description.strip(),
        created_by=created_by,
    )

def get_transaction_balance(
    db: Session,
) -> dict[str, Decimal]:

    statement = (
        select(
            Transaction.direction,
            func.sum(Transaction.amount),
        )
        .group_by(Transaction.direction)
    )

    totals = dict(
        db.execute(statement).all()
    )

    total_income = totals.get(
        TransactionDirection.IN,
        Decimal("0")
    )

    total_expense = totals.get(
        TransactionDirection.OUT,
        Decimal("0")
    )

    balance = total_income - total_expense

    return {
        "total_incoming": total_income,
        "total_outgoing": total_expense,
        "balance": balance,
    }        