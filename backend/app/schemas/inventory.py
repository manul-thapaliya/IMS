from uuid import UUID
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict

from app.core.enums import MaterialCategory, MaterialUnit


class InventoryCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    name: str = Field(min_length=1, max_length=150)
    sku: str = Field(min_length=1, max_length=50)

    category: MaterialCategory = MaterialCategory.OTHER
    unit: MaterialUnit

    description: str | None = None

    default_selling_price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=18,
        decimal_places=2,
    )

    minimum_stock: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=18,
        decimal_places=3,
    )


class InventoryResponse(InventoryCreate):

    model_config = ConfigDict(from_attributes=True)

    id: UUID

    available_quantity: Decimal
    average_purchase_cost: Decimal

    is_active: bool

    created_by: UUID
    created_at: datetime
    updated_at: datetime