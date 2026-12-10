from datetime import datetime, timedelta, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import (
    select,
    func,
    cast,
    Date,
)

from sqlalchemy.orm import Session

from app.models.user import User
from app.models.customer import Customer
from app.models.inventory import Inventory
from app.models.sale import Sale
from app.models.purchase import Purchase

from app.core.enums import (
    UserRole,
    SaleStatus,
    PurchaseStatus,
)

from app.services.reports import (
    get_month_range,
    get_monthly_profit_loss,
    get_inventory_report,
    get_customer_dues_report,
)

from app.services.transaction import (
    get_transaction_balance,
)


ZERO = Decimal("0.00")

TIMEZONE = ZoneInfo("Asia/Kathmandu")


FINANCIAL_ROLES = {
    UserRole.SUPERADMIN,
    UserRole.ADMIN,
}


BUSINESS_WRITE_ROLES = {
    UserRole.SUPERADMIN,
    UserRole.ADMIN,
    UserRole.MANAGER,
}

def get_dashboard_statistics(
    db: Session,
    now: datetime,
) -> dict:

    today_start = datetime.combine(
        now.date(),
        time.min,
        tzinfo=TIMEZONE,
    )

    today_end = today_start + timedelta(days=1)

    month_start, month_end = get_month_range(
        now.year,
        now.month,
    )

    # Today's sales

    today_sales = db.execute(
        select(
            func.count(Sale.id),
            func.coalesce(
                func.sum(Sale.total_amount),
                ZERO,
            ),
        )
        .where(
            Sale.status == SaleStatus.COMPLETED,
            Sale.sale_date >= today_start,
            Sale.sale_date < today_end,
        )
    ).one()

    # Today's purchases

    today_purchases = db.execute(
        select(
            func.count(Purchase.id),
            func.coalesce(
                func.sum(Purchase.total_amount),
                ZERO,
            ),
        )
        .where(
            Purchase.status == PurchaseStatus.COMPLETED,
            Purchase.purchase_date >= today_start,
            Purchase.purchase_date < today_end,
        )
    ).one()

    # Monthly sales

    monthly_sales = db.scalar(
        select(
            func.coalesce(
                func.sum(Sale.total_amount),
                ZERO,
            )
        )
        .where(
            Sale.status == SaleStatus.COMPLETED,
            Sale.sale_date >= month_start,
            Sale.sale_date < month_end,
        )
    )

    # Monthly purchases

    monthly_purchases = db.scalar(
        select(
            func.coalesce(
                func.sum(Purchase.total_amount),
                ZERO,
            )
        )
        .where(
            Purchase.status == PurchaseStatus.COMPLETED,
            Purchase.purchase_date >= month_start,
            Purchase.purchase_date < month_end,
        )
    )

    # Total active inventory materials

    total_materials = db.scalar(
        select(func.count(Inventory.id))
        .where(
            Inventory.is_active.is_(True)
        )
    )

    # Low-stock materials

    low_stock_materials = db.scalar(
        select(func.count(Inventory.id))
        .where(
            Inventory.is_active.is_(True),
            Inventory.available_quantity
            <= Inventory.minimum_stock,
        )
    )

    # Active customers

    total_customers = db.scalar(
        select(func.count(Customer.id))
        .where(
            Customer.is_active.is_(True)
        )
    )

    return {
        "today_sales_count": today_sales[0],
        "today_sales_amount": today_sales[1],

        "today_purchase_count": today_purchases[0],
        "today_purchase_amount": today_purchases[1],

        "monthly_sales_amount": monthly_sales,
        "monthly_purchase_amount": monthly_purchases,

        "total_materials": total_materials,
        "low_stock_materials": low_stock_materials,
        "total_customers": total_customers,
    }
    
