from sqlalchemy.orm import Session

from app.models.enums import OrderStatus
from app.models.order import Order
from app.models.order_status_log import OrderStatusLog
from app.services.errors import InvalidStatusTransitionError


ALLOWED_STATUS_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.CREATED: {OrderStatus.SENT_TO_1C, OrderStatus.CANCELLED},
    OrderStatus.SENT_TO_1C: {OrderStatus.CONFIRMED_1C, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED_1C: {OrderStatus.IN_PRODUCTION},
    OrderStatus.IN_PRODUCTION: {OrderStatus.READY},
    OrderStatus.READY: {OrderStatus.OUT_FOR_DELIVERY},
    OrderStatus.OUT_FOR_DELIVERY: {OrderStatus.DELIVERED},
    OrderStatus.DELIVERED: {OrderStatus.CLOSED},
    OrderStatus.CLOSED: set(),
    OrderStatus.CANCELLED: set(),
}


def validate_transition(current: OrderStatus, target: OrderStatus) -> None:
    allowed = ALLOWED_STATUS_TRANSITIONS[current]
    if target not in allowed:
        raise InvalidStatusTransitionError(f"Invalid order status transition: {current} -> {target}")


def apply_transition(
    db: Session,
    order: Order,
    target_status: OrderStatus,
    changed_by_user_id: int,
    comment: str | None = None,
) -> None:
    validate_transition(order.status, target_status)
    previous_status = order.status
    order.status = target_status
    db.add(
        OrderStatusLog(
            order_id=order.id,
            changed_by_user_id=changed_by_user_id,
            from_status=previous_status,
            to_status=target_status,
            comment=comment,
        )
    )
