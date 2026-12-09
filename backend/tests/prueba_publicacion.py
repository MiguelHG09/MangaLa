"""
HU-03.2 (W5A) y HU-03.3 (W5B) de la matriz MoSCoW:
- Publicar ya, programar el estreno o guardar como borrador; los lectores no ven ni pueden usar lo que no se publicó.
- Mini-encuesta al final del capítulo: validación, resultados después de responder y un voto por lector.
- Cada página en 360, 720 y 1080 px de ancho (y se borran con el capítulo).
- Novela: conteo de palabras, tiempo de lectura y mínimo de 800 palabras para el torneo.
- El catálogo ya no expone el texto de los capítulos.
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
"""
import time
from datetime import datetime, timedelta, timezone
from io import BytesIO

from PIL import Image

from tests.apoyo import auth, check, cliente, login, q, q1, terminar

from app.media import MEDIA_DIR

TS = int(time.time())


def imagen(w=1600, h=2400, color=(30, 90, 160)):
    buf = BytesIO()
    Image.new("RGB", (w, h), color).save(buf, "PNG")
    return buf.getvalue()


def en_disco(url):
    return (MEDIA_DIR / url[len("/media/"):]).exists()


def iso(delta):
    return (datetime.now(timezone.utc) + delta).isoformat()


