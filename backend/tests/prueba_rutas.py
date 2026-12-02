"""
Rutas de lectura del móvil: catálogo, ficha, capítulo, reseñas, continuar leyendo, torneo y candado +16.
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
(o sola:  DATABASE_URL=postgresql://... PYTHONPATH=. python tests/prueba_rutas.py)
"""
import json, os, sys, tempfile
from datetime import date
os.environ.setdefault("DATABASE_URL", "sqlite:///" + os.path.join(tempfile.mkdtemp(), "r.db"))
os.environ["JWT_SECRET"] = "x" * 48
os.environ["SEED_ADMIN_PASSWORD"] = "AdminSecreta-123"; os.environ["SEED_DEMO_PASSWORD"] = "DemoSecreta-456"
import os

os.environ.setdefault("MANGALA_SEED_FIXTURES", "1")  # obras de ejemplo anteriores como datos de prueba
from sqlmodel import SQLModel, Session, select
from fastapi.testclient import TestClient
from app.database import engine, init_db_and_seed
from app import models
from app.auth import hash_password
init_db_and_seed()
from app.main import app
c = TestClient(app)
fallos = 0
def check(cond, msg):
    global fallos
    print(("ok  " if cond else "FALLO ") + msg); fallos += (not cond)
def token(u, p="DemoSecreta-456"):
    return c.post("/api/auth/login", json={"identifier": u, "password": p}).json()["access_token"]
H = lambda t: {"Authorization": f"Bearer {t}"}

with Session(engine) as s:
    # Lector menor de 16 para probar el candado de edad
    s.add(models.User(username="nino", email="nino@x.lat", password_hash=hash_password("DemoSecreta-456"),
                      birth_date=date(2014, 1, 1), is_over_16=False, role="READER"))
    s.commit()
    obras = s.exec(select(models.Work)).all()
    plus16 = next(w for w in obras if w.age_rating == "PLUS_16" and w.moderation_status == "PUBLISHED")
    no_pub = next((w for w in obras if w.moderation_status != "PUBLISHED"), None)
    cap4 = s.exec(select(models.Chapter).where(models.Chapter.requires_tokens == True)).first()
    cap1 = s.exec(select(models.Chapter).where(models.Chapter.work_id == cap4.work_id, models.Chapter.chapter_number == 1)).first()
    autor_cap4 = s.get(models.MangalaProfile, s.get(models.Work, cap4.work_id).author_profile_id)
    autor_user = s.get(models.User, autor_cap4.user_id).username

t_prueba, t_marco, t_nino = token("prueba"), token("marco_lector"), token("nino")
t_admin = token("admin", "AdminSecreta-123")

# Catálogo
anon = c.get("/api/works").json()
check(all(e["work"]["moderation_status"] == "PUBLISHED" for e in anon), "catálogo anónimo: solo PUBLISHED")
txt = json.dumps(anon)
check("phone_sms_verified" not in txt and "bank_account_masked" not in txt and "available_earnings_usd" not in txt, "catálogo: autor sin teléfono/banco/saldos")
check(all("pen_name" in e["author"] for e in anon if e["author"]), "catálogo: autor conserva pen_name")
todos_anon = c.get("/api/works?moderation_status=ALL").json()
check(all(e["work"]["moderation_status"] == "PUBLISHED" for e in todos_anon), "ALL anónimo: no muestra borradores ni en revisión")
if no_pub:
    todos_admin = c.get("/api/works?moderation_status=ALL", headers=H(t_admin)).json()
    check(any(e["work"]["id"] == no_pub.id for e in todos_admin), "ALL con SUPERADMIN: ve obras en revisión")
check(c.get("/api/works", headers={"Authorization": "Bearer token.viejo.malo"}).status_code == 200, "token vencido/malo no rompe el catálogo público")
nino_ids = {e["work"]["id"] for e in c.get("/api/works", headers=H(t_nino)).json()}
check(plus16.id not in nino_ids, "candado +16: menor no ve obras PLUS_16 en catálogo")
check(c.get(f"/api/works/{plus16.id}", headers=H(t_nino)).status_code == 403, "candado +16: ficha PLUS_16 -> 403 para menor")

# Ficha de obra
d = c.get(f"/api/works/{cap4.work_id}", headers=H(t_marco))
dj = d.json()
check(d.status_code == 200 and dj["chapters"], "ficha de obra 200 con capítulos")
ch4 = next(x for x in dj["chapters"] if x["id"] == cap4.id)
ch1 = next(x for x in dj["chapters"] if x["id"] == cap1.id)
check(ch1["is_free"] and ch1["is_unlocked"], "cap. 1 gratis y accesible")
check(not ch4["is_free"] and ch4["token_cost"] > 0, f"cap. {cap4.chapter_number} de estreno con costo ({ch4['token_cost']} Plumas)")
check(sum(dj["rating"]["histogram"].values()) == dj["rating"]["count"], "histograma suma = total de calificaciones")
check("phone_sms_verified" not in json.dumps(dj, default=str), "ficha: autor sin teléfono")
check(c.get("/api/works/99999").status_code == 404, "obra inexistente -> 404")
if no_pub:
    check(c.get(f"/api/works/{no_pub.id}").status_code == 404, "obra en revisión oculta a anónimos -> 404")

# Contenido de capítulo
check(c.get(f"/api/works/{cap1.work_id}/chapters/{cap1.id}").status_code == 200, "cap. gratis legible sin sesión")
check(c.get(f"/api/works/{cap4.work_id}/chapters/{cap4.id}").status_code == 401, "cap. de estreno sin sesión -> 401")
r402 = c.get(f"/api/works/{cap4.work_id}/chapters/{cap4.id}", headers=H(t_marco))
check(r402.status_code == 402 and "Plumas" in r402.json()["detail"], "cap. de estreno sin desbloquear -> 402 con mensaje")
autor_ok = c.get(f"/api/works/{cap4.work_id}/chapters/{cap4.id}", headers=H(token(autor_user)))
check(autor_ok.status_code == 200, "el autor lee su propio capítulo de estreno")
check(c.post(f"/api/payments/chapters/{cap4.id}/unlock", headers=H(t_marco)).status_code == 200, "desbloqueo con Plumas (ruta existente)")
cont = c.get(f"/api/works/{cap4.work_id}/chapters/{cap4.id}", headers=H(t_marco))
cj = cont.json()
check(cont.status_code == 200 and len(cj["pages"]) > 0 and cj["pages"][0]["image_url"].startswith("/media/"), f"cap. desbloqueado -> 200 con {len(cj['pages'])} páginas WebP")
check(all(g["min_chapter_number"] <= cap4.chapter_number for g in cj["glossary_terms"]), "glosario del capítulo sin spoilers")
check(c.get(f"/api/works/{cap4.work_id + 1000}/chapters/{cap4.id}").status_code == 404, "capítulo con obra equivocada -> 404")

# Seguir leyendo
check(c.get("/api/reader/continue").status_code == 401, "seguir leyendo sin sesión -> 401")
c.post("/api/reader/telemetry", headers=H(t_marco), json={"chapter_id": cap4.id, "last_page_read": 9, "max_page_reached": 9, "total_pages": 18, "scroll_pct": 50, "active_seconds": 30})
sl = c.get("/api/reader/continue", headers=H(t_marco)).json()
check(len(sl) >= 1 and sl[0]["chapter"]["id"] == cap4.id and sl[0]["last_page_read"] == 9 and sl[0]["progress_pct"] == 50, "seguir leyendo: última obra/capítulo/página")
check(len({x["work"]["id"] for x in sl}) == len(sl), "seguir leyendo: una entrada por obra")
check(c.get(f"/api/works/{cap4.work_id}", headers=H(t_marco)).json()["progress"]["last_page_read"] == 9, "ficha incluye progreso del lector")

# Torneo
tj = c.get("/api/reader/tournament").json()
check(tj["phase"]["code"] in ("CLASIFICATORIA", "FINALISTAS", "AUDITORIA") and len(tj["editions"]) >= 1, f"torneo: fase {tj['phase']['code']} y {len(tj['editions'])} ediciones activas")
rk = tj["editions"][0]["ranking"]
check(all(rk[i]["verified_votes"] >= rk[i+1]["verified_votes"] for i in range(len(rk)-1)) and (not rk or rk[0]["rank"] == 1), "torneo: ranking ordenado por votos verificados")
check(all(e["league"] == "NOVATOS" for e in c.get("/api/reader/tournament?league=novatos").json()["editions"]), "torneo: filtro por liga")
nino_t = c.get("/api/reader/tournament", headers=H(t_nino)).json()
check(all(r["work"]["age_rating"] != "PLUS_16" for e in nino_t["editions"] for r in e["ranking"]), "torneo: candado +16 para menores")

# Reseñas
rv = c.get(f"/api/works/{plus16.id}/reviews").json()
check("reviews" in rv and all(set(["stars", "has_spoilers", "author_username"]) <= set(x) for x in rv["reviews"]), f"reseñas: {len(rv['reviews'])} con estrellas/spoiler/autor")
check("password_hash" not in json.dumps(rv, default=str) and "email" not in json.dumps(rv["reviews"], default=str), "reseñas sin datos privados del lector")

print("\nFALLOS:", fallos); sys.exit(1 if fallos else 0)
