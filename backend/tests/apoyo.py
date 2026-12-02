"""
Ayudas compartidas para las pruebas del backend (úsalas en cada prueba_*.py nueva).

    from tests.apoyo import ADMIN_PASSWORD, auth, check, cliente, login, q, q1, terminar

    with cliente() as c:
        A = auth(login(c, "admin", ADMIN_PASSWORD))
        r = c.get("/api/admin/kyc", headers=A)
        check(r.status_code == 200, "SA5: la cola KYC responde")
    terminar()

Cada suite corre en una base PostgreSQL nueva (tests/run_all.sh), con la semilla completa.
"""
import os

os.environ.setdefault("JWT_SECRET", "x" * 48)
os.environ.setdefault("SEED_ADMIN_PASSWORD", "AdminSecreta-123")
os.environ.setdefault("SEED_DEMO_PASSWORD", "DemoSecreta-456")
os.environ.setdefault("OTP_DELIVERY", "demo")
# Las tareas automáticas no corren solas en las pruebas: se llaman a mano con /api/admin/jobs/run.
os.environ.setdefault("MANGALA_JOBS", "off")
# Datos de prueba: las obras de ejemplo anteriores (no el catálogo nuevo de app/ejemplos.py).
os.environ.setdefault("MANGALA_SEED_FIXTURES", "1")

from datetime import date, datetime, timedelta  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402

ADMIN_PASSWORD = os.environ["SEED_ADMIN_PASSWORD"]
DEMO_PASSWORD = os.environ["SEED_DEMO_PASSWORD"]
_fallos = 0


def check(cond, msg: str) -> None:
    """Imprime 'ok' o 'FALLO' y cuenta los fallos (run_all.sh cuenta las líneas 'ok')."""
    global _fallos
    print(("ok  " if cond else "FALLO ") + msg)
    _fallos += (not cond)


def terminar() -> None:
    print("FALLOS:", _fallos)
    raise SystemExit(1 if _fallos else 0)


def cliente() -> TestClient:
    return TestClient(app)


def q(sql: str, **kw):
    """Consulta SQL directa (para preparar datos o comprobar lo que quedó en la base)."""
    with engine.begin() as cx:
        res = cx.execute(text(sql), kw)
        return res.fetchall() if res.returns_rows else []


def q1(sql: str, **kw):
    rows = q(sql, **kw)
    return rows[0][0] if rows else None


def rechaza_bd(sql: str) -> bool:
    """True si PostgreSQL rechaza la sentencia por una regla (CHECK, UNIQUE, FK)."""
    try:
        q(sql)
        return False
    except IntegrityError:
        return True


def auth(token: str) -> dict:
    return {"Authorization": "Bearer " + token}


def login(c: TestClient, user: str, password: str = DEMO_PASSWORD) -> str:
    r = c.post("/api/auth/login", json={"identifier": user, "password": password})
    assert r.status_code == 200, f"login de {user}: {r.status_code} {r.text}"
    return r.json()["access_token"]


def years_ago(n: int) -> date:
    t = date.today()
    return date(t.year - n, t.month, min(t.day, 28))


def utc_iso(days: float = 0) -> str:
    return (datetime.utcnow() + timedelta(days=days)).replace(microsecond=0).isoformat()
