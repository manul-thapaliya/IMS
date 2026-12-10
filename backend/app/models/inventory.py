import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    String,
    Text,
    Boolean,
    DateTime,
    Enum,
    Numeric,
    ForeignKey,
    CheckConstraint,
    Uuid,
    func,
    true,
)

from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.core.enums import MaterialCategory, MaterialUnit


class Inventory(Base):
    __tablename__ = "inventory"

    __table_args__ = (
        CheckConstraint(
            "available_quantity >= 0",
            name="ck_inventory_quantity"
        ),
        CheckConstraint(
            "average_purchase_cost >= 0",
            name="ck_inventory_purchase_cost"
        ),
        CheckConstraint(
            "default_selling_price >= 0",
            name="ck_inventory_selling_price"
        ),
        CheckConstraint(
            "minimum_stock >= 0",
            name="ck_inventory_minimum_stock"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True,
    )

    sku: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )

    category: Mapped[MaterialCategory] = mapped_column(
        Enum(
            MaterialCategory,
            name="material_category",
            values_callable=lambda categories: [
                category.value for category in categories
            ],
        ),
        default=MaterialCategory.OTHER,
        server_default="other",
        nullable=False,
        index=True,
    )

    unit: Mapped[MaterialUnit] = mapped_column(
        Enum(
            MaterialUnit,
            name="material_unit",
            values_callable=lambda units: [
                unit.value for unit in units
            ],
        ),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    available_quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 3),
        default=Decimal("0"),
        server_default="0",
        nullable=False,
    )

    average_purchase_cost: Mapped[Decimal] = mapped_column(
        Numeric(18, 4),
        default=Decimal("0"),
        server_default="0",
        nullable=False,
    )

    default_selling_price: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2),
        nullable=True,
    )

    minimum_stock: Mapped[Decimal] = mapped_column(
        Numeric(18, 3),
        default=Decimal("0"),
        server_default="0",
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=true(),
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

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )