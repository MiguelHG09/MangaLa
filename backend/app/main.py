import os
import subprocess
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, text
from sqlmodel import Session, select

from .database import engine, get_session, init_db_and_seed
from .models import User
from .routers import (
    admin_router,
    auth_router,
    payments_router,
    reader_router,
    works_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_and_seed()
    yield


app = FastAPI(
    title="MangaLa API — Esquema Relacional Normalizado 3FN (33 Tablas · PostgreSQL 16)",
    description=(
        "Backend oficial de MangaLa (FastAPI + PostgreSQL 16 en Raspberry Pi 8GB). "
        "Base de datos normalizada en 3FN (33 tablas) para App Móvil Lector (Expo), "
        "Mangala Web Studio y Consola SuperAdmin. Cuentas semilla listas: "
        "SuperAdmin ('admin' / 'admin123') y Mangala/Lector ('prueba' / 'prueba123')."
    ),
    version="3.0.0",
    lifespan=lifespan,
)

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
app.include_router(admin_router.router)


@app.get("/api/health", tags=["0. Healthcheck, Esquema 3FN (33 Tablas) & Auto-Deploy (RPi)"])
def healthcheck():
    return {
        "status": "ok",
        "project": "MangaLa",
        "service": "MangaLa Backend API (FastAPI)",
        "database": "PostgreSQL 16 (Normalizada 3FN — 33 Tablas)",
        "clients": [
            "Web Studio & SuperAdmin Console (Cloudflare Workers)",
            "Mobile Reader (React Native Expo)",
        ],
        "seed_accounts": {
            "superadmin": {
                "username": "admin",
                "email": "admin@mangala.lat",
                "password": "admin123",
                "landing_view": "SA1 (Dashboard de Ingresos)",
            },
            "test_user": {
                "username": "prueba",
                "email": "prueba@mangala.lat",
                "password": "prueba123",
                "landing_view": "W3 / M2",
            },
        },
        "oauth2_enabled": False,
    }


@app.get("/api/database/schema-status", tags=["0. Healthcheck, Esquema 3FN (33 Tablas) & Auto-Deploy (RPi)"])
def get_database_schema_status(session: Session = Depends(get_session)):
    """Devuelve el inventario en vivo de las 33 tablas normalizadas (3FN) en PostgreSQL 16 y las cuentas 'admin' y 'prueba'."""
    inspector = inspect(engine)
    table_names = sorted(inspector.get_table_names())
    table_counts = {}
    with engine.connect() as conn:
        for t_name in table_names:
            count = conn.execute(text(f'SELECT COUNT(*) FROM "{t_name}"')).scalar()
            table_counts[t_name] = count

    admin_user = session.exec(select(User).where(User.username == "admin")).first()
    prueba_user = session.exec(select(User).where(User.username == "prueba")).first()
    return {
        "normalization_level": "3FN (Tercera Forma Normal — 33 Tablas)",
        "total_tables_count": len(table_names),
        "tables_row_counts": table_counts,
        "superadmin_ready": admin_user is not None,
        "superadmin_summary": admin_user,
        "test_user_ready": prueba_user is not None,
        "test_user_summary": prueba_user,
    }


@app.post("/api/webhook/github", tags=["0. Healthcheck, Esquema 3FN (33 Tablas) & Auto-Deploy (RPi)"])
def github_push_webhook():
    """
    Recibe el evento push de GitHub al instante en que alguien hace commit a main.
    Actualiza /repo con git reset --hard origin/main, reinicia el esquema 3FN si hubo
    cambios de tablas y Uvicorn (--reload) recarga en <0.5 segundos.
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
