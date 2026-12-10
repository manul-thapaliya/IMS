import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    String,
    Text,
    DateTime,
    Numeric,
    Enum,
    Uuid,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.core.enums import PurchaseStatus


class Purchase(Base):
    __tablename__ = "purchases"

    __table_args__ = (
        CheckConstraint(
            "total_amount >= 0",
            name="ck_purchase_total"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    purchase_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )

    supplier_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
    )

    status: Mapped[PurchaseStatus] = mapped_column(
        Enum(
            PurchaseStatus,
            name="purchase_status",
            values_callable=lambda statuses: [
                status.value for status in statuses
            ],
        ),
        default=PurchaseStatus.COMPLETED,
        server_default="completed",
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    purchase_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class PurchaseItem(Base):
    __tablename__ = "purchase_items"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_purchase_item_quantity"
        ),
        CheckConstraint(
            "unit_cost >= 0",
            name="ck_purchase_item_unit_cost"
        ),
        CheckConstraint(
            "total_cost >= 0",
            name="ck_purchase_item_total"
        ),
        UniqueConstraint(
            "purchase_id",
            "inventory_id",
            name="uq_purchase_inventory"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    purchase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("purchases.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    inventory_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("inventory.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 3),
        nullable=False,
    )

    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(18, 4),
        nullable=False,
    )

    total_cost: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
    )