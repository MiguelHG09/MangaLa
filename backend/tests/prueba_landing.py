"""
Landing W1 (HU-10 · HU-01.1 a HU-01.3): datos públicos sin sesión.
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
(o sola:  DATABASE_URL=postgresql://... PYTHONPATH=. python tests/prueba_landing.py)
"""
import json, os
os.environ["JWT_SECRET"] = "x" * 48
os.environ["SEED_ADMIN_PASSWORD"] = "AdminSecreta-123"; os.environ["SEED_DEMO_PASSWORD"] = "DemoSecreta-456"
from datetime import datetime, timedelta
import os

os.environ.setdefault("MANGALA_SEED_FIXTURES", "1")  # obras de ejemplo anteriores como datos de prueba
from fastapi.testclient import TestClient
from sqlalchemy import text
fallos = 0
def check(cond, msg):
    global fallos
    print(("ok  " if cond else "FALLO ") + msg); fallos += (not cond)

from app.main import app
from app.database import engine
def q(sql, **kw):
    with engine.begin() as cx:
        res = cx.execute(text(sql), kw)
        return res.fetchall() if res.returns_rows else []
def q1(sql, **kw):
    r = q(sql, **kw); return r[0][0] if r else None
PRIVADO = ("phone_sms_verified", "bank_account", "available_earnings", "password", "email", "birth_date")

with TestClient(app) as c:
    # ---------- Top del torneo ----------
    r = c.get("/api/public/tournament/top"); t = r.json()
    check(r.status_code == 200 and t["leagues"] and "server_time" in t and t["phase"]["code"], "top: público, con hora del servidor y fase del mes")
    check(r.headers.get("cache-control", "").startswith("public, max-age="), "top: respuesta con caché pública")
    texto = json.dumps(t)
    check(not any(p in texto for p in PRIVADO), "top: sin datos privados del autor")
    for liga in t["leagues"]:
        puntajes = [row["final_score"] for row in liga["top"]]
        check(len(liga["top"]) <= 5 and puntajes == sorted(puntajes, reverse=True) and [row["rank"] for row in liga["top"]] == list(range(1, len(liga["top"]) + 1)),
              f"top {liga['league']}: máximo 5, ordenado por puntaje oficial y con posición")
        check(liga["ends_at"] is not None, f"top {liga['league']}: fecha de cierre para la cuenta regresiva")
    titulos = [row["work"]["title"] for liga in t["leagues"] for row in liga["top"]]
    check("La Leyenda del Cadejo Negro" not in titulos, "top: no muestra obras en revisión")
    fila = t["leagues"][0]["top"][0]
    check({"cover_url", "is_plus16", "author"} <= set(fila["work"]) and "country_code" in fila["work"]["author"] and "retention_rate" in fila,
          "top: portada, marca +16, autor con país, estrellas y retención")
    check(c.get("/api/public/tournament/top?limit=11").status_code == 422, "top: límite máximo de 10")
    # descalificar al primero lo saca del ranking
    primero = fila["work"]["id"]; tid = t["leagues"][0]["tournament_id"]
    q("update tournament_enrollments set is_disqualified=true where tournament_id=:t and work_id=:w", t=tid, w=primero)
    t2 = c.get("/api/public/tournament/top").json()
    check(all(row["work"]["id"] != primero for liga in t2["leagues"] if liga["tournament_id"] == tid for row in liga["top"]), "top: excluye obras descalificadas")
    q("update tournament_enrollments set is_disqualified=false where tournament_id=:t and work_id=:w", t=tid, w=primero)

    # ---------- Preventas ----------
    r = c.get("/api/public/presales"); p = r.json()
    nahual = next((x for x in p["presales"] if x["work"]["title"] == "El Último Nahual"), None)
    reservadas = q1("select reserved_copies from presale_campaigns where id=:i", i=nahual["id"]) if nahual else None
    check(r.status_code == 200 and nahual and nahual["reserved_copies"] == reservadas and nahual["progress_pct"] == min(100, round(reservadas * 100 / nahual["goal_copies"])),
          f"preventas: copias en vivo ({nahual and nahual['reserved_copies']}/{nahual and nahual['goal_copies']})")
    check(not any(x in json.dumps(p) for x in PRIVADO), "preventas: sin datos privados")
    q("update presale_campaigns set closes_at=:d where id=:i", d=datetime.utcnow() - timedelta(minutes=1), i=nahual["id"])
    check(all(x["id"] != nahual["id"] for x in c.get("/api/public/presales").json()["presales"]), "preventas: una campaña vencida ya no aparece")

    # ---------- Vista previa ----------
    def obra(titulo): return q1("select id from works where title=:t", t=titulo)
    r = c.get(f"/api/public/works/{obra('Luz de Lempira')}/preview"); v = r.json()
    check(r.status_code == 200 and v["age_gate"] is False and len(v["pages"]) == 3 and v["chapter"]["number"] == 1, "vista previa: one-shot ATP → 3 páginas del cap. 1")
    check(c.get(v["pages"][0]["url"]).status_code == 200, "vista previa: las páginas se sirven desde /media")
    check(r.headers.get("cache-control", "").startswith("public"), "vista previa: con caché pública")
    v = c.get(f"/api/public/works/{obra('Crónicas de Copán')}/preview").json()
    check(len(v["paragraphs"]) == 3 and all(len(x) > 20 for x in v["paragraphs"]) and not v["pages"], "vista previa: novela → 3 párrafos")
    v = c.get(f"/api/public/works/{obra('El Último Nahual')}/preview").json()
    check(v["age_gate"] is True and not v["pages"] and not v["paragraphs"], "vista previa: obra +16 → sin contenido para anónimos")
    check(v["app_deep_link"].startswith("mangala://work/") and "descargar=1" in v["download_url"], "vista previa: enlaces para abrir o descargar la App")
    check(c.get(f"/api/public/works/{obra('La Leyenda del Cadejo Negro')}/preview").status_code == 404, "vista previa: obra en revisión → 404")
    check(c.get("/api/public/works/99999/preview").status_code == 404, "vista previa: obra inexistente → 404")

print("FALLOS:", fallos)
raise SystemExit(1 if fallos else 0)
