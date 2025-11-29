from fastapi import FastAPI
from app.core.logging_config import setup_logging
from app.routers import auth as auth_router
from app.routers import staff as staff_router
from app.routers import client as client_router

setup_logging()
app = FastAPI(title="Logistics LMS API (Hostinger-ready)")

app.include_router(auth_router.router)
app.include_router(staff_router.router)
app.include_router(client_router.router)

@app.get("/health")
def health():
    return {"status": "ok"}
