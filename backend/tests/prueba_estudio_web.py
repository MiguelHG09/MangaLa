"""
Mangala Web Studio (Hugo): lo que el backend necesitaba para cerrar las pantallas web.
- HU-12/13 (W4): validaciones de la ficha de obra, slug único, categorías públicas en /api/auth/options.
- HU-21 (W4): torneos donde la obra se puede inscribir (GET /api/works/{id}/tournaments).
- HU-24 (W3): destacar reseñas; HU-25 (W3): embudo de retención con la telemetría real.
- HU-26 (W7): glosario editable, crear/terminar el contrato Smart Split y fecha de regreso del Hiatus.
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
"""
import time
from datetime import date

from sqlmodel import Session

from tests.apoyo import ADMIN_PASSWORD, auth, check, cliente, login, q, q1, terminar

from app.database import engine
from app.models import Tag, User

TS = int(time.time())

with cliente() as c:
    A = auth(login(c, "admin", ADMIN_PASSWORD))
    P = auth(login(c, "prueba"))          # autor de El Último Nahual
    C = auth(login(c, "carlos_hn"))
    M = auth(login(c, "marco_lector"))
    nahual = q1("select id from works where slug='el-ultimo-nahual'")
    pen_prueba = q1("select m.pen_name from mangala_profiles m join users u on u.id=m.user_id where u.username='prueba'")
    pen_carlos = q1("select m.pen_name from mangala_profiles m join users u on u.id=m.user_id where u.username='carlos_hn'")

    # ======================= HU-13: opciones públicas =======================
    opciones = c.get("/api/auth/options").json()
    slugs = [cat["slug"] for cat in opciones.get("categories", [])]
    check(len(slugs) >= 1 and "fantasia-mesoamericana" in slugs, "opciones: trae las categorías activas")
    q("update categories set is_active=false where slug='terror-folclorico'")
    check("terror-folclorico" not in [x["slug"] for x in c.get("/api/auth/options").json()["categories"]],
          "opciones: una categoría desactivada no aparece")

    # ======================= HU-12/13: crear obra =======================
    base = {"title": f"Obra de prueba {TS}", "synopsis": "Una historia lo bastante larga para la ficha.",
            "format": "MANGA_COMIC", "reading_dir": "RTL", "age_rating": "PLUS_13",
            "category_slug": "fantasia-mesoamericana", "tags": ["#Nahual", "LeyendaNueva"], "submit_to_review": True}

    def crear(**cambios):
        return c.post("/api/works", headers=P, json={**base, **cambios})

    check(c.post("/api/works", json=base).status_code == 401, "crear obra: exige sesión")
    check(c.post("/api/works", headers=M, json=base).status_code == 400, "crear obra: sin perfil Mangala → 400")
    check(crear(title="ab").status_code == 400, "crear obra: título de menos de 3 caracteres → 400")
    check(crear(synopsis="corta").status_code == 400, "crear obra: sinopsis de menos de 20 caracteres → 400")
    check(crear(age_rating="PLUS_18").status_code == 400, "crear obra: +18 prohibido → 400")
    check(crear(format="PDF").status_code == 400, "crear obra: formato inventado → 400")
    check(crear(category_slug="no-existe").status_code == 400, "crear obra: categoría inexistente → 400 (antes se cambiaba sola)")
    check(crear(category_slug="terror-folclorico").status_code == 400, "crear obra: categoría desactivada → 400")
    check(crear(tags=[]).status_code == 400, "crear obra: sin #Tags → 400")
    check(crear(tags=["#a b"]).status_code == 400, "crear obra: #Tag con espacios → 400")
    check(crear(tags=[f"#Tag{i}" for i in range(11)]).status_code == 400, "crear obra: más de 10 #Tags → 400")
    with Session(engine) as ses:
        ses.add(Tag(slug="#Vetado", display_name="Vetado", tag_type="THEME", is_active=False))
        ses.commit()
    check(crear(tags=["#Vetado"]).status_code == 400, "crear obra: #Tag desactivado en SA2 → 400")

    r1 = crear()
    r2 = crear()
    ok = r1.status_code == 200 and r2.status_code == 200
    check(ok and r1.json()["work"]["slug"] != r2.json()["work"]["slug"],
          "crear obra: el mismo título dos veces no choca (slug único, antes era 500)")
    nueva = r1.json()["work"]["id"] if ok else None
    check(ok and r1.json()["work"]["moderation_status"] == "IN_REVIEW" and "#LeyendaNueva" in r1.json()["tags"],
          "crear obra: entra en revisión y crea el #Tag nuevo")
    check(q1("select count(*) from security_audit_logs where action='WORK_CREATED'") >= 2, "crear obra: queda en la bitácora")
    borrador = crear(title=f"Borrador {TS}", submit_to_review=False)
    check(borrador.status_code == 200 and borrador.json()["work"]["moderation_status"] == "DRAFT", "crear obra: borrador → DRAFT")

    # ======================= HU-21: torneos para inscribir =======================
    check(c.get(f"/api/works/{nahual}/tournaments").status_code == 401, "torneos de la obra: exige sesión")
    check(c.get(f"/api/works/{nahual}/tournaments", headers=C).status_code == 403, "torneos de la obra: solo el autor")
    r = c.get(f"/api/works/{nueva}/tournaments", headers=P)
    check(r.status_code == 200 and all(not t["can_enroll"] for t in r.json()["tournaments"]),
          "torneos de la obra: una obra en revisión no puede inscribirse")
    check(all(t["reason"] for t in r.json()["tournaments"] if not t["enrolled"]), "torneos de la obra: dice el motivo")
    r = c.get(f"/api/works/{nahual}/tournaments", headers=P)
    check(r.status_code == 200 and isinstance(r.json()["tournaments"], list), "torneos de la obra: el autor ve la lista")
    for t in r.json()["tournaments"]:
        if t["can_enroll"]:
            inscrita = c.post(f"/api/works/{nahual}/enroll", headers=P, json={"tournament_id": t["id"]})
            check(inscrita.status_code == 201, "inscribir: lo que la lista marca como posible se puede inscribir")
            despues = {x["id"]: x for x in c.get(f"/api/works/{nahual}/tournaments", headers=P).json()["tournaments"]}
            check(despues[t["id"]]["enrolled"] and not despues[t["id"]]["can_enroll"], "inscribir: la lista ya la marca inscrita")
            break

    # ======================= HU-26: glosario =======================
    g = f"/api/works/{nahual}/glossary"
    termino = {"term": f"Balam {TS}", "definition": "Jaguar protector de la selva.", "min_chapter_number": 2}
    check(c.post(g, json=termino).status_code == 401, "glosario: exige sesión")
    check(c.post(g, headers=M, json=termino).status_code == 403, "glosario: un lector no lo edita")
    check(c.post(g, headers=P, json={**termino, "term": "  "}).status_code == 400, "glosario: término vacío → 400")
    check(c.post(g, headers=P, json={**termino, "definition": "x" * 601}).status_code == 400, "glosario: definición larga → 400")
    check(c.post(g, headers=P, json={**termino, "min_chapter_number": 0}).status_code == 400, "glosario: capítulo 0 → 400")
    r = c.post(g, headers=P, json=termino)
    tid = r.json()["term"]["id"] if r.status_code == 201 else None
    check(r.status_code == 201 and r.json()["term"]["min_chapter_number"] == 2, "glosario: el autor agrega un término")
    check(c.post(g, headers=P, json={**termino, "term": termino["term"].upper()}).status_code == 409,
          "glosario: término repetido (sin importar mayúsculas) → 409")
    r = c.put(f"{g}/{tid}", headers=P, json={**termino, "definition": "Guardián de jade.", "min_chapter_number": 3})
    check(r.status_code == 200 and r.json()["term"]["definition"] == "Guardián de jade.", "glosario: se edita")
    check(c.put(f"{g}/999999", headers=P, json=termino).status_code == 404, "glosario: término inexistente → 404")
    publico = next(e for e in c.get("/api/works").json() if e["work"]["id"] == nahual)
    check(all(t["min_chapter_number"] <= 1 for t in publico["glossary_terms"]),
          "catálogo público: sin términos de capítulos posteriores (sin spoilers)")
    propio = next(e for e in c.get("/api/works?moderation_status=ALL", headers=P).json() if e["work"]["id"] == nahual)
    check(any(t["id"] == tid for t in propio["glossary_terms"]), "catálogo del autor: ve todo su glosario")
    check(c.delete(f"{g}/{tid}", headers=M).status_code == 403, "glosario: un lector no borra")
    check(c.delete(f"{g}/{tid}", headers=P).status_code == 200 and q1("select count(*) from glossary_terms where id=:t", t=tid) == 0,
          "glosario: el autor borra el término")

    # ======================= HU-26: Smart Split y Hiatus =======================
    cw = f"/api/works/{nueva}/collab"
    check(c.put(cw, headers=P, json={"hiatus_active": True}).status_code == 400, "hiatus: sin fecha de regreso → 400")
    r = c.put(cw, headers=P, json={"hiatus_active": True, "hiatus_return_note": "15 de enero · Cap. 2"})
    check(r.status_code == 200 and r.json()["work"]["hiatus_active"] and r.json()["smart_split_contract"] is None,
          "hiatus: se guarda sin tocar el contrato")
    check(c.put(cw, headers=P, json={"partner_pen_name": pen_carlos, "primary_share_pct": 70,
                                     "collaborator_share_pct": 30}).status_code == 400, "dupla: 70/30 no está permitido")
    check(c.put(cw, headers=P, json={"partner_pen_name": pen_prueba}).status_code == 400, "dupla: no contigo mismo")
    check(c.put(cw, headers=P, json={"partner_pen_name": "@nadie_existe"}).status_code == 404, "dupla: pseudónimo inexistente → 404")
    r = c.put(cw, headers=P, json={"partner_pen_name": pen_carlos, "primary_share_pct": 60, "collaborator_share_pct": 40})
    contrato = r.json().get("smart_split_contract") or {}
    check(r.status_code == 200 and contrato.get("primary_share_pct") == 60, "dupla: el autor crea el contrato 60/40")
    r = c.put(cw, headers=P, json={"partner_pen_name": pen_carlos.lstrip("@").upper(), "primary_share_pct": 60,
                                   "collaborator_share_pct": 40})
    check(r.status_code == 200 and (r.json().get("smart_split_contract") or {}).get("primary_share_pct") == 60,
          "dupla: el pseudónimo se acepta sin @ y sin importar mayúsculas")
    check(q1("select count(*) from security_audit_logs where action='SMART_SPLIT_CREATED'") >= 1, "dupla: queda en la bitácora")
    check(c.post(f"/api/works/{nueva}/glossary", headers=C, json=termino).status_code == 201,
          "glosario: el co-autor de la dupla también lo edita")
    r = c.put(cw, headers=P, json={"partner_pen_name": pen_carlos, "primary_share_pct": 50, "collaborator_share_pct": 50})
    check(r.status_code == 200 and q1("select count(*) from smart_split_contracts where work_id=:w", w=nueva) == 1
          and q1("select primary_share_pct from smart_split_contracts where work_id=:w", w=nueva) == 50,
          "dupla: se actualiza sin duplicar el contrato")
    r = c.put(cw, headers=P, json={"end_contract": True})
    check(r.status_code == 200 and q1("select count(*) from smart_split_contracts where work_id=:w", w=nueva) == 0,
          "dupla: el autor termina el contrato")

    # ======================= HU-25: retención con telemetría =======================
    ret = c.get(f"/api/reader/retention/{nahual}", headers=P).json()
    check(ret.get("source") in ("stored", "telemetry") and "readers_count" in ret, "retención: dice de dónde sale el dato")
    cap = ret["chapter_id"]
    paginas = len(ret["pages_funnel"])
    if paginas >= 10:
        with Session(engine) as ses:
            for i in range(10):
                ses.add(User(username=f"lector_ret_{TS}_{i}", email=f"r{TS}{i}@mangala.test", password_hash="x",
                             birth_date=date(2000, 1, 1), country_code="HN", role="READER"))
            ses.commit()
        ids = [row[0] for row in q("select id from users where username like :p order by id", p=f"lector_ret_{TS}_%")]
        q("delete from reading_telemetry where chapter_id=:c", c=cap)
        for n, uid in enumerate(ids):
            alcanzo = paginas if n < 5 else 3   # la mitad abandona en la página 3
            q("insert into reading_telemetry (user_id, chapter_id, last_page_read, max_page_reached, total_pages, "
              "scroll_pct, active_seconds, proof_of_read_ok, updated_at) values (:u, :c, :p, :p, :t, 50, 60, false, now())",
              u=uid, c=cap, p=alcanzo, t=paginas)
        ret = c.get(f"/api/reader/retention/{nahual}", headers=P).json()
        p4 = next(p for p in ret["pages_funnel"] if p["page_number"] == 4)
        p3 = next(p for p in ret["pages_funnel"] if p["page_number"] == 3)
        check(ret["source"] == "telemetry" and ret["readers_count"] == 10, "retención: con 10 lectores usa la telemetría real")
        check(p3["retention_pct"] == 100 and p4["retention_pct"] == 50 and p4["drop_alert_note"],
              "retención: la caída de la página 4 sale de los lectores reales y se marca")

    # ======================= HU-24: destacar reseñas =======================
    obra_resena = q1("select work_id from tournament_votes_and_reviews where review_text <> '' and not is_hidden_by_admin "
                     "and not is_quarantined order by id limit 1")
    if obra_resena:
        resena = q1("select id from tournament_votes_and_reviews where work_id=:w and review_text <> '' and not is_hidden_by_admin "
                    "and not is_quarantined order by id limit 1", w=obra_resena)
        autor = q1("select u.username from works w join mangala_profiles m on m.id=w.author_profile_id join users u on u.id=m.user_id "
                   "where w.id=:w", w=obra_resena)
        AU = auth(login(c, autor))
        url = f"/api/works/{obra_resena}/reviews/{resena}/feature"
        check(c.put(url, headers=M, json={"featured": True}).status_code == 403, "destacar reseña: un lector no puede")
        r = c.put(url, headers=AU, json={"featured": True})
        check(r.status_code == 200 and r.json()["is_featured"], "destacar reseña: el autor la destaca")
        primera = c.get(f"/api/works/{obra_resena}/reviews", headers=AU).json()["reviews"][0]
        check(primera["id"] == resena and primera["is_featured"], "reseñas: la destacada sale primero")
        check(c.put(url, headers=AU, json={"featured": False}).json()["is_featured"] is False, "destacar reseña: se puede quitar")
        check(c.put(f"/api/works/{obra_resena}/reviews/999999/feature", headers=AU, json={"featured": True}).status_code == 404,
              "destacar reseña: inexistente → 404")
    else:
        check(False, "la semilla trae al menos una reseña visible")

terminar()
