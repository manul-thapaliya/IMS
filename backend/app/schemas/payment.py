from uuid import UUID
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict

from app.core.enums import PaymentMethod


class PaymentAllocationCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    sale_item_id: UUID

    amount: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=2,
    )


class CustomerPaymentCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    sale_id: UUID

    payment_method: PaymentMethod

    allocations: list[PaymentAllocationCreate] = Field(
        min_length=1
    )