from sqlalchemy.orm import Session

from app.models.deletion_request import DeletionRequest


class DeletionRequestRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, deletion_request: DeletionRequest) -> DeletionRequest:
        self.db.add(deletion_request)
        return deletion_request

    def get_by_id(self, request_id: int) -> DeletionRequest | None:
        return self.db.query(DeletionRequest).filter(DeletionRequest.id == request_id).first()