with cliente() as c:
    P = auth(login(c, "prueba"))          # autor de El Último Nahual (manga)
    E = auth(login(c, "elena_gt"))        # autora de Crónicas de Copán (novela)
    M = auth(login(c, "marco_lector"))
    nahual = q1("select id from works where slug='el-ultimo-nahual'")
    cronicas = q1("select id from works where slug='cronicas-de-copan'")
    base = 300 + TS % 500

    def subir(headers, work, numero, paginas=1, texto="", **extra):
        data = {"chapter_number": numero, "title": f"Capítulo {numero}", "requires_tokens": "false", "token_cost": "0",
                "novel_content_md": texto, **extra}
        files = [("files", (f"p{i}.png", imagen())) for i in range(paginas)]
        return c.post(f"/api/works/{work}/chapters", headers=headers, data=data, files=files or None)

    def capitulos_de(work, headers=None):
        return {ch["chapter_number"]: ch for ch in c.get(f"/api/works/{work}", headers=headers).json()["chapters"]}

    # ---------- Validaciones del modo de publicación ----------
    check(subir(P, nahual, base, publish_mode="MAÑANA").status_code == 400, "modo de publicación inválido → 400")
    check(subir(P, nahual, base, publish_mode="SCHEDULED").status_code == 400, "programar sin fecha → 400")
    check(subir(P, nahual, base, publish_mode="SCHEDULED", scheduled_at=iso(-timedelta(hours=1))).status_code == 400,
          "programar en el pasado → 400")
    check(subir(P, nahual, base, publish_mode="SCHEDULED", scheduled_at=iso(timedelta(days=120))).status_code == 400,
          "programar a más de 90 días → 400")
    check(subir(P, nahual, base, poll_question="¿Qué pasará?", poll_options='["Solo una"]').status_code == 400,
          "encuesta con una sola opción → 400")
    check(subir(P, nahual, base, poll_question="¿Qué pasará?", poll_options='["Sí", "sí"]').status_code == 400,
          "encuesta con opciones repetidas → 400")
    check(subir(P, nahual, base, poll_question="¿Y?", poll_options='["A", "B"]').status_code == 400,
          "encuesta con pregunta muy corta → 400")

    # ---------- Publicar ya, con 3 tamaños y encuesta ----------
    r = subir(P, nahual, base, paginas=2, poll_question="¿Qué hará Balam ahora?",
              poll_options="Buscar el jade\nVolver a la aldea\nEnfrentar al nahual")
    pub = r.json() if r.status_code == 200 else {}
    check(r.status_code == 200 and pub["status"] == "published" and pub["page_sizes"] == [360, 720, 1080] and pub["has_poll"],
          "publicar ya: 2 páginas, 3 tamaños y encuesta")
    cap_pub = pub.get("chapter", {}).get("id")
    variantes = q("select image_webp_url, image_variants from chapter_pages where chapter_id=:c order by page_number", c=cap_pub)
    check(len(variantes) == 2 and all(set(v.keys()) == {"360", "720", "1080"} and all(en_disco(u) for u in v.values())
                                      for _, v in variantes), "cada página queda en disco en 360, 720 y 1080 px")
    check(Image.open(MEDIA_DIR / variantes[0][1]["720"][len("/media/"):]).width == 720, "la versión de 720 px mide 720 de ancho")
    leer = c.get(f"/api/works/{nahual}/chapters/{cap_pub}", headers=M).json()
    check(leer["pages"][0]["image_variants"]["360"].endswith("_w360.webp"), "el lector recibe los 3 tamaños de cada página")
    encuesta = leer.get("poll") or {}
    check(encuesta.get("question") == "¿Qué hará Balam ahora?" and len(encuesta["options"]) == 3 and encuesta["counts"] is None,
          "el lector ve la encuesta sin resultados antes de responder")
    url_voto = f"/api/works/{nahual}/chapters/{cap_pub}/poll/vote"
    check(c.post(url_voto, json={"option_index": 0}).status_code == 401, "votar en la encuesta exige sesión")
    check(c.post(url_voto, headers=M, json={"option_index": 7}).status_code == 400, "opción inexistente → 400")
    r = c.post(url_voto, headers=M, json={"option_index": 2})
    check(r.status_code == 200 and r.json()["my_vote"] == 2 and r.json()["counts"] == [0, 0, 1], "responder muestra los resultados")
    check(c.post(url_voto, headers=M, json={"option_index": 1}).status_code == 409, "un solo voto por lector → 409")
    check(c.get(f"/api/works/{nahual}/chapters/{cap_pub}", headers=P).json()["poll"]["total_votes"] == 1,
          "el autor ve los resultados")

    # ---------- Programado ----------
    r = subir(P, nahual, base + 1, publish_mode="SCHEDULED", scheduled_at=iso(timedelta(days=2)))
    prog = r.json() if r.status_code == 200 else {}
    cap_prog = prog.get("chapter", {}).get("id")
    check(r.status_code == 200 and prog["status"] == "scheduled" and prog["publication"] == "SCHEDULED", "programar el estreno")
    check(base + 1 not in capitulos_de(nahual, M) and base + 1 not in capitulos_de(nahual), "el lector no ve el capítulo programado")
    check(capitulos_de(nahual, P)[base + 1]["publication"] == "SCHEDULED", "el autor lo ve como programado")
    check(c.get(f"/api/works/{nahual}/chapters/{cap_prog}", headers=M).status_code == 404, "abrir un capítulo programado → 404")
    check(c.post("/api/reader/telemetry", headers=M, json={"chapter_id": cap_prog, "scroll_pct": 100, "active_seconds": 60}).status_code == 404,
          "telemetría de un capítulo programado → 404")
    catalogo = [e for e in c.get("/api/works").json() if e["work"]["id"] == nahual]
    numeros = [ch["chapter_number"] for ch in catalogo[0]["chapters"]] if catalogo else []
    check(catalogo and base + 1 not in numeros and "novel_content_md" not in catalogo[0]["chapters"][0],
          "el catálogo no muestra lo programado ni el texto de los capítulos")
    # el estreno llega: pasa a visible sin hacer nada más
    q("update chapters set published_at = now() at time zone 'utc' - interval '1 minute' where id=:c", c=cap_prog)
    check(base + 1 in capitulos_de(nahual, M), "al llegar la fecha, el capítulo aparece solo")

    # ---------- Borrador ----------
    r = subir(P, nahual, base + 2, publish_mode="DRAFT")
    cap_bor = (r.json() if r.status_code == 200 else {}).get("chapter", {}).get("id")
    check(r.status_code == 200 and r.json()["status"] == "draft" and base + 2 not in capitulos_de(nahual, M), "guardar como borrador")
    url_pub = f"/api/works/{nahual}/chapters/{cap_bor}/publication"
    check(c.put(url_pub, headers=M, json={"mode": "NOW"}).status_code == 403, "solo el autor publica sus borradores")
    r = c.put(url_pub, headers=P, json={"mode": "SCHEDULED", "scheduled_at": iso(timedelta(hours=3))})
    check(r.status_code == 200 and r.json()["publication"] == "SCHEDULED", "reprogramar un borrador")
    r = c.put(url_pub, headers=P, json={"mode": "NOW"})
    check(r.status_code == 200 and r.json()["publication"] == "PUBLISHED" and base + 2 in capitulos_de(nahual, M),
          "publicar ya un borrador")
    check(c.put(url_pub, headers=P, json={"mode": "DRAFT"}).status_code == 409, "un capítulo publicado no vuelve a borrador")
    check(c.delete(f"/api/works/{nahual}/chapters/{cap_bor}", headers=P).status_code == 409, "un capítulo publicado no se borra")

    # borrar un borrador con sus páginas (y sus 3 tamaños)
    r = subir(P, nahual, base + 3, paginas=1, publish_mode="DRAFT", poll_question="¿Te gustó el capítulo?", poll_options="Sí\nNo")
    cap_del = (r.json() if r.status_code == 200 else {}).get("chapter", {}).get("id")
    archivos = [u for main, v in q("select image_webp_url, image_variants from chapter_pages where chapter_id=:c", c=cap_del)
                for u in [main, *v.values()]]
    r = c.delete(f"/api/works/{nahual}/chapters/{cap_del}", headers=P)
    check(r.status_code == 200 and not q1("select count(*) from chapters where id=:c", c=cap_del)
          and not q1("select count(*) from chapter_polls where chapter_id=:c", c=cap_del),
          "borrar un borrador elimina el capítulo y su encuesta")
    check(archivos and not any(en_disco(u) for u in archivos), "y borra sus páginas del disco en todos los tamaños")

    # ---------- Novela: palabras, tiempo de lectura y mínimo para el torneo ----------
    corto = "Valeria corre hacia el bus. " * 40          # 200 palabras
    largo = "El jaguar despierta en la estela de piedra. " * 110  # 880 palabras
    r = subir(E, cronicas, base, paginas=0, texto=corto)
    nov = r.json() if r.status_code == 200 else {}
    check(r.status_code == 200 and nov["word_count"] == 200 and nov["reading_minutes"] == 1 and nov["counts_for_tournament"] is False,
          "novela: cuenta palabras, tiempo de lectura y avisa que no llega a 800")
    r = subir(E, cronicas, base + 1, paginas=0, texto=largo + "\n\n![Ilustración](/media/x.webp)")
    nov2 = r.json() if r.status_code == 200 else {}
    check(r.status_code == 200 and nov2["word_count"] == 880 and nov2["counts_for_tournament"] is True,
          "novela: las ilustraciones no cuentan como palabras")
    corto_id = nov.get("chapter", {}).get("id")
    q("""insert into reading_telemetry (user_id, chapter_id, last_page_read, max_page_reached, total_pages, scroll_pct,
                                        active_seconds, proof_of_read_ok, updated_at)
         values ((select id from users where username='marco_lector'), :c, 1, 1, 1, 100, 90, true, now())""", c=corto_id)
    r = c.post("/api/reader/vote", headers=M, json={"work_id": cronicas, "chapter_id": corto_id, "stars": 5, "review_text": "",
                                                    "has_spoilers": False, "tip_tokens": 0})
    check(r.status_code == 400 and "800 palabras" in r.json()["detail"], "votar por un capítulo de novela de menos de 800 palabras → 400")

terminar()
