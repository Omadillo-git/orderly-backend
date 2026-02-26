from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import OrderStatus

ENUM_VALUES = lambda enum_cls: [item.value for item in enum_cls]


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("total_amount >= 0", name="ck_orders_total_amount_non_negative"),
        CheckConstraint(
            "(corporate_id IS NULL AND branch_id IS NULL) OR (corporate_id IS NOT NULL AND branch_id IS NOT NULL)",
            name="ck_orders_branch_required_for_b2b",
        ),
        CheckConstraint(
            "(status <> 'cancelled') OR (cancellation_reason IS NOT NULL)",
            name="ck_orders_cancellation_reason_required",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    created_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    client_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    corporate_id: Mapped[int | None] = mapped_column(ForeignKey("corporate_clients.id"), nullable=True)
    branch_id: Mapped[int | None] = mapped_column(ForeignKey("branches.id"), nullable=True)
    delivery_address: Mapped[str] = mapped_column(String(500), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="order_status", values_callable=ENUM_VALUES, validate_strings=True),
        nullable=False,
        default=OrderStatus.CREATED,
    )
    one_c_document_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    manager_comment: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    cancellation_reason: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
