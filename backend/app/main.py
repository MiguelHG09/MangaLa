import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import init_db_and_seed
from .routers import auth_router, payments_router, reader_router, works_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_and_seed()
    yield


app = FastAPI(
    title="MangaLa API — Web Studio (Cloudflare) & App Móvil (React Native Expo)",
    description=(
        "Backend oficial de MangaLa (FastAPI + PostgreSQL 16 en Raspberry Pi 8GB). "
        "Alimenta tanto el Mangala Web Studio (https://mangala.miguelhg09.workers.dev) "
        "como la App Móvil Lector en React Native (Expo)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Permitir peticiones desde Cloudflare Workers (Web Studio) y desde React Native / Expo Go
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

media_dir = os.path.join(os.path.dirname(__file__), "..", "media")
os.makedirs(media_dir, exist_ok=True)
app.mount("/media", StaticFiles(directory=media_dir), name="media")

app.include_router(auth_router.router)
app.include_router(payments_router.router)
app.include_router(works_router.router)
app.include_router(reader_router.router)


@app.get("/api/health", tags=["0. Healthcheck Raspberry Pi & Cloudflare"])
def healthcheck():
    return {
        "status": "ok",
        "project": "MangaLa",
        "service": "MangaLa Backend API (FastAPI)",
        "database": "PostgreSQL 16",
        "clients": ["Web Studio (Cloudflare Workers)", "Mobile Reader (React Native Expo)"],
        "oauth2_enabled": False,
    }
