from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.db.session import get_db
from app.models.inventory import Inventory
from app.models.user import User
from app.core.enums import MaterialCategory

from app.schemas.inventory import (
    InventoryCreate,
    InventoryResponse,
)

from app.api.dependencies import (
    get_current_user,
    require_inventory_write,
)
from sqlalchemy.exc import DataError

from app.models.inventory_adjustment import (
    InventoryAdjustment,
)

from app.schemas.inventory_adjustment import (
    AdjustmentCreate,
    AdjustmentResponse,
)

from app.services.inventory_adjustment import (
    create_inventory_adjustment,
)


router = APIRouter(
    prefix="/inventory",
    tags=["Inventory"],
)


@router.post(
    "",
    response_model=InventoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_inventory(
    data: InventoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_inventory_write),
):

    inventory = Inventory(
        **data.model_dump(exclude={"sku"}),
        sku=data.sku.upper(),
        created_by=current_user.id,
    )

    try:
        db.add(inventory)
        db.commit()
        db.refresh(inventory)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Duplicate SKU or invalid material data",
        )

    return inventory


@router.get(
    "",
    response_model=list[InventoryResponse],
)
def get_inventory(
    category: MaterialCategory | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    statement = select(Inventory)

    if category is not None:
        statement = statement.where(
            Inventory.category == category
        )

    statement = statement.order_by(Inventory.name)

    return db.scalars(statement).all()


@router.get(
    "/{inventory_id}",
    response_model=InventoryResponse,
)
def get_inventory_by_id(
    inventory_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    inventory = db.get(Inventory, inventory_id)

    if inventory is None:
        raise HTTPException(
            status_code=404,
            detail="Material not found",
        )

    return inventory

@router.post(
    "/{inventory_id}/adjustments",
    response_model=AdjustmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_adjustment(
    inventory_id: UUID,
    data: AdjustmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_inventory_write),
):

    try:

        adjustment = create_inventory_adjustment(
            db=db,
            inventory_id=inventory_id,
            adjustment_type=data.adjustment_type,
            quantity=data.quantity,
            reason=data.reason,
            adjusted_by=current_user.id,
        )

        db.commit()
        db.refresh(adjustment)

        return adjustment

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Inventory constraint violation",
        )

    except DataError:
        db.rollback()

        raise HTTPException(
            status_code=422,
            detail="Adjustment values exceed supported limits",
        )


@router.get(
    "/{inventory_id}/adjustments",
    response_model=list[AdjustmentResponse],
)
def get_adjustments(
    inventory_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    inventory = db.get(Inventory, inventory_id)

    if inventory is None:
        raise HTTPException(
            status_code=404,
            detail="Material not found",
        )

    statement = (
        select(InventoryAdjustment)
        .where(
            InventoryAdjustment.inventory_id == inventory_id
        )
        .order_by(
            InventoryAdjustment.created_at.desc()
        )
    )

    return db.scalars(statement).all()