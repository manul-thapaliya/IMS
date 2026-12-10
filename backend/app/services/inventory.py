from uuid import UUID
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.inventory import Inventory


def get_locked_inventory(
    db: Session,
    inventory_id: UUID
) -> Inventory:

    statement = (
        select(Inventory)
        .where(Inventory.id == inventory_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    inventory = db.scalar(statement)

    if inventory is None:
        raise ValueError("Material not found.")

    return inventory


def validate_quantity(quantity: Decimal):

    if not quantity.is_finite() or quantity <= 0:
        raise ValueError(
            "Quantity must be greater than zero."
        )

    if quantity != quantity.quantize(Decimal("0.001")):
        raise ValueError(
            "Quantity supports up to 3 decimal places."
        )


def increase_stock(
    inventory: Inventory,
    quantity: Decimal,
    unit_cost: Decimal
):

    validate_quantity(quantity)

    if not unit_cost.is_finite() or unit_cost < 0:
        raise ValueError("Invalid purchase cost.")

    if not inventory.is_active:
        raise ValueError("Material is inactive.")

    if unit_cost != unit_cost.quantize(Decimal("0.0001")):
        raise ValueError(
            "Unit cost supports up to 4 decimal places."
        )

    old_quantity = inventory.available_quantity
    old_cost = inventory.average_purchase_cost

    new_quantity = old_quantity + quantity

    total_value = (
        old_quantity * old_cost
        + quantity * unit_cost
    )

    new_average_cost = (
        total_value / new_quantity
    ).quantize(
        Decimal("0.0001"),
        rounding=ROUND_HALF_UP
    )

    inventory.available_quantity = new_quantity
    inventory.average_purchase_cost = new_average_cost

    return inventory


def decrease_stock(
    inventory: Inventory,
    quantity: Decimal
):

    validate_quantity(quantity)

    if quantity > inventory.available_quantity:
        raise ValueError("Insufficient stock.")

    inventory.available_quantity -= quantity

    return inventory