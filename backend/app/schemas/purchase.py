from uuid import UUID
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict

from app.core.enums import PurchaseStatus
from app.core.enums import PurchaseStatus, PaymentMethod

class PurchaseItemCreate(BaseModel):

    inventory_id: UUID

    quantity: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=3,
    )

    unit_cost: Decimal = Field(
        ge=0,
        max_digits=18,
        decimal_places=4,
    )


class PurchaseCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    purchase_number: str = Field(
        min_length=1,
        max_length=50,
    )

    supplier_name: str | None = Field(
        default=None,
        max_length=150,
    )

    notes: str | None = None

    items: list[PurchaseItemCreate] = Field(
        min_length=1
    )
    
    payment_method: PaymentMethod


class PurchaseResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purchase_number: str

    supplier_name: str | None
    total_amount: Decimal
    status: PurchaseStatus
    notes: str | None

    purchase_date: datetime
    created_by: UUID
    created_at: datetime


class PurchaseItemResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    inventory_id: UUID
    quantity: Decimal
    unit_cost: Decimal
    total_cost: Decimal


class PurchaseDetailResponse(PurchaseResponse):

    items: list[PurchaseItemResponse]