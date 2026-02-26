from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import DeletionRequestStatus

ENUM_VALUES = lambda enum_cls: [item.value for item in enum_cls]


class DeletionRequest(Base):
    __tablename__ = "deletion_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False)
    requested_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    status: Mapped[DeletionRequestStatus] = mapped_column(
        Enum(
            DeletionRequestStatus,
            name="deletion_request_status",
            values_callable=ENUM_VALUES,
            validate_strings=True,
        ),
        nullable=False,
        default=DeletionRequestStatus.PENDING,
    )
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    owner_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
