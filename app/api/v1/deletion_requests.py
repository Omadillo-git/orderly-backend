from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.deletion import ApproveDeletionRequestPayload, CreateDeletionRequestPayload
from app.services.deletion_service import DeletionService
from app.services.errors import AuthorizationError, NotFoundError, ValidationError

router = APIRouter(prefix="/deletion-requests", tags=["deletion_requests"])


@router.post("")
def create_deletion_request(
    payload: CreateDeletionRequestPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    try:
        request = DeletionService(db).create_request(
            order_id=payload.order_id,
            requested_by_user_id=current_user.id,
            reason=payload.reason,
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"request_id": request.id, "status": request.status.value}


@router.post("/{request_id}/approve")
def approve_deletion_request(
    request_id: int,
    payload: ApproveDeletionRequestPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    try:
        DeletionService(db).approve_and_delete(
            request_id=request_id,
            owner_user_id=current_user.id,
            owner_role=current_user.role,
            owner_comment=payload.owner_comment,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return {"request_id": request_id, "status": "approved_and_deleted"}
