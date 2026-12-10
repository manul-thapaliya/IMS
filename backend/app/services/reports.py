from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

from sqlalchemy import select, func, case, and_
from sqlalchemy.orm import Session

from app.models.sale import Sale, SaleItem
from app.models.purchase import Purchase
from app.models.inventory import Inventory
from app.models.inventory_adjustment import InventoryAdjustment
from app.models.transaction import Transaction
from app.models.customer import Customer
from app.models.payment_allocation import PaymentAllocation

from app.core.enums import (
    SaleStatus,
    PurchaseStatus,
    AdjustmentType,
    TransactionDirection,
    TransactionType,
)


ZERO = Decimal("0.00")


def round_money(amount: Decimal) -> Decimal:

    return amount.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def calculate_percentage(
    amount: Decimal,
    total: Decimal,
) -> Decimal:

    if total == 0:
        return ZERO

    return round_money(
        (amount / total) * 100
    )


def get_month_range(
    year: int,
    month: int,
) -> tuple[datetime, datetime]:

    if not 1 <= month <= 12:
        raise ValueError("Invalid month.")

    timezone = ZoneInfo("Asia/Kathmandu")

    start_date = datetime(
        year,
        month,
        1,
        tzinfo=timezone,
    )

    if month == 12:

        end_date = datetime(
            year + 1,
            1,
            1,
            tzinfo=timezone,
        )

    else:

        end_date = datetime(
            year,
            month + 1,
            1,
            tzinfo=timezone,
        )

    return start_date, end_date


def sum_query(model, column, *conditions):

    return (
        select(
            func.coalesce(
                func.sum(column),
                ZERO,
            )
        )
        .select_from(model)
        .where(*conditions)
        .scalar_subquery()
    )
    
    
def get_monthly_profit_loss(
    db: Session,
    year: int,
    month: int,
) -> dict:

    start_date, end_date = get_month_range(
        year,
        month,
    )

    # 1. Total completed sales revenue

    revenue_query = sum_query(
        Sale,
        Sale.total_amount,
        Sale.status == SaleStatus.COMPLETED,
        Sale.sale_date >= start_date,
        Sale.sale_date < end_date,
    )

    # 2. Cost of goods sold

    cogs_query = (
        select(
            func.coalesce(
                func.sum(
                    SaleItem.quantity
                    * SaleItem.unit_cost_at_sale
                ),
                ZERO,
            )
        )
        .select_from(SaleItem)
        .join(
            Sale,
            Sale.id == SaleItem.sale_id,
        )
        .where(
            Sale.status == SaleStatus.COMPLETED,
            Sale.sale_date >= start_date,
            Sale.sale_date < end_date,
        )
        .scalar_subquery()
    )

    # 3. Inventory losses

    damage_query = sum_query(
        InventoryAdjustment,
        InventoryAdjustment.total_loss,
        InventoryAdjustment.adjustment_type
        == AdjustmentType.DAMAGED,
        InventoryAdjustment.created_at >= start_date,
        InventoryAdjustment.created_at < end_date,
    )

    other_loss_query = sum_query(
        InventoryAdjustment,
        InventoryAdjustment.total_loss,
        InventoryAdjustment.adjustment_type
        == AdjustmentType.OTHER,
        InventoryAdjustment.created_at >= start_date,
        InventoryAdjustment.created_at < end_date,
    )

    # 4. Operating expenses

    expense_conditions = (
        Transaction.direction == TransactionDirection.OUT,
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date < end_date,
    )

    transportation_query = sum_query(
        Transaction,
        Transaction.amount,
        *expense_conditions,
        Transaction.transaction_type
        == TransactionType.TRANSPORTATION,
    )

    labour_query = sum_query(
        Transaction,
        Transaction.amount,
        *expense_conditions,
        Transaction.transaction_type
        == TransactionType.LABOUR,
    )

    other_expense_query = sum_query(
        Transaction,
        Transaction.amount,
        *expense_conditions,
        Transaction.transaction_type
        == TransactionType.OTHER_EXPENSE,
    )

    # 5. Fetch all financial aggregates

    statement = select(
        revenue_query.label("revenue"),
        cogs_query.label("cogs"),
        damage_query.label("damaged_loss"),
        other_loss_query.label("other_loss"),
        transportation_query.label("transportation"),
        labour_query.label("labour"),
        other_expense_query.label("other_expenses"),
    )

    row = db.execute(statement).mappings().one()

    # 6. Calculate profit and loss

    revenue = round_money(row["revenue"])
    cogs = round_money(row["cogs"])

    gross_profit = revenue - cogs

    damaged_loss = round_money(row["damaged_loss"])
    other_loss = round_money(row["other_loss"])

    total_inventory_loss = damaged_loss + other_loss

    transportation = round_money(
        row["transportation"]
    )

    labour = round_money(row["labour"])

    other_expenses = round_money(
        row["other_expenses"]
    )

    total_operating_expenses = (
        transportation
        + labour
        + other_expenses
    )

    total_expenses_and_losses = (
        total_operating_expenses
        + total_inventory_loss
    )

    net_profit = (
        gross_profit
        - total_expenses_and_losses
    )

    if net_profit > 0:
        result = "profit"

    elif net_profit < 0:
        result = "loss"

    else:
        result = "break_even"

    # 7. Return the report

    return {
        "year": year,
        "month": month,
        "currency": "NPR",

        "total_revenue": revenue,
        "cost_of_goods_sold": cogs,
        "gross_profit": gross_profit,

        "inventory_losses": {
            "damaged": damaged_loss,
            "other": other_loss,
            "total": total_inventory_loss,
        },

        "operating_expenses": {
            "transportation": transportation,
            "labour": labour,
            "other": other_expenses,
            "total": total_operating_expenses,
        },

        "total_expenses_and_losses": (
            total_expenses_and_losses
        ),

        "net_profit": net_profit,

        "gross_profit_margin": calculate_percentage(
            gross_profit,
            revenue,
        ),

        "net_profit_margin": calculate_percentage(
            net_profit,
            revenue,
        ),

        "result": result,
    }
    
