from uuid import UUID
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.models.purchase import Purchase, PurchaseItem
from app.core.enums import PurchaseStatus

from app.services.inventory import (
    get_locked_inventory,
    increase_stock,
)


def create_purchase(
    db: Session,
    purchase_number: str,
    items: list[tuple[UUID, Decimal, Decimal]],
    created_by: UUID,
    supplier_name: str | None = None,
    notes: str | None = None,
):

    if not items:
        raise ValueError("Purchase cannot be empty.")

    inventory_ids = [
        item[0] for item in items
    ]

    if len(set(inventory_ids)) != len(inventory_ids):
        raise ValueError("Duplicate materials in purchase.")

    purchase = Purchase(
        purchase_number=purchase_number,
        supplier_name=supplier_name,
        total_amount=Decimal("0"),
        status=PurchaseStatus.COMPLETED,
        created_by=created_by,
        notes=notes,
    )

    db.add(purchase)
    db.flush()

    grand_total = Decimal("0")

    # Lock materials in a consistent order.
    for inventory_id, quantity, unit_cost in sorted(
        items,
        key=lambda item: item[0]
    ):

        inventory = get_locked_inventory(
            db,
            inventory_id
        )

        increase_stock(
            inventory,
            quantity,
            unit_cost
        )

        total_cost = (
            quantity * unit_cost
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        purchase_item = PurchaseItem(
            purchase_id=purchase.id,
            inventory_id=inventory.id,
            quantity=quantity,
            unit_cost=unit_cost,
            total_cost=total_cost,
        )

        db.add(purchase_item)

        grand_total += total_cost

    purchase.total_amount = grand_total

    db.flush()

    return purchase