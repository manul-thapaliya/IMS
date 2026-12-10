from uuid import UUID
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict

from app.core.enums import AdjustmentType


class AdjustmentCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    adjustment_type: AdjustmentType

    quantity: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=3,
    )

    reason: str = Field(
        min_length=1,
        max_length=1000,
    )


class AdjustmentResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    inventory_id: UUID

    adjustment_type: AdjustmentType
    quantity: Decimal

    unit_cost_at_adjustment: Decimal
    total_loss: Decimal

    reason: str
    adjusted_by: UUID
    created_at: datetime