def get_monthly_cash_flow(
    db: Session,
    year: int,
    month: int,
) -> dict:

    start_date, end_date = get_month_range(
        year,
        month,
    )

    # Calculate money movements before this month.

    previous_incoming = sum_query(
        Transaction,
        Transaction.amount,
        Transaction.direction == TransactionDirection.IN,
        Transaction.transaction_date < start_date,
    )

    previous_outgoing = sum_query(
        Transaction,
        Transaction.amount,
        Transaction.direction == TransactionDirection.OUT,
        Transaction.transaction_date < start_date,
    )

    # Calculate this month's money movements.

    monthly_incoming = sum_query(
        Transaction,
        Transaction.amount,
        Transaction.direction == TransactionDirection.IN,
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date < end_date,
    )

    monthly_outgoing = sum_query(
        Transaction,
        Transaction.amount,
        Transaction.direction == TransactionDirection.OUT,
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date < end_date,
    )

    purchase_payments = sum_query(
        Transaction,
        Transaction.amount,
        Transaction.transaction_type
        == TransactionType.PURCHASE_PAYMENT,
        Transaction.direction == TransactionDirection.OUT,
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date < end_date,
    )

    statement = select(
        previous_incoming.label("previous_incoming"),
        previous_outgoing.label("previous_outgoing"),
        monthly_incoming.label("incoming"),
        monthly_outgoing.label("outgoing"),
        purchase_payments.label("purchase_payments"),
    )

    row = db.execute(statement).mappings().one()

    opening_balance = (
        row["previous_incoming"]
        - row["previous_outgoing"]
    )

    net_cash_flow = (
        row["incoming"]
        - row["outgoing"]
    )

    closing_balance = (
        opening_balance
        + net_cash_flow
    )

    return {
        "year": year,
        "month": month,

        "opening_balance": round_money(
            opening_balance
        ),

        "total_incoming": round_money(
            row["incoming"]
        ),

        "total_outgoing": round_money(
            row["outgoing"]
        ),

        "purchase_payments": round_money(
            row["purchase_payments"]
        ),

        "net_cash_flow": round_money(
            net_cash_flow
        ),

        "closing_balance": round_money(
            closing_balance
        ),
    }
    
def get_inventory_report(
    db: Session,
) -> dict:

    stock_value = (
        Inventory.available_quantity
        * Inventory.average_purchase_cost
    )

    low_stock_condition = and_(
        Inventory.is_active.is_(True),
        Inventory.available_quantity
        <= Inventory.minimum_stock,
    )

    statement = (
        select(
            Inventory.category,

            func.count(
                Inventory.id
            ).label("material_count"),

            func.coalesce(
                func.sum(stock_value),
                ZERO,
            ).label("inventory_value"),

            func.sum(
                case(
                    (low_stock_condition, 1),
                    else_=0,
                )
            ).label("low_stock_count"),
        )
        .group_by(Inventory.category)
        .order_by(Inventory.category)
    )

    rows = db.execute(statement).all()

    categories = []

    total_materials = 0
    total_inventory_value = ZERO
    total_low_stock = 0

    for row in rows:

        categories.append({
            "category": row.category.value,
            "material_count": row.material_count,

            "inventory_value": round_money(
                row.inventory_value
            ),

            "low_stock_count": row.low_stock_count,
        })

        total_materials += row.material_count
        total_inventory_value += row.inventory_value
        total_low_stock += row.low_stock_count

    return {
        "total_materials": total_materials,

        "total_inventory_value": round_money(
            total_inventory_value
        ),

        "low_stock_materials": total_low_stock,

        "categories": categories,
    }
    
def get_customer_dues_report(
    db: Session,
) -> dict:

    payment_totals = (
        select(
            PaymentAllocation.sale_item_id.label("item_id"),

            func.sum(
                PaymentAllocation.allocated_amount
            ).label("paid_amount"),
        )
        .group_by(
            PaymentAllocation.sale_item_id
        )
        .subquery()
    )

    paid_amount = func.coalesce(
        payment_totals.c.paid_amount,
        ZERO,
    )

    pending_amount = (
        SaleItem.total_amount - paid_amount
    )

    statement = (
        select(
            Customer.id.label("customer_id"),
            Customer.name.label("customer_name"),

            func.sum(
                SaleItem.total_amount
            ).label("total_sales"),

            func.sum(
                paid_amount
            ).label("total_paid"),

            func.sum(
                pending_amount
            ).label("total_pending"),
        )
        .select_from(Customer)
        .join(
            Sale,
            Sale.customer_id == Customer.id,
        )
        .join(
            SaleItem,
            SaleItem.sale_id == Sale.id,
        )
        .outerjoin(
            payment_totals,
            payment_totals.c.item_id == SaleItem.id,
        )
        .where(
            Sale.status == SaleStatus.COMPLETED
        )
        .group_by(
            Customer.id,
            Customer.name,
        )
        .having(
            func.sum(pending_amount) > 0
        )
        .order_by(
            func.sum(pending_amount).desc()
        )
    )

    rows = db.execute(statement).all()

    customers = []
    total_outstanding = ZERO

    for row in rows:

        customers.append({
            "customer_id": row.customer_id,
            "customer_name": row.customer_name,

            "total_sales": round_money(
                row.total_sales
            ),

            "total_paid": round_money(
                row.total_paid
            ),

            "total_pending": round_money(
                row.total_pending
            ),
        })

        total_outstanding += row.total_pending

    return {
        "customers_with_dues": len(customers),

        "total_outstanding": round_money(
            total_outstanding
        ),

        "customers": customers,
    }
    
def get_monthly_purchase_report(
    db: Session,
    year: int,
    month: int,
) -> dict:

    start_date, end_date = get_month_range(
        year,
        month,
    )

    statement = (
        select(
            func.count(
                Purchase.id
            ).label("total_purchases"),

            func.coalesce(
                func.sum(Purchase.total_amount),
                ZERO,
            ).label("total_purchase_amount"),
        )
        .where(
            Purchase.status == PurchaseStatus.COMPLETED,
            Purchase.purchase_date >= start_date,
            Purchase.purchase_date < end_date,
        )
    )

    row = db.execute(statement).one()

    total = row.total_purchase_amount
    count = row.total_purchases

    average = total / count if count else ZERO

    return {
        "year": year,
        "month": month,

        "total_purchases": count,

        "total_purchase_amount": round_money(total),

        "average_purchase_amount": round_money(
            average
        ),
    }
def get_reports_overview(
    db: Session,
    year: int,
    month: int,
) -> dict:

    return {
        "year": year,
        "month": month,
        "currency": "NPR",

        "profit_loss": get_monthly_profit_loss(
            db,
            year,
            month,
        ),

        "cash_flow": get_monthly_cash_flow(
            db,
            year,
            month,
        ),

        "purchases": get_monthly_purchase_report(
            db,
            year,
            month,
        ),

        "current_inventory": get_inventory_report(
            db,
        ),

        "current_customer_dues": get_customer_dues_report(
            db,
        ),
    }                            