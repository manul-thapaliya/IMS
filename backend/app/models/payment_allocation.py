import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Uuid,
    Numeric,
    ForeignKey,
    DateTime,
    CheckConstraint,
    UniqueConstraint,
    func,
)

from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PaymentAllocation(Base):
    __tablename__ = "payment_allocations"

    __table_args__ = (
        CheckConstraint(
            "allocated_amount > 0",
            name="ck_allocated_amount"
        ),
        UniqueConstraint(
            "transaction_id",
            "sale_item_id",
            name="uq_transaction_sale_item"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    transaction_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("transactions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    sale_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("sale_items.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    allocated_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )