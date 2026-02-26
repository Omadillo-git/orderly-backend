from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import OrderStatus

ENUM_VALUES = lambda enum_cls: [item.value for item in enum_cls]


class OrderStatusLog(Base):
    __tablename__ = "order_status_logs"
    __table_args__ = (
        CheckConstraint(
            "("
            "(from_status = 'created' AND to_status IN ('created','sent_to_1c','cancelled')) OR "
            "(from_status = 'sent_to_1c' AND to_status IN ('confirmed_1c','cancelled')) OR "
            "(from_status = 'confirmed_1c' AND to_status IN ('in_production')) OR "
            "(from_status = 'in_production' AND to_status IN ('ready')) OR "
            "(from_status = 'ready' AND to_status IN ('out_for_delivery')) OR "
            "(from_status = 'out_for_delivery' AND to_status IN ('delivered')) OR "
            "(from_status = 'delivered' AND to_status IN ('closed'))"
            ")",
            name="ck_order_status_logs_allowed_transitions",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    changed_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    from_status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="order_status", values_callable=ENUM_VALUES, validate_strings=True),
        nullable=False,
    )
    to_status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="order_status", values_callable=ENUM_VALUES, validate_strings=True),
        nullable=False,
    )
    comment: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
