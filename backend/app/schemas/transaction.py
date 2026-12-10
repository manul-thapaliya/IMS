from uuid import UUID
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict

from app.core.enums import (
    TransactionDirection,
    TransactionType,
    PaymentMethod,
)


class TransactionCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    transaction_type: TransactionType

    amount: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=2,
    )

    payment_method: PaymentMethod

    description: str = Field(
        min_length=1,
        max_length=1000,
    )


class TransactionResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    transaction_number: str

    direction: TransactionDirection
    transaction_type: TransactionType

    amount: Decimal
    payment_method: PaymentMethod

    customer_id: UUID | None
    sale_id: UUID | None
    purchase_id: UUID | None

    description: str | None

    created_by: UUID
    transaction_date: datetime
    created_at: datetime


class BalanceResponse(BaseModel):

    total_incoming: Decimal
    total_outgoing: Decimal
    balance: Decimal