def get_dashboard_financials(
    db: Session,
    now: datetime,
) -> dict:

    profit_loss = get_monthly_profit_loss(
        db=db,
        year=now.year,
        month=now.month,
    )

    balance = get_transaction_balance(db)

    inventory = get_inventory_report(db)

    customer_dues = get_customer_dues_report(db)

    return {
        "business_balance": balance["balance"],

        "monthly_revenue": (
            profit_loss["total_revenue"]
        ),

        "monthly_cogs": (
            profit_loss["cost_of_goods_sold"]
        ),

        "monthly_gross_profit": (
            profit_loss["gross_profit"]
        ),

        "monthly_net_profit": (
            profit_loss["net_profit"]
        ),

        "monthly_operating_expenses": (
            profit_loss["operating_expenses"]["total"]
        ),

        "monthly_inventory_losses": (
            profit_loss["inventory_losses"]["total"]
        ),

        "inventory_value": (
            inventory["total_inventory_value"]
        ),

        "customer_outstanding": (
            customer_dues["total_outstanding"]
        ),

        "net_profit_margin": (
            profit_loss["net_profit_margin"]
        ),
    }
    
def get_dashboard_user_statistics(
    db: Session,
    role: UserRole,
) -> dict:

    if role not in FINANCIAL_ROLES:
        raise PermissionError("Access denied.")

    statement = select(
        User.role,
        User.is_active,
        func.count(User.id).label("count"),
    )

    # Admin must never receive superadmin statistics.

    if role == UserRole.ADMIN:

        statement = statement.where(
            User.role != UserRole.SUPERADMIN
        )

    statement = statement.group_by(
        User.role,
        User.is_active,
    )

    rows = db.execute(statement).all()

    result = {
        "total_users": 0,
        "active_users": 0,
        "inactive_users": 0,

        "admins": 0,
        "managers": 0,
        "viewers": 0,
    }

    role_fields = {
        UserRole.ADMIN: "admins",
        UserRole.MANAGER: "managers",
        UserRole.VIEWER: "viewers",
    }

    for user_role, is_active, count in rows:

        result["total_users"] += count

        if is_active:
            result["active_users"] += count

        else:
            result["inactive_users"] += count

        field = role_fields.get(user_role)

        if field is not None:
            result[field] += count

    return result

def get_dashboard_low_stock(
    db: Session,
    limit: int = 10,
) -> list[dict]:

    statement = (
        select(Inventory)
        .where(
            Inventory.is_active.is_(True),

            Inventory.available_quantity
            <= Inventory.minimum_stock,
        )
        .order_by(
            Inventory.available_quantity.asc(),
            Inventory.name.asc(),
        )
        .limit(limit)
    )

    materials = db.scalars(statement).all()

    return [
        {
            "id": item.id,
            "name": item.name,
            "sku": item.sku,
            "category": item.category,

            "available_quantity": (
                item.available_quantity
            ),

            "minimum_stock": item.minimum_stock,
        }
        for item in materials
    ]

def get_dashboard_recent_sales(
    db: Session,
    limit: int = 5,
) -> list[dict]:

    statement = (
        select(
            Sale,
            Customer.name.label("customer_name"),
        )
        .outerjoin(
            Customer,
            Customer.id == Sale.customer_id,
        )
        .where(
            Sale.status == SaleStatus.COMPLETED
        )
        .order_by(
            Sale.sale_date.desc(),
            Sale.id.desc(),
        )
        .limit(limit)
    )

    rows = db.execute(statement).all()

    return [
        {
            "id": sale.id,
            "sale_number": sale.sale_number,

            "customer_name": customer_name,

            "total_amount": sale.total_amount,
            "sale_date": sale.sale_date,
        }
        for sale, customer_name in rows
    ]
 
