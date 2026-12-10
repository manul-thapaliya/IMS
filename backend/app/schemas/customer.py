from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal

class CustomerCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    name: str = Field(
        min_length=1,
        max_length=150,
    )

    phone: str = Field(
        min_length=1,
        max_length=20,
    )

    address: str | None = Field(
        default=None,
        max_length=255,
    )

    notes: str | None = None


class CustomerResponse(CustomerCreate):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: UUID
    is_active: bool
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    
class CustomerAccountItem(BaseModel):

    sale_id: UUID
    sale_number: str
    sale_date: datetime

    sale_item_id: UUID
    inventory_id: UUID
    material_name: str

    quantity: Decimal
    unit_selling_price: Decimal

    total_amount: Decimal
    paid_amount: Decimal
    pending_amount: Decimal


class CustomerAccountResponse(BaseModel):

    customer: CustomerResponse

    total_sales: Decimal
    total_paid: Decimal
    total_pending: Decimal

    items: list[CustomerAccountItem]    