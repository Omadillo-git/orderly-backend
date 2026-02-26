from fastapi import FastAPI

from app.api.v1.auth import router as auth_router
from app.api.v1.deletion_requests import router as deletion_requests_router
from app.api.v1.orders import router as orders_router
from app.core import database  # noqa: F401

app = FastAPI(title="Orderly", version="1.0.0")

app.include_router(auth_router)
app.include_router(orders_router)
app.include_router(deletion_requests_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
