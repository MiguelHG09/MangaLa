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
    title="MangaLa API — Lector Móvil & Mangala Web Studio",
    description=(
        "Backend oficial de MangaLa (FastAPI + PostgreSQL). "
        "Incluye Autenticación Nativa sin OAuth2, Billetera de Tokens, "
        "Pre-orden Física en Balam Escrow, Subida WebP con bloqueo PDF + SHA-256 "
        "y Telemetría Proof-of-Read."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://localhost:3000,https://mangala.miguelhg09.workers.dev",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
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
        "service": "MangaLa Backend API",
        "database": "PostgreSQL",
        "oauth2_enabled": False,
    }
