from uuid import UUID
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from app.core.enums import UserRole, MaterialCategory


class DashboardStatistics(BaseModel):

    today_sales_amount: Decimal
    today_sales_count: int

    today_purchase_amount: Decimal
    today_purchase_count: int

    monthly_sales_amount: Decimal
    monthly_purchase_amount: Decimal

    total_materials: int
    low_stock_materials: int
    total_customers: int


class DashboardFinancials(BaseModel):

    business_balance: Decimal

    monthly_revenue: Decimal
    monthly_cogs: Decimal
    monthly_gross_profit: Decimal
    monthly_net_profit: Decimal

    monthly_operating_expenses: Decimal
    monthly_inventory_losses: Decimal

    inventory_value: Decimal
    customer_outstanding: Decimal

    net_profit_margin: Decimal


class DashboardUserStatistics(BaseModel):

    total_users: int
    active_users: int
    inactive_users: int

    admins: int
    managers: int
    viewers: int


class DashboardLowStockItem(BaseModel):

    id: UUID
    name: str
    sku: str
    category: MaterialCategory

    available_quantity: Decimal
    minimum_stock: Decimal


class DashboardRecentSale(BaseModel):

    id: UUID
    sale_number: str

    customer_name: str | None

    total_amount: Decimal
    sale_date: datetime


class DashboardRecentPurchase(BaseModel):

    id: UUID
    purchase_number: str

    supplier_name: str | None

    total_amount: Decimal
    purchase_date: datetime


class DashboardDailyActivity(BaseModel):

    date: date

    sales_amount: Decimal
    purchase_amount: Decimal


class DashboardPermissions(BaseModel):

    can_record_sale: bool
    can_record_purchase: bool
    can_manage_customers: bool
    can_adjust_inventory: bool

    can_view_financial_overview: bool
    can_manage_users: bool


class DashboardResponse(BaseModel):

    role: UserRole
    currency: str
    date: date

    statistics: DashboardStatistics

    financials: DashboardFinancials | None = None

    user_statistics: DashboardUserStatistics | None = None

    low_stock_items: list[DashboardLowStockItem]

    recent_sales: list[DashboardRecentSale]
    recent_purchases: list[DashboardRecentPurchase]

    weekly_activity: list[DashboardDailyActivity]

    permissions: DashboardPermissions