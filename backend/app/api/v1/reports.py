from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Query,
)

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db, SessionLocal

from app.models.user import User

from app.api.dependencies import get_current_user

from app.schemas.reports import (
    ProfitLossResponse,
    CashFlowResponse,
    PurchaseReportResponse,
    InventoryReportResponse,
    CustomerDuesReportResponse,
    ReportsOverviewResponse,
)

from app.services.reports import (
    get_monthly_profit_loss,
    get_monthly_cash_flow,
    get_monthly_purchase_report,
    get_inventory_report,
    get_customer_dues_report,
    get_reports_overview,
)


router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
)


ReportYear = Annotated[
    int,
    Query(ge=1900, le=9998)
]

ReportMonth = Annotated[
    int,
    Query(ge=1, le=12)
]

@router.get(
    "/profit-loss",
    response_model=ProfitLossResponse,
)
def profit_loss_report(
    year: ReportYear,
    month: ReportMonth,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return get_monthly_profit_loss(
        db=db,
        year=year,
        month=month,
    )
@router.get(
    "/cash-flow",
    response_model=CashFlowResponse,
)
def cash_flow_report(
    year: ReportYear,
    month: ReportMonth,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return get_monthly_cash_flow(
        db=db,
        year=year,
        month=month,
    )

@router.get(
    "/purchases",
    response_model=PurchaseReportResponse,
)
def purchase_report(
    year: ReportYear,
    month: ReportMonth,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return get_monthly_purchase_report(
        db=db,
        year=year,
        month=month,
    )
    
@router.get(
    "/inventory",
    response_model=InventoryReportResponse,
)
def inventory_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return get_inventory_report(db)


@router.get(
    "/customer-dues",
    response_model=CustomerDuesReportResponse,
)
def customer_dues_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return get_customer_dues_report(db)


@router.get(
    "/overview",
    response_model=ReportsOverviewResponse,
)
def reports_overview(
    year: ReportYear,
    month: ReportMonth,
    current_user: User = Depends(get_current_user),
):

    with SessionLocal() as db:

        db.execute(
            text(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ, READ ONLY"
            )
        )

        report = get_reports_overview(
            db=db,
            year=year,
            month=month,
        )

        return ReportsOverviewResponse.model_validate(
            report
        )            