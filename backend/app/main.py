import os
import subprocess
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


@app.get("/api/health", tags=["0. Healthcheck & Auto-Deploy Webhook (RPi)"])
def healthcheck():
    return {
        "status": "ok",
        "project": "MangaLa",
        "service": "MangaLa Backend API (FastAPI)",
        "database": "PostgreSQL 16",
        "clients": ["Web Studio (Cloudflare Workers)", "Mobile Reader (React Native Expo)"],
        "oauth2_enabled": False,
    }


@app.post("/api/webhook/github", tags=["0. Healthcheck & Auto-Deploy Webhook (RPi)"])
def github_push_webhook():
    """
    Recibe el evento push de GitHub al instante en que alguien hace commit a main.
    Actualiza /repo con git reset --hard origin/main y Uvicorn (--reload) recarga
    los cambios de Python en <0.5 segundos sin reconstruir el contenedor Docker.
    """
    if not os.path.isdir("/repo/.git"):
        return {"status": "skipped", "reason": "No /repo/.git mounted"}

    subprocess.run(
        ["git", "-C", "/repo", "config", "--global", "--add", "safe.directory", "/repo"],
        check=False,
    )
    subprocess.run(
        ["git", "-C", "/repo", "config", "credential.helper", "store"],
        check=False,
    )
    fetch_res = subprocess.run(
        ["git", "-C", "/repo", "fetch", "origin", "main"],
        capture_output=True,
        text=True,
    )
    reset_res = subprocess.run(
        ["git", "-C", "/repo", "reset", "--hard", "origin/main"],
        capture_output=True,
        text=True,
    )
    return {
        "status": "updated_live",
        "fetch_code": fetch_res.returncode,
        "head": reset_res.stdout.strip(),
        "hot_reload": "Uvicorn recarga automáticamente en <0.5s",
    }
