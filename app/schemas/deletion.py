from pydantic import BaseModel, Field


class CreateDeletionRequestPayload(BaseModel):
    order_id: int
    reason: str = Field(min_length=3, max_length=500)


class ApproveDeletionRequestPayload(BaseModel):
    owner_comment: str | None = Field(default=None, max_length=1000)
