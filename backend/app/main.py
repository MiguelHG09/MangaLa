import asyncio
import hashlib
import hmac
import json
import mimetypes
import os
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, text
from sqlmodel import Session, select

from . import jobs, torneo  # noqa: F401  (torneo registra la tarea "puntajes_torneo")
from .database import engine, get_session, init_db_and_seed
from .models import User
from .routers import (
    admin_router,
    auth_router,
    payments_router,
    public_router,
    reader_router,
    reports_router,
    works_router,
)


# Momento en que arrancó ESTE proceso. El script de despliegue del Pi lo compara para confirmar que
# ya corre la versión nueva (Uvicorn --reload crea un proceso nuevo con cada cambio de código).
SERVER_STARTED_EPOCH = time.time()


def deploy_info() -> dict | None:
    """Versión publicada en el Pi según .deploy/estado.json (lo escribe scripts/autodeploy-rpi.sh)."""
    ruta = os.path.join(os.getenv("DEPLOY_TRIGGER_DIR", "/deploy"), "estado.json")
    try:
        with open(ruta, encoding="utf-8") as archivo:
            data = json.load(archivo)
    except (OSError, ValueError):
        return None
    # El detalle del error NO se publica aquí (puede contener datos internos); va al commit en GitHub.
    return {
        "result": data.get("result"),
        "live_commit": data.get("live_commit_short"),
        "live_message": data.get("live_message"),
        "main_commit": (data.get("main_commit") or "")[:7],
        "deployed_at": data.get("deployed_at"),
        "up_to_date": data.get("live_commit") == data.get("main_commit"),
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_and_seed()
    # Imágenes de ejemplo (portadas, páginas, avatares) que falten en /media; nunca pisa archivos reales.
    from .demo_media import ensure_demo_media

    creadas = ensure_demo_media()
    if creadas:
        print(f"[MangaLa] Imágenes de ejemplo generadas en /media: {creadas}", flush=True)
    # Tareas automáticas (app/jobs.py): torneos que inician, preventas vencidas, etc.
    scheduler = asyncio.create_task(jobs.scheduler_loop()) if jobs.enabled() else None
    yield
    if scheduler:
        scheduler.cancel()


app = FastAPI(
    title="MangaLa API — Esquema Relacional Normalizado 3FN (44 Tablas · PostgreSQL 16)",
    description=(
        "Backend oficial de MangaLa (FastAPI + PostgreSQL 16 en Raspberry Pi 8GB). "
        "Base de datos normalizada en 3FN (44 tablas, migraciones con Alembic) para la App Móvil Lector (Expo), "
        "el Mangala Web Studio y la Consola SuperAdmin. Se publica a Internet solo a través "
        "del Worker https://mangala.miguelhg09.workers.dev (Workers VPC + Cloudflare Tunnel)."
    ),
    version="3.1.0",
    lifespan=lifespan,
)

# Orígenes permitidos para CORS (separados por comas en CORS_ORIGINS).
# El Web Studio llama a la API desde el mismo dominio del Worker, así que CORS solo se
# necesita en desarrollo local; la App Móvil nativa (Expo Go) no usa CORS.
_ORIGENES_POR_DEFECTO = (
    "http://localhost:8443,http://localhost:5173,http://localhost:8081,"
    "https://mangala.miguelhg09.workers.dev"
)
origenes_cors = [
    origen.strip()
    for origen in os.getenv("CORS_ORIGINS", _ORIGENES_POR_DEFECTO).split(",")
    if origen.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origenes_cors,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Algunas versiones de Python no reconocen .webp y lo servirían como texto: se registra explícitamente.
mimetypes.add_type("image/webp", ".webp")

media_dir = os.path.join(os.path.dirname(__file__), "..", "media")
os.makedirs(media_dir, exist_ok=True)
app.mount("/media", StaticFiles(directory=media_dir), name="media")

app.include_router(public_router.router)
app.include_router(auth_router.router)
app.include_router(payments_router.router)
app.include_router(works_router.router)
app.include_router(reader_router.router)
app.include_router(admin_router.router)
app.include_router(reports_router.router)

ETIQUETA_SISTEMA = "0. Healthcheck, Esquema 3FN (44 Tablas) & Auto-Deploy (RPi)"


@app.get("/api/health", tags=[ETIQUETA_SISTEMA])
def healthcheck():
    """Estado del servicio. No expone credenciales ni datos de usuarios."""
    return {
        "status": "ok",
        "project": "MangaLa",
        "service": "MangaLa Backend API (FastAPI)",
        "database": "PostgreSQL 16 (Normalizada 3FN — 44 Tablas, esquema v4 con migraciones)",
        "clients": [
            "Web Studio & SuperAdmin Console (Cloudflare Workers)",
            "Mobile Reader (React Native Expo)",
        ],
        "oauth2_enabled": False,
        "server_started_at": datetime.fromtimestamp(SERVER_STARTED_EPOCH, tz=timezone.utc).isoformat(timespec="seconds"),
        "server_started_epoch": int(SERVER_STARTED_EPOCH),
        # Versión publicada (commit de main, fecha y resultado del último despliegue). null en local.
        "deploy": deploy_info(),
    }


@app.get("/api/database/schema-status", tags=[ETIQUETA_SISTEMA])
def get_database_schema_status(session: Session = Depends(get_session)):
    """Inventario en vivo de las 44 tablas 3FN y si existen las cuentas semilla (sin exponer sus datos)."""
    inspector = inspect(engine)
    table_names = sorted(inspector.get_table_names())
    table_counts = {}
    with engine.connect() as conn:
        for t_name in table_names:
            count = conn.execute(text(f'SELECT COUNT(*) FROM "{t_name}"')).scalar()
            table_counts[t_name] = count

    admin_existe = session.exec(select(User.id).where(User.username == "admin")).first() is not None
    prueba_existe = session.exec(select(User.id).where(User.username == "prueba")).first() is not None
    return {
        "normalization_level": "3FN (Tercera Forma Normal — 44 Tablas, esquema v4)",
        "total_tables_count": len(table_names),
        "tables_row_counts": table_counts,
        "superadmin_ready": admin_existe,
        "test_user_ready": prueba_existe,
    }


def _firma_github_valida(cuerpo: bytes, firma_recibida: str, secreto: str) -> bool:
    """Valida la cabecera X-Hub-Signature-256 que GitHub calcula con el secreto del webhook."""
    esperada = "sha256=" + hmac.new(secreto.encode("utf-8"), cuerpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperada, firma_recibida or "")


@app.post("/api/webhook/github", tags=[ETIQUETA_SISTEMA])
async def github_push_webhook(request: Request):
    """
    Webhook de GitHub (push a main) para el auto-despliegue en el Raspberry Pi.

    1. Rechaza cualquier petición sin una firma HMAC válida (GITHUB_WEBHOOK_SECRET).
    2. NO ejecuta git dentro del contenedor ni guarda credenciales de GitHub aquí:
       solo deja un archivo de solicitud en DEPLOY_TRIGGER_DIR (/deploy).
    3. En el Raspberry Pi, la unidad systemd `mangala-autodeploy.path` detecta ese archivo y
       ejecuta scripts/autodeploy-rpi.sh (git pull + hot-reload de Uvicorn) en el host.
    """
    secreto = os.getenv("GITHUB_WEBHOOK_SECRET", "")
    if len(secreto) < 20:
        raise HTTPException(status_code=503, detail="Webhook desactivado: falta GITHUB_WEBHOOK_SECRET en .env.")

    cuerpo = await request.body()
    if not _firma_github_valida(cuerpo, request.headers.get("X-Hub-Signature-256", ""), secreto):
        raise HTTPException(status_code=401, detail="Firma del webhook inválida.")

    evento = request.headers.get("X-GitHub-Event", "")
    if evento == "ping":
        return {"status": "pong"}
    if evento != "push":
        return {"status": "ignored", "reason": f"Evento '{evento}' no relevante."}

    try:
        datos = json.loads(cuerpo or b"{}")
    except ValueError:
        raise HTTPException(status_code=400, detail="Cuerpo JSON inválido.")
    if datos.get("ref") != "refs/heads/main":
        return {"status": "ignored", "reason": "Solo se despliegan los push a main."}

    carpeta = os.getenv("DEPLOY_TRIGGER_DIR", "/deploy")
    if not os.path.isdir(carpeta):
        return {"status": "skipped", "reason": f"No existe {carpeta} (¿volumen ./.deploy montado?)."}

    commit = str(datos.get("after", ""))[:40]
    with open(os.path.join(carpeta, "solicitud"), "w", encoding="utf-8") as archivo:
        archivo.write(f"{datetime.utcnow().isoformat()}Z {commit}\n")

    return {"status": "accepted", "commit": commit, "deploy": "El Raspberry Pi actualizará main en segundos."}
