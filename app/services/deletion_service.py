from datetime import datetime

from sqlalchemy.orm import Session

from app.models.deletion_request import DeletionRequest
from app.models.delivery_assignment import DeliveryAssignment
from app.models.enums import DeletionRequestStatus, UserRole
from app.models.order_item import OrderItem
from app.models.order_revision import OrderRevision
from app.models.order_status_log import OrderStatusLog
from app.models.payment import Payment
from app.models.refund import Refund
from app.repositories.deletion_request_repository import DeletionRequestRepository
from app.repositories.order_repository import OrderRepository
from app.services.errors import NotFoundError, ValidationError
from app.services.rbac import ensure_role


class DeletionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.order_repo = OrderRepository(db)
        self.request_repo = DeletionRequestRepository(db)

    def create_request(self, order_id: int, requested_by_user_id: int, reason: str) -> DeletionRequest:
        order = self.order_repo.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Order not found")

        request = DeletionRequest(
            order_id=order_id,
            requested_by_user_id=requested_by_user_id,
            reason=reason,
            status=DeletionRequestStatus.PENDING,
        )
        self.request_repo.create(request)
        self.db.commit()
        self.db.refresh(request)
        return request

    def approve_and_delete(
        self,
        request_id: int,
        owner_user_id: int,
        owner_role: UserRole,
        owner_comment: str | None = None,
    ) -> None:
        ensure_role(owner_role, {UserRole.OWNER})
        request = self.request_repo.get_by_id(request_id)
        if request is None:
            raise NotFoundError("Deletion request not found")
        if request.status != DeletionRequestStatus.PENDING:
            raise ValidationError("Deletion request already processed")

        order = self.order_repo.get_by_id(request.order_id)
        if order is None:
            raise NotFoundError("Order not found")
        if order.one_c_document_id is not None:
            raise ValidationError("Unsafe deletion: order already sent to 1C")

        request.status = DeletionRequestStatus.APPROVED
        request.approved_by_user_id = owner_user_id
        request.owner_comment = owner_comment
        request.approved_at = datetime.utcnow()
        self.db.flush()

        # Remove dependent rows first to satisfy FK constraints before physical order delete.
        self.db.query(OrderStatusLog).filter(OrderStatusLog.order_id == order.id).delete(synchronize_session=False)
        self.db.query(OrderItem).filter(OrderItem.order_id == order.id).delete(synchronize_session=False)
        self.db.query(Payment).filter(Payment.order_id == order.id).delete(synchronize_session=False)
        self.db.query(Refund).filter(Refund.order_id == order.id).delete(synchronize_session=False)
        self.db.query(OrderRevision).filter(OrderRevision.order_id == order.id).delete(synchronize_session=False)
        self.db.query(DeliveryAssignment).filter(DeliveryAssignment.order_id == order.id).delete(
            synchronize_session=False
        )
        self.db.query(DeletionRequest).filter(DeletionRequest.order_id == order.id).delete(synchronize_session=False)

        self.order_repo.delete(order)
        self.db.commit()
