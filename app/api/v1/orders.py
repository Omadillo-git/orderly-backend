from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.enums import OrderStatus, UserRole
from app.models.user import User
from app.schemas.order import CreateOrderRequest, UpdateOrderStatusRequest
from app.services.errors import AuthorizationError, InvalidStatusTransitionError, NotFoundError, ValidationError
from app.services.order_service import OrderService
from app.services.rbac import ensure_role

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("")
def create_order(
    payload: CreateOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    try:
        ensure_role(
            current_user.role,
            {
                UserRole.OWNER,
                UserRole.SALES_MANAGER,
                UserRole.OPERATOR,
                UserRole.CLIENT,
                UserRole.CORPORATE_OWNER,
                UserRole.BRANCH_ADMIN,
            },
        )
        order = OrderService(db).create_order(payload)
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    return {"order_id": order.id, "status": order.status.value}


@router.post("/{order_id}/status")
def update_status(
    order_id: int,
    payload: UpdateOrderStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    try:
        ensure_role(
            current_user.role,
            {UserRole.OWNER, UserRole.SALES_MANAGER, UserRole.OPERATOR, UserRole.COURIER},
        )
        order = OrderService(db).transition_status(
            order_id=order_id,
            target_status=OrderStatus(payload.target_status),
            changed_by_user_id=current_user.id,
            comment=payload.comment,
        )
    except InvalidStatusTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    return {"order_id": order.id, "status": order.status.value}
