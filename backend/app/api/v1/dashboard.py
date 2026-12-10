from fastapi import APIRouter, Depends

from sqlalchemy import text

from app.db.session import SessionLocal

from app.models.user import User

from app.api.dependencies import (
    get_current_user,
)

from app.schemas.dashboard import (
    DashboardResponse,
)

from app.services.dashboard import (
    get_dashboard,
)


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
)


@router.get(
    "",
    response_model=DashboardResponse,
    response_model_exclude_none=True,
)
def dashboard_overview(
    current_user: User = Depends(get_current_user),
):

    role = current_user.role

    with SessionLocal() as db:

        db.execute(
            text(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ, READ ONLY"
            )
        )

        dashboard = get_dashboard(
            db=db,
            role=role,
        )

        return DashboardResponse.model_validate(
            dashboard
        )