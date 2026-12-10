import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Text,
    DateTime,
    Numeric,
    Enum,
    Uuid,
    ForeignKey,
    CheckConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.core.enums import AdjustmentType


class InventoryAdjustment(Base):
    __tablename__ = "inventory_adjustments"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_adjustment_quantity"
        ),
        CheckConstraint(
            "unit_cost_at_adjustment >= 0",
            name="ck_adjustment_unit_cost"
        ),
        CheckConstraint(
            "total_loss >= 0",
            name="ck_adjustment_total_loss"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    inventory_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("inventory.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    adjustment_type: Mapped[AdjustmentType] = mapped_column(
        Enum(
            AdjustmentType,
            name="adjustment_type",
            values_callable=lambda types: [
                item.value for item in types
            ],
        ),
        nullable=False,
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 3),
        nullable=False,
    )

    unit_cost_at_adjustment: Mapped[Decimal] = mapped_column(
        Numeric(18, 4),
        nullable=False,
    )

    total_loss: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
    )

    reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    adjusted_by: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    ) 