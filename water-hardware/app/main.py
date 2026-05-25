from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import hardware, miniapp

app = FastAPI(
    title=settings.APP_NAME,
    description="小区自助加水机 - 小程序接口与硬件模拟端",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(hardware.router)
app.include_router(miniapp.router)


@app.get("/")
async def root():
    return {
        "service": settings.APP_NAME,
        "version": "1.0.0",
        "machine_id": settings.MACHINE_ID,
        "water_server": settings.WATER_SERVER_URL,
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
