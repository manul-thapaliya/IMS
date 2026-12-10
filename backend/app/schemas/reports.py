from uuid import UUID
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.core.enums import MaterialCategory


# Inventory losses


class InventoryLossResponse(BaseModel):

    damaged: Decimal
    other: Decimal
    total: Decimal


# Operating expenses


class OperatingExpenseResponse(BaseModel):

    transportation: Decimal
    labour: Decimal
    other: Decimal
    total: Decimal


# Profit and loss


class ProfitLossResponse(BaseModel):

    year: int
    month: int
    currency: str

    total_revenue: Decimal
    cost_of_goods_sold: Decimal
    gross_profit: Decimal

    inventory_losses: InventoryLossResponse
    operating_expenses: OperatingExpenseResponse

    total_expenses_and_losses: Decimal

    net_profit: Decimal

    gross_profit_margin: Decimal
    net_profit_margin: Decimal

    result: Literal["profit", "loss", "break_even"]


# Cash flow


class CashFlowResponse(BaseModel):

    year: int
    month: int

    opening_balance: Decimal

    total_incoming: Decimal
    total_outgoing: Decimal

    purchase_payments: Decimal

    net_cash_flow: Decimal
    closing_balance: Decimal


# Purchase report


class PurchaseReportResponse(BaseModel):

    year: int
    month: int

    total_purchases: int
    total_purchase_amount: Decimal
    average_purchase_amount: Decimal


# Inventory report


class InventoryCategoryResponse(BaseModel):

    category: MaterialCategory

    material_count: int
    inventory_value: Decimal
    low_stock_count: int


class InventoryReportResponse(BaseModel):

    total_materials: int
    total_inventory_value: Decimal
    low_stock_materials: int

    categories: list[InventoryCategoryResponse]


# Customer dues report


class CustomerDueResponse(BaseModel):

    customer_id: UUID
    customer_name: str

    total_sales: Decimal
    total_paid: Decimal
    total_pending: Decimal


class CustomerDuesReportResponse(BaseModel):

    customers_with_dues: int
    total_outstanding: Decimal

    customers: list[CustomerDueResponse]


# Combined reports overview


class ReportsOverviewResponse(BaseModel):

    year: int
    month: int
    currency: str

    profit_loss: ProfitLossResponse
    cash_flow: CashFlowResponse
    purchases: PurchaseReportResponse

    current_inventory: InventoryReportResponse

    current_customer_dues: CustomerDuesReportResponse