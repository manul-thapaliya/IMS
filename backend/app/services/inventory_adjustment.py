from uuid import UUID
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.core.enums import AdjustmentType
from app.models.inventory_adjustment import InventoryAdjustment

from app.services.inventory import (
    get_locked_inventory,
    decrease_stock,
)


def create_inventory_adjustment(
    db: Session,
    inventory_id: UUID,
    adjustment_type: AdjustmentType,
    quantity: Decimal,
    reason: str,
    adjusted_by: UUID,
):

    if not reason.strip():
        raise ValueError("Adjustment reason is required.")

    inventory = get_locked_inventory(
        db,
        inventory_id
    )

    unit_cost = inventory.average_purchase_cost

    decrease_stock(
        inventory,
        quantity
    )

    total_loss = (
        quantity * unit_cost
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    adjustment = InventoryAdjustment(
        inventory_id=inventory_id,
        adjustment_type=adjustment_type,
        quantity=quantity,
        unit_cost_at_adjustment=unit_cost,
        total_loss=total_loss,
        reason=reason.strip(),
        adjusted_by=adjusted_by,
    )

    db.add(adjustment)
    db.flush()

    return adjustment