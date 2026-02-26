from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import OrderStatus


class OrderItemCreate(BaseModel):
    product_name: str = Field(min_length=1, max_length=255)
    quantity: Decimal = Field(gt=0)
    unit_price: Decimal = Field(ge=0)


class CreateOrderRequest(BaseModel):
    created_by_user_id: int
    client_user_id: int
    corporate_id: int | None = None
    branch_id: int | None = None
    delivery_address: str = Field(min_length=1, max_length=500)
    total_amount: Decimal = Field(ge=0)
    manager_comment: str | None = Field(default=None, max_length=1000)
    items: list[OrderItemCreate]


class UpdateOrderStatusRequest(BaseModel):
    target_status: OrderStatus
    comment: str | None = Field(default=None, max_length=1000)
