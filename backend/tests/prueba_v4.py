"""
Esquema v4: 46 tablas (44 de la v4 + encuestas de capítulo), migraciones, triggers, semilla completa, imágenes y alembic check.
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
(o sola:  DATABASE_URL=postgresql://... PYTHONPATH=. python tests/prueba_v4.py)
"""
import os, sys, subprocess
from pathlib import Path
os.environ["JWT_SECRET"] = "x" * 48
os.environ["SEED_ADMIN_PASSWORD"] = "AdminSecreta-123"; os.environ["SEED_DEMO_PASSWORD"] = "DemoSecreta-456"
import os

os.environ.setdefault("MANGALA_SEED_FIXTURES", "1")  # obras de ejemplo anteriores como datos de prueba
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError
fallos = 0
def check(cond, msg):
    global fallos
    print(("ok  " if cond else "FALLO ") + msg); fallos += (not cond)

from app.main import app
from app.database import engine

with TestClient(app) as c:   # arranque real: migraciones + siembra + siembra v4 + imágenes
    tablas = set(inspect(engine).get_table_names())
    check(len(tablas - {"alembic_version"}) == 46 and "alembic_version" in tablas, f"46 tablas + alembic_version ({len(tablas)})")
    with engine.connect() as cx:
        version = cx.execute(text("select version_num from alembic_version")).scalar()
        check(version == "0008_publicacion_y_encuestas", f"migración aplicada: {version}")
        nuevas = ["phone_verifications", "subscriptions", "creator_earnings", "content_reports", "page_comments", "review_likes",
                  "curated_list_reactions", "reading_shelves", "author_follows", "digital_volumes", "volume_purchases"]
        vacias = [t for t in nuevas if cx.execute(text(f'select count(*) from "{t}"')).scalar() == 0]
        check(not vacias, f"las 11 tablas nuevas tienen datos de ejemplo {vacias or ''}")
        sin_caps = cx.execute(text("select title from works w where moderation_status='PUBLISHED' and not exists (select 1 from chapters c where c.work_id=w.id)")).fetchall()
        check(not sin_caps, f"todas las obras publicadas tienen capítulos {sin_caps or ''}")
        sin_pags = cx.execute(text("select w.title, c.chapter_number from chapters c join works w on w.id=c.work_id where w.format<>'NOVELA_LIGERA' and not exists (select 1 from chapter_pages p where p.chapter_id=c.id)")).fetchall()
        check(not sin_pags, f"todo capítulo de manga/webtoon/one-shot tiene páginas {sin_pags or ''}")
        sin_texto = cx.execute(text("select c.chapter_number from chapters c join works w on w.id=c.work_id where w.format='NOVELA_LIGERA' and length(c.novel_content_md) < 200")).fetchall()
        check(not sin_texto, "capítulos de novela con texto real")
        joven = cx.execute(text("select is_over_16 from users where username='joven_lector'")).scalar()
        adultos = cx.execute(text("select bool_and(is_over_16) from users where username in ('prueba','marco_lector')")).scalar()
        check(joven is False and adultos is True, "trigger: is_over_16 calculado por la base")
        rows = cx.execute(text("select count(*), round(sum(net_usd)::numeric, 2) from creator_earnings where source_type <> 'SALDO_INICIAL'")).fetchone()
        check(rows[0] == 10, f"libro de ganancias: {rows[0]} filas, neto ${rows[1]}")
        fp = cx.execute(text("select count(*) from chapters where fast_pass_until is not null")).scalar()
        check(fp >= 2, f"capítulos con Fast-Pass programado: {fp}")
        scores = cx.execute(text("select count(*) from tournament_enrollments where final_score > 0")).scalar()
        check(scores >= 4, f"inscripciones con puntaje 40/35/15/10: {scores}")

    def falla(sql, esperado):
        try:
            with engine.begin() as cx:
                cx.execute(text(sql))
            return False
        except DBAPIError as e:
            return esperado.lower() in str(e.orig).lower()
    check(falla("update users set birth_date='2000-01-01' where username='prueba'", "inmutable"), "trigger: fecha de nacimiento inmutable")
    check(falla("update token_ledger set tokens_delta=999", "solo inserción"), "trigger: token_ledger solo inserción (UPDATE)")
    check(falla("delete from security_audit_logs", "solo inserción"), "trigger: bitácora de seguridad solo inserción (DELETE)")
    check(falla("delete from creator_earnings", "solo inserción"), "trigger: ganancias del autor solo inserción")
    check(falla("update works set age_rating='PLUS_18' where slug='sombra-de-jade'", "ck_works_age_rating"), "restricción: +18 prohibido")
    check(falla("update tournament_votes_and_reviews set stars=7", "ck_votes_stars"), "restricción: estrellas entre 0.5 y 5.0")
    check(falla("update smart_split_contracts set primary_share_pct=80", "ck_split_total_100"), "restricción: Smart Split suma 100 %")
    check(falla("insert into tournament_votes_and_reviews (user_id, work_id, chapter_id, tournament_id, stars, review_text, has_spoilers, tip_tokens, likes_count, is_hidden_by_admin, views_at_vote, is_quarantined, created_at) "
                "select user_id, work_id, (select id from chapters where work_id=v.work_id and id<>v.chapter_id limit 1), tournament_id, 4, '', false, 0, 0, false, 0, false, now() "
                "from tournament_votes_and_reviews v where tournament_id is not null limit 1", "uq_vote_user_work_tournament"), "antifraude: 1 voto por obra por torneo")
    with engine.begin() as cx:
        ok = cx.execute(text("update users set last_login_at=now() where username='prueba' returning is_over_16")).scalar()
    check(ok is True, "actualizar usuario (login) sigue funcionando con el trigger")

    media = Path("media")
    with engine.connect() as cx:
        urls = [r[0] for r in cx.execute(text(
            "select cover_url from works union all select image_webp_url from chapter_pages union all select cover_url from digital_volumes "
            "union all select avatar_url from users where avatar_url is not null union all select banner_url from mangala_profiles where banner_url is not null "
            "union all select image_url from glossary_terms where image_url is not null"))]
    faltan = [u for u in urls if not (media / u[len('/media/'):]).exists()]
    check(not faltan, f"imágenes de ejemplo generadas: {len(urls) - len(faltan)}/{len(urls)} {faltan[:3]}")
    r = c.get("/media/" + urls[0][len('/media/'):])
    check(r.status_code == 200 and r.headers["content-type"] == "image/webp", "el backend sirve las imágenes /media")

    # La app y la web siguen funcionando con los datos nuevos
    t = c.post("/api/auth/login", json={"identifier": "prueba", "password": "DemoSecreta-456"}).json()["access_token"]
    H = {"Authorization": f"Bearer {t}"}
    nahual = next(e for e in c.get("/api/works", headers=H).json() if e["work"]["slug"] == "el-ultimo-nahual")
    det = c.get(f"/api/works/{nahual['work']['id']}", headers=H).json()
    cap4 = next(ch for ch in det["chapters"] if ch["chapter_number"] == 4)
    check(cap4["fast_pass_until"] is not None and cap4["is_unlocked"], "ficha: Fast-Pass con fecha y cap. 4 desbloqueado para @prueba")
    check(len(det["chapters"]) == 4 and det["chapters"][0]["pages_count"] == 8, "ficha: capítulos 1–3 ahora con páginas")
    tj = c.post("/api/auth/login", json={"identifier": "joven_lector", "password": "DemoSecreta-456"}).json()["access_token"]
    jov = {e["work"]["slug"] for e in c.get("/api/works", headers={"Authorization": f"Bearer {tj}"}).json()}
    check("el-ultimo-nahual" not in jov and "luz-de-lempira" in jov, "candado +16 con la cuenta joven_lector")
    check(len(c.get("/api/reader/continue", headers={"Authorization": f"Bearer {token}"}).json()) >= 2 if (token := c.post("/api/auth/login", json={"identifier": "marco_lector", "password": "DemoSecreta-456"}).json()["access_token"]) else False, "seguir leyendo de @marco_lector con 2 obras")
    novatos = c.get("/api/reader/tournament?league=NOVATOS").json()["editions"][0]["ranking"]
    check(any(r["work"]["slug"] == "luz-de-lempira" for r in novatos), "torneo Novatos incluye el One-Shot nuevo")
    check(c.get("/api/admin/dashboard", headers={"Authorization": "Bearer " + c.post("/api/auth/login", json={"identifier": "admin", "password": "AdminSecreta-123"}).json()["access_token"]}).status_code == 200, "consola SuperAdmin (SA1) responde con el esquema v4")

with engine.connect() as cx:
    antes = cx.execute(text("select count(*) from users")).scalar()
with TestClient(app):   # segundo arranque: no debe reiniciar ni duplicar
    pass
with engine.connect() as cx:
    despues = cx.execute(text("select count(*) from users")).scalar()
check(antes == despues, f"segundo arranque idempotente (usuarios {antes} → {despues})")

chk = subprocess.run([sys.executable, "-m", "alembic", "check"], capture_output=True, text=True)
check(chk.returncode == 0, "alembic check: modelos y migración sincronizados" + ("" if chk.returncode == 0 else " → " + (chk.stdout + chk.stderr)[-300:]))
print("\nFALLOS:", fallos); sys.exit(1 if fallos else 0)
