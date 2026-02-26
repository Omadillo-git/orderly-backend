from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.branch import Branch
from app.models.corporate_client import CorporateClient
from app.models.enums import OrderStatus
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.order_status_log import OrderStatusLog
from app.repositories.order_repository import OrderRepository
from app.repositories.user_repository import UserRepository
from app.schemas.order import CreateOrderRequest
from app.services.errors import NotFoundError, ValidationError
from app.services.order_state_machine import apply_transition


class OrderService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.order_repo = OrderRepository(db)
        self.user_repo = UserRepository(db)

    def _validate_credit_limit(self, corporate: CorporateClient, order_total: Decimal) -> None:
        if corporate.current_debt + order_total > corporate.credit_limit:
            raise ValidationError("Credit limit exceeded using cached 1C data")

    def create_order(self, payload: CreateOrderRequest) -> Order:
        creator = self.user_repo.get_by_id(payload.created_by_user_id)
        if creator is None:
            raise NotFoundError("Creator user not found")

        client = self.user_repo.get_by_id(payload.client_user_id)
        if client is None:
            raise NotFoundError("Client user not found")

        corporate: CorporateClient | None = None
        if payload.corporate_id is not None:
            if payload.branch_id is None:
                raise ValidationError("branch_id is required for B2B orders")
            corporate = (
                self.db.query(CorporateClient)
                .filter(CorporateClient.id == payload.corporate_id)
                .first()
            )
            if corporate is None:
                raise NotFoundError("Corporate client not found")
            branch = self.db.query(Branch).filter(Branch.id == payload.branch_id).first()
            if branch is None or branch.corporate_id != corporate.id:
                raise ValidationError("branch_id is invalid for the selected corporate client")
            self._validate_credit_limit(corporate, payload.total_amount)
        elif payload.branch_id is not None:
            raise ValidationError("branch_id cannot be set without corporate_id")

        order = Order(
            created_by_user_id=payload.created_by_user_id,
            client_user_id=payload.client_user_id,
            corporate_id=payload.corporate_id,
            branch_id=payload.branch_id,
            delivery_address=payload.delivery_address,
            total_amount=payload.total_amount,
            status=OrderStatus.CREATED,
            manager_comment=payload.manager_comment,
        )
        self.order_repo.create(order)
        self.db.flush()

        for item in payload.items:
            self.db.add(
                OrderItem(
                    order_id=order.id,
                    product_name=item.product_name,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                )
            )

        self.db.add(
            OrderStatusLog(
                order_id=order.id,
                changed_by_user_id=payload.created_by_user_id,
                from_status=OrderStatus.CREATED,
                to_status=OrderStatus.CREATED,
                comment="Order created",
            )
        )
        self.db.commit()
        self.db.refresh(order)
        return order

    def transition_status(
        self,
        order_id: int,
        target_status: OrderStatus,
        changed_by_user_id: int,
        comment: str | None = None,
    ) -> Order:
        order = self.order_repo.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Order not found")
        apply_transition(self.db, order, target_status, changed_by_user_id, comment)
        self.db.commit()
        self.db.refresh(order)
        return order
