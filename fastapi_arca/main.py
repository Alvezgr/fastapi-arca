from fastapi import FastAPI
from fastapi_arca.config import get_settings
from fastapi_arca.routers import receipts

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="Async API for ARCA (formerly AFIP) integration",
    version="0.1.0",
)

app.include_router(receipts.router)


@app.get("/")
async def root():
    return {"message": "Welcome to FastAPI ARCA Service", "docs": "/docs"}


@app.get("/health")
async def health():
    return {"status": "ok"}
