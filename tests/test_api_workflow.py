from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.models.deletion_request import DeletionRequest
from app.models.order import Order


def register_user(
    client: TestClient,
    full_name: str,
    phone: str,
    password: str,
    role: str,
) -> dict:
    response = client.post(
        "/auth/register",
        json={
            "full_name": full_name,
            "phone": phone,
            "password": password,
            "role": role,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def login_user(client: TestClient, phone: str, password: str) -> dict:
    response = client.post("/auth/login", json={"phone": phone, "password": password})
    assert response.status_code == 200, response.text
    return response.json()


def test_auth_register_login_refresh(client: TestClient) -> None:
    register_user(client, "Owner", "+70000010101", "ownerpass123", "owner")
    tokens = login_user(client, "+70000010101", "ownerpass123")

    refresh_response = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh_response.status_code == 200
    assert "access_token" in refresh_response.json()


def test_order_create_and_state_machine(client: TestClient) -> None:
    owner = register_user(client, "Owner", "+70000010102", "ownerpass123", "owner")
    login = login_user(client, "+70000010102", "ownerpass123")
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    customer = register_user(client, "Client", "+70000010103", "clientpass123", "client")

    create_order_response = client.post(
        "/orders",
        headers=headers,
        json={
            "created_by_user_id": owner["id"],
            "client_user_id": customer["id"],
            "corporate_id": None,
            "branch_id": None,
            "delivery_address": "Test address",
            "total_amount": 100,
            "items": [{"product_name": "Item", "quantity": 1, "unit_price": 100}],
        },
    )
    assert create_order_response.status_code == 200, create_order_response.text
    order_id = create_order_response.json()["order_id"]

    valid_transition = client.post(
        f"/orders/{order_id}/status",
        headers=headers,
        json={"target_status": "sent_to_1c"},
    )
    assert valid_transition.status_code == 200, valid_transition.text
    assert valid_transition.json()["status"] == "sent_to_1c"

    invalid_transition = client.post(
        f"/orders/{order_id}/status",
        headers=headers,
        json={"target_status": "ready"},
    )
    assert invalid_transition.status_code == 400
    assert "Invalid order status transition" in invalid_transition.json()["detail"]


def test_deletion_request_approval_deletes_order(client: TestClient) -> None:
    owner = register_user(client, "Owner", "+70000010104", "ownerpass123", "owner")
    login = login_user(client, "+70000010104", "ownerpass123")
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    customer = register_user(client, "Client", "+70000010105", "clientpass123", "client")

    order_response = client.post(
        "/orders",
        headers=headers,
        json={
            "created_by_user_id": owner["id"],
            "client_user_id": customer["id"],
            "corporate_id": None,
            "branch_id": None,
            "delivery_address": "Delete me",
            "total_amount": 50,
            "items": [{"product_name": "Item", "quantity": 1, "unit_price": 50}],
        },
    )
    assert order_response.status_code == 200, order_response.text
    order_id = order_response.json()["order_id"]

    deletion_request_response = client.post(
        "/deletion-requests",
        headers=headers,
        json={"order_id": order_id, "reason": "cleanup"},
    )
    assert deletion_request_response.status_code == 200, deletion_request_response.text
    deletion_request_id = deletion_request_response.json()["request_id"]

    approve_response = client.post(
        f"/deletion-requests/{deletion_request_id}/approve",
        headers=headers,
        json={"owner_comment": "approved"},
    )
    assert approve_response.status_code == 200, approve_response.text

    db = SessionLocal()
    try:
        assert db.query(Order).filter(Order.id == order_id).first() is None
        assert (
            db.query(DeletionRequest).filter(DeletionRequest.id == deletion_request_id).first() is None
        )
    finally:
        db.close()
