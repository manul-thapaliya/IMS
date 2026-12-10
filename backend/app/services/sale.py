from uuid import UUID
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.models.sale import Sale, SaleItem
from app.models.customer import Customer
from app.core.enums import SaleStatus

from app.services.inventory import (
    get_locked_inventory,
    validate_quantity,
    decrease_stock,
)


@dataclass
class SaleResult:
    sale: Sale
    items: list[SaleItem]
    paid_amount: Decimal
    pending_amount: Decimal
    gross_profit: Decimal


def validate_money(amount: Decimal):

    if not amount.is_finite():
        raise ValueError("Invalid monetary amount.")

    if amount < 0 or amount >= Decimal("10000000000000000"):
        raise ValueError("Monetary amount out of range.")

    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError(
            "Money supports up to 2 decimal places."
        )


def create_sale(
    db: Session,
    sale_number: str,
    items: list[tuple[UUID, Decimal, Decimal]],
    paid_amount: Decimal,
    created_by: UUID,
    customer_id: UUID | None = None,
    notes: str | None = None,
) -> SaleResult:

    # 1. Validate sale number
    sale_number = sale_number.strip()

    if not sale_number or len(sale_number) > 50:
        raise ValueError("Invalid sale number.")

    # 2. Validate sale items
    if not items:
        raise ValueError("Sale cannot be empty.")

    inventory_ids = [
        item[0] for item in items
    ]

    if len(set(inventory_ids)) != len(inventory_ids):
        raise ValueError("Duplicate materials in sale.")

    # 3. Validate payment amount
    validate_money(paid_amount)

    # 4. Validate customer
    if customer_id is not None:

        customer = db.get(Customer, customer_id)

        if customer is None:
            raise ValueError("Customer not found.")

        if not customer.is_active:
            raise ValueError("Customer is inactive.")

    # 5. Validate quantities and selling prices
    for inventory_id, quantity, unit_price in items:

        if (
            not quantity.is_finite()
            or quantity >= Decimal("1000000000000000")
        ):
            raise ValueError("Invalid quantity.")

        validate_quantity(quantity)
        validate_money(unit_price)

    # 6. Lock inventory rows in consistent order
    locked_inventory = {}

    for inventory_id in sorted(inventory_ids):

        inventory = get_locked_inventory(
            db,
            inventory_id
        )

        if not inventory.is_active:
            raise ValueError(
                f"{inventory.name} is inactive."
            )

        locked_inventory[inventory_id] = inventory

    # 7. Verify stock and calculate totals
    grand_total = Decimal("0")
    total_purchase_cost = Decimal("0")

    prepared_items = []

    for inventory_id, quantity, unit_price in items:

        inventory = locked_inventory[inventory_id]

        if quantity > inventory.available_quantity:
            raise ValueError(
                f"Insufficient stock for {inventory.name}. "
                f"Available: {inventory.available_quantity}"
            )

        unit_cost = inventory.average_purchase_cost

        total_amount = (
            quantity * unit_price
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        validate_money(total_amount)

        purchase_cost = quantity * unit_cost

        grand_total += total_amount
        total_purchase_cost += purchase_cost

        prepared_items.append(
            (
                inventory,
                quantity,
                unit_price,
                unit_cost,
                total_amount,
            )
        )

    validate_money(grand_total)

    # 8. Validate payment against sale total
    if paid_amount > grand_total:
        raise ValueError(
            "Paid amount cannot exceed sale total."
        )

    pending_amount = grand_total - paid_amount

    if pending_amount > 0 and customer_id is None:
        raise ValueError(
            "Customer is required for credit or partial payment."
        )

    # 9. Create sale record
    sale = Sale(
        sale_number=sale_number,
        customer_id=customer_id,
        total_amount=grand_total,
        status=SaleStatus.COMPLETED,
        notes=notes,
        created_by=created_by,
    )

    db.add(sale)
    db.flush()

    # 10. Create sale items and deduct inventory
    sale_items = []

    for (
        inventory,
        quantity,
        unit_price,
        unit_cost,
        total_amount,
    ) in prepared_items:

        sale_item = SaleItem(
            sale_id=sale.id,
            inventory_id=inventory.id,
            quantity=quantity,
            unit_selling_price=unit_price,
            unit_cost_at_sale=unit_cost,
            total_amount=total_amount,
        )

        decrease_stock(
            inventory,
            quantity
        )

        db.add(sale_item)
        sale_items.append(sale_item)

    # 11. Calculate gross profit
    gross_profit = (
        grand_total - total_purchase_cost
    ).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

    db.flush()

    # 12. Return the sale result
    return SaleResult(
        sale=sale,
        items=sale_items,
        paid_amount=paid_amount,
        pending_amount=pending_amount,
        gross_profit=gross_profit,
    )