def get_dashboard_recent_purchases(
    db: Session,
    limit: int = 5,
) -> list[dict]:

    statement = (
        select(Purchase)
        .where(
            Purchase.status == PurchaseStatus.COMPLETED
        )
        .order_by(
            Purchase.purchase_date.desc(),
            Purchase.id.desc(),
        )
        .limit(limit)
    )

    purchases = db.scalars(statement).all()

    return [
        {
            "id": purchase.id,

            "purchase_number": (
                purchase.purchase_number
            ),

            "supplier_name": purchase.supplier_name,

            "total_amount": purchase.total_amount,

            "purchase_date": purchase.purchase_date,
        }
        for purchase in purchases
    ]
 
def get_dashboard_weekly_activity(
    db: Session,
    now: datetime,
) -> list[dict]:

    today = now.date()

    first_day = today - timedelta(days=6)

    start_date = datetime.combine(
        first_day,
        time.min,
        tzinfo=TIMEZONE,
    )

    end_date = datetime.combine(
        today + timedelta(days=1),
        time.min,
        tzinfo=TIMEZONE,
    )

    # Group sales by Nepal's local calendar date.

    sale_day = cast(
        func.timezone(
            "Asia/Kathmandu",
            Sale.sale_date,
        ),
        Date,
    )

    sales_statement = (
        select(
            sale_day.label("day"),
            func.sum(Sale.total_amount),
        )
        .where(
            Sale.status == SaleStatus.COMPLETED,
            Sale.sale_date >= start_date,
            Sale.sale_date < end_date,
        )
        .group_by(sale_day)
    )

    sales_by_day = dict(
        db.execute(sales_statement).all()
    )

    # Group purchases by local calendar date.

    purchase_day = cast(
        func.timezone(
            "Asia/Kathmandu",
            Purchase.purchase_date,
        ),
        Date,
    )

    purchases_statement = (
        select(
            purchase_day.label("day"),
            func.sum(Purchase.total_amount),
        )
        .where(
            Purchase.status == PurchaseStatus.COMPLETED,
            Purchase.purchase_date >= start_date,
            Purchase.purchase_date < end_date,
        )
        .group_by(purchase_day)
    )

    purchases_by_day = dict(
        db.execute(purchases_statement).all()
    )

    # Include days with no sales or purchases.

    activity = []

    for offset in range(7):

        day = first_day + timedelta(days=offset)

        activity.append({
            "date": day,

            "sales_amount": sales_by_day.get(
                day,
                ZERO,
            ),

            "purchase_amount": purchases_by_day.get(
                day,
                ZERO,
            ),
        })

    return activity

def get_dashboard_permissions(
    role: UserRole,
) -> dict:

    can_write = role in BUSINESS_WRITE_ROLES

    can_manage_users = role in {
        UserRole.SUPERADMIN,
        UserRole.ADMIN,
    }

    return {
        "can_record_sale": can_write,
        "can_record_purchase": can_write,
        "can_manage_customers": can_write,
        "can_adjust_inventory": can_write,

        "can_view_financial_overview": (
            role in FINANCIAL_ROLES
        ),

        "can_manage_users": can_manage_users,
    }
    
def get_dashboard(
    db: Session,
    role: UserRole,
) -> dict:

    now = datetime.now(TIMEZONE)

    dashboard = {
        "role": role,
        "currency": "NPR",
        "date": now.date(),

        "statistics": get_dashboard_statistics(
            db,
            now,
        ),

        "low_stock_items": get_dashboard_low_stock(
            db
        ),

        "recent_sales": get_dashboard_recent_sales(
            db
        ),

        "recent_purchases": (
            get_dashboard_recent_purchases(db)
        ),

        "weekly_activity": (
            get_dashboard_weekly_activity(db, now)
        ),

        "permissions": (
            get_dashboard_permissions(role)
        ),
    }

    # Only superadmin and admin receive financials.

    if role in FINANCIAL_ROLES:

        dashboard["financials"] = (
            get_dashboard_financials(db, now)
        )

        dashboard["user_statistics"] = (
            get_dashboard_user_statistics(
                db,
                role,
            )
        )

    return dashboard     
                    