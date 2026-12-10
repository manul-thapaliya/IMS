from uuid import UUID
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict

from app.core.enums import SaleStatus, PaymentMethod


class SaleItemCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    inventory_id: UUID

    quantity: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=3,
    )

    unit_selling_price: Decimal = Field(
        ge=0,
        max_digits=18,
        decimal_places=2,
    )


class SaleCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    sale_number: str = Field(
        min_length=1,
        max_length=50,
    )

    customer_id: UUID | None = None

    paid_amount: Decimal = Field(
        ge=0,
        max_digits=18,
        decimal_places=2,
    )

    payment_method: PaymentMethod | None = None

    notes: str | None = None

    items: list[SaleItemCreate] = Field(
        min_length=1
    )


class SaleItemResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    inventory_id: UUID
    quantity: Decimal
    unit_selling_price: Decimal
    total_amount: Decimal
    paid_amount: Decimal
    pending_amount: Decimal


class SaleHeaderResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sale_number: str
    customer_id: UUID | None
    total_amount: Decimal
    status: SaleStatus
    notes: str | None
    sale_date: datetime
    created_by: UUID
    created_at: datetime


class SaleResponse(SaleHeaderResponse):

    paid_amount: Decimal
    pending_amount: Decimal
    payment_status: str


class SaleDetailResponse(SaleResponse):

    items: list[SaleItemResponse]