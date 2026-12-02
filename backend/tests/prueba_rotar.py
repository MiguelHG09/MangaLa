"""
Rotación de las contraseñas de las cuentas semilla desde el .env.
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
(o sola:  DATABASE_URL=postgresql://... PYTHONPATH=. python tests/prueba_rotar.py)
"""
import os, sys, tempfile
os.environ.setdefault("DATABASE_URL", "sqlite:///" + os.path.join(tempfile.mkdtemp(), "r.db"))
os.environ["JWT_SECRET"] = "x" * 48
os.environ["SEED_ADMIN_PASSWORD"] = "Vieja-Admin-1"; os.environ["SEED_DEMO_PASSWORD"] = "Vieja-Demo-22"
import os

os.environ.setdefault("MANGALA_SEED_FIXTURES", "1")  # obras de ejemplo anteriores como datos de prueba
from sqlmodel import SQLModel, Session, select
from app.database import engine, init_db_and_seed
from app.models import User
from app.auth import verify_password
init_db_and_seed()
os.environ["SEED_ADMIN_PASSWORD"] = "Nueva-Admin-333"; os.environ["SEED_DEMO_PASSWORD"] = "Nueva-Demo-4444"
from app.rotar_contrasenas import main; main()
with Session(engine) as s:
    a = s.exec(select(User).where(User.username == "admin")).first()
    m = s.exec(select(User).where(User.username == "marco_lector")).first()
    ok = verify_password("Nueva-Admin-333", a.password_hash) and verify_password("Nueva-Demo-4444", m.password_hash) and not verify_password("Vieja-Admin-1", a.password_hash)
    print("ok  rotación de contraseñas" if ok else "FALLO rotación"); sys.exit(0 if ok else 1)
