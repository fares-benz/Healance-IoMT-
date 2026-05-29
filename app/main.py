from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
from app.routers import auth, users, iot, ai, stats, ws
from app.seed import seed_database
from app.mqtt.manager import MQTTManager
import app.mqtt.manager as mqtt_module

from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from slowapi.middleware import SlowAPIMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi import Limiter

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ── APP ──
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)

# ── DB (DEV ONLY) ──
Base.metadata.create_all(bind=engine)

# ── CORS ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── RATE LIMITER ──
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, RateLimitExceeded)
app.add_middleware(SlowAPIMiddleware)

# ── ROUTES ──
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(iot.router, prefix="/iot", tags=["iot"])
app.include_router(ai.router, prefix="/ai", tags=["ai"])
app.include_router(stats.router, prefix="/stats", tags=["stats"])
app.include_router(ws.router)


# ── STARTUP ──
@app.on_event("startup")
async def startup():
    try:
        seed_database()
    except Exception as e:
        print(f"[SEED ERROR] {e}")

    try:
        mqtt = MQTTManager()
        mqtt.start()
        mqtt_module.mqtt_manager = mqtt
        print("MQTT started successfully")
    except Exception as e:
        print(f"[MQTT ERROR] {e}")


# ── SHUTDOWN ──
@app.on_event("shutdown")
async def shutdown():
    try:
        if mqtt_module.mqtt_manager:
            mqtt_module.mqtt_manager.stop()
    except Exception as e:
        print(f"[SHUTDOWN ERROR] {e}")


# ── ROOT ──
@app.get("/")
def root():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION
    }

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # React
        "http://127.0.0.1:3000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.models.user import User  # 🔥 مهم جداً باش يتسجلو tables

from fastapi import FastAPI
from app.database import Base, engine

app = FastAPI()

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)