from enum import Enum


class UserRole(str, Enum):
    OWNER = "owner"
    SALES_MANAGER = "sales_manager"
    OPERATOR = "operator"
    COURIER = "courier"
    CORPORATE_OWNER = "corporate_owner"
    BRANCH_ADMIN = "branch_admin"
    CLIENT = "client"


class OrderStatus(str, Enum):
    CREATED = "created"
    SENT_TO_1C = "sent_to_1c"
    CONFIRMED_1C = "confirmed_1c"
    IN_PRODUCTION = "in_production"
    READY = "ready"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class DeliveryStatus(str, Enum):
    ASSIGNED = "assigned"
    PICKED_UP = "picked_up"
    DELIVERED = "delivered"
    FAILED = "failed"


class DeletionRequestStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
