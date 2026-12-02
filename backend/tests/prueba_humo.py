"""
Seguridad base: JWT obligatorio, sin contraseñas expuestas, webhook firmado, CORS y roles.
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
(o sola:  DATABASE_URL=postgresql://... PYTHONPATH=. python tests/prueba_humo.py)
"""
import hashlib, hmac, json, os, sys, tempfile

# 1) Sin JWT_SECRET el backend debe negarse a arrancar (en un proceso aparte).
import subprocess
os.environ.setdefault("DATABASE_URL", "sqlite:///" + os.path.join(tempfile.mkdtemp(), "humo.db"))
entorno = {k: v for k, v in os.environ.items() if k != "JWT_SECRET"}
res = subprocess.run([sys.executable, "-c", "import app.auth"], env=entorno, capture_output=True, text=True)
print(("ok  " if "JWT_SECRET no está definido" in res.stderr else "FALLO ") + "sin JWT_SECRET -> RuntimeError")

os.environ["JWT_SECRET"] = "x" * 48
os.environ["SEED_ADMIN_PASSWORD"] = "AdminSecreta-123"
os.environ["SEED_DEMO_PASSWORD"] = "DemoSecreta-456"
os.environ["GITHUB_WEBHOOK_SECRET"] = "w" * 32
carpeta = tempfile.mkdtemp(); os.environ["DEPLOY_TRIGGER_DIR"] = carpeta

import os

os.environ.setdefault("MANGALA_SEED_FIXTURES", "1")  # obras de ejemplo anteriores como datos de prueba
from sqlmodel import SQLModel, Session, select
from fastapi.testclient import TestClient
from fastapi.encoders import jsonable_encoder
from app.database import engine, init_db_and_seed
from app import models
init_db_and_seed()
from app.main import app
c = TestClient(app)

def check(cond, msg):
    print(("ok  " if cond else "FALLO ") + msg)
    if not cond: check.fallos += 1
check.fallos = 0

h = c.get("/api/health").json()
check("seed_accounts" not in h and "password" not in json.dumps(h), "health sin credenciales")
check(isinstance(h.get("server_started_epoch"), int) and h.get("deploy") is None, "health: hora de arranque y sin versión publicada (local)")
with open(os.path.join(carpeta, "estado.json"), "w", encoding="utf-8") as f:
    json.dump({"result": "rolled_back", "live_commit": "a" * 40, "live_commit_short": "aaaaaaa", "live_message": "Merge PR #9",
               "main_commit": "b" * 40, "deployed_at": "2026-11-23T21:00:00+00:00", "detail": "psycopg2 secreto interno"}, f)
d = c.get("/api/health").json()["deploy"]
check(d["live_commit"] == "aaaaaaa" and d["main_commit"] == "bbbbbbb" and d["up_to_date"] is False and d["result"] == "rolled_back",
      "health: muestra la versión publicada en el Pi (.deploy/estado.json)")
check("secreto" not in json.dumps(d), "health: no publica el detalle del error del despliegue")
s = c.get("/api/database/schema-status").json()
check("superadmin_summary" not in s and "password_hash" not in json.dumps(s) and s["superadmin_ready"], "schema-status sin datos de usuarios")

check(c.get("/api/admin/dashboard").status_code == 401, "admin sin token -> 401")
check(c.get("/api/auth/me").status_code == 401, "/me sin token -> 401")

mal = c.post("/api/auth/login", json={"identifier": "admin", "password": "admin123"})
check(mal.status_code == 401 and "admin123" not in mal.text, "contraseña vieja rechazada y sin pistas")
r_admin = c.post("/api/auth/login", json={"identifier": "admin", "password": "AdminSecreta-123"})
check(r_admin.status_code == 200 and "password_hash" not in r_admin.text, "login admin OK y sin password_hash")
r_prueba = c.post("/api/auth/login", json={"identifier": "prueba", "password": "DemoSecreta-456"})
check(r_prueba.status_code == 200, "login prueba con SEED_DEMO_PASSWORD")
r_marco = c.post("/api/auth/login", json={"identifier": "marco_lector", "password": "DemoSecreta-456"})
t_admin, t_prueba, t_marco = (r.json()["access_token"] for r in (r_admin, r_prueba, r_marco))
H = lambda t: {"Authorization": f"Bearer {t}"}

check(c.get("/api/admin/dashboard", headers=H(t_prueba)).status_code == 403, "admin con token MANGALA -> 403")
check(c.get("/api/admin/dashboard", headers=H(t_admin)).status_code == 200, "admin con token SUPERADMIN -> 200")
me = c.get("/api/auth/me", headers=H(t_prueba))
check(me.status_code == 200 and "password_hash" not in me.text, "/me OK sin password_hash")
usuarios = c.get("/api/admin/users", headers=H(t_admin))
check(usuarios.status_code == 200 and "password_hash" not in usuarios.text, "lista de usuarios SA5 sin password_hash")

with Session(engine) as ses:
    u = ses.exec(select(models.User).where(models.User.username == "prueba")).first()
    check(bool(u.password_hash) and "password_hash" not in jsonable_encoder(u), "hash guardado en BD pero excluido del JSON")
    perfil = ses.exec(select(models.MangalaProfile).where(models.MangalaProfile.user_id == u.id)).first()
    obra_propia = ses.exec(select(models.Work).where(models.Work.author_profile_id == perfil.id)).first()
    obra_ajena = ses.exec(select(models.Work).where(models.Work.author_profile_id != perfil.id)).first()

cuerpo = {"partner_pen_name": "@elena_gt", "primary_share_pct": 50, "collaborator_share_pct": 50, "hiatus_active": False}
check(c.put(f"/api/works/{obra_propia.id}/collab", json=cuerpo).status_code == 401, "collab sin token -> 401")
check(c.put(f"/api/works/{obra_ajena.id}/collab", json=cuerpo, headers=H(t_prueba)).status_code == 403, "collab en obra ajena -> 403")
check(c.put(f"/api/works/{obra_propia.id}/collab", json=cuerpo, headers=H(t_prueba)).status_code == 200, "collab en obra propia -> 200")
check(c.post(f"/api/works/{obra_propia.id}/chapters", data={"chapter_number": 9, "title": "x"}).status_code == 401, "subir capítulo sin token -> 401")
check(c.post(f"/api/works/{obra_ajena.id}/chapters", data={"chapter_number": 9, "title": "x"}, headers=H(t_marco)).status_code == 403, "subir capítulo a obra ajena -> 403")

carga = json.dumps({"ref": "refs/heads/main", "after": "abc123"}).encode()
firma = "sha256=" + hmac.new(b"w" * 32, carga, hashlib.sha256).hexdigest()
check(c.post("/api/webhook/github", content=carga, headers={"X-GitHub-Event": "push", "X-Hub-Signature-256": "sha256=malo"}).status_code == 401, "webhook con firma mala -> 401")
ok = c.post("/api/webhook/github", content=carga, headers={"X-GitHub-Event": "push", "X-Hub-Signature-256": firma, "Content-Type": "application/json"})
check(ok.status_code == 200 and ok.json()["status"] == "accepted" and os.path.exists(os.path.join(carpeta, "solicitud")), "webhook firmado -> deja .deploy/solicitud")
os.environ["GITHUB_WEBHOOK_SECRET"] = ""
check(c.post("/api/webhook/github", content=carga, headers={"X-Hub-Signature-256": firma}).status_code == 503, "webhook sin secreto configurado -> 503")

print("\nFALLOS:", check.fallos)
sys.exit(1 if check.fallos else 0)
