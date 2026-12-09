"""
Catálogo de ejemplo (app/ejemplos.py): Cenizas de Copán, No llegues tarde y El Último León de Montaña.
- Las 3 obras quedan publicadas con su portada real, capítulos (páginas armadas con la portada o texto de novela),
  torneo, reseñas y puntaje; las obras de ejemplo anteriores quedan ocultas (SUSPENDED), sin borrarse.
- Se puede repetir sin duplicar nada; "restaurar" vuelve a publicar las anteriores.
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
"""
from sqlmodel import Session

from tests.apoyo import DEMO_PASSWORD, auth, check, cliente, login, q, q1, terminar

from app import ejemplos
from app.database import engine
from app.demo_media import MEDIA_DIR, ensure_demo_media

NUEVAS = {"Cenizas de Copán", "No llegues tarde", "El Último León de Montaña"}
ANTERIORES = {"El Último Nahual", "Crónicas de Copán", "Sombra de Jade", "Ecos del Morazán (Joya Oculta)",
              "Luz de Lempira"}


def aplicar():
    with Session(engine) as s:
        res = ejemplos.aplicar(s)
        s.commit()
    ensure_demo_media()
    return res


def conteos():
    return (q1("select count(*) from works"), q1("select count(*) from chapters"), q1("select count(*) from chapter_pages"),
            q1("select count(*) from tournament_votes_and_reviews"), q1("select count(*) from creator_earnings"),
            q1("select count(*) from tournament_enrollments"), q1("select count(*) from merch_items"), q1("select count(*) from page_comments"),
            q1("select count(*) from chapter_polls"), q1("select count(*) from chapter_poll_votes"))


def en_disco(url):
    return (MEDIA_DIR / url[len("/media/"):]).is_file()


with cliente() as c:
    titulos_antes = {w["work"]["title"] for w in c.get("/api/works").json()}
    check(ANTERIORES <= titulos_antes, "antes: las obras de ejemplo anteriores están publicadas (datos de prueba)")

    res = aplicar()
    check(set(res["works"]) == NUEVAS, f"aplicar: crea las 3 obras de ejemplo ({res['works']})")
    titulos = {w["work"]["title"] for w in c.get("/api/works").json()}
    check(titulos == NUEVAS, f"catálogo: solo se ven las 3 obras de ejemplo ({sorted(titulos)})")
    check(set(res["hidden"]) >= ANTERIORES, "aplicar: oculta las obras de ejemplo anteriores")
    nahual = q1("select id from works where slug='el-ultimo-nahual'")
    check(q1("select moderation_status from works where id=:w", w=nahual) == "SUSPENDED", "las anteriores quedan SUSPENDED (no se borran)")
    check(q1("select count(*) from editorial_moderation_logs where reason=:r", r=ejemplos.HIDE_REASON) == len(res["hidden"]),
          "cada obra oculta queda en la bitácora editorial con el motivo")
    check(c.get(f"/api/works/{nahual}").status_code == 404, "una obra oculta ya no se puede abrir")

    obras = {w["work"]["slug"]: w["work"] for w in c.get("/api/works").json()}
    check(all(w["cover_url"].startswith("/media/ejemplos/") and en_disco(w["cover_url"]) for w in obras.values()),
          "portadas reales copiadas en /media/ejemplos/")
    leon = obras["el-ultimo-leon-de-montana"]
    paginas = q("select image_webp_url from chapter_pages p join chapters ch on ch.id=p.chapter_id where ch.work_id=:w", w=leon["id"])
    check(len(paginas) == 8 * 3 + 12 and all(en_disco(p[0]) for p in paginas),
          f"El Último León: {len(paginas)} páginas de ejemplo creadas en disco")
    from PIL import Image
    pagina = Image.open(MEDIA_DIR / paginas[0][0][len("/media/"):])
    check(pagina.size == (800, 1280), "las páginas de ejemplo miden 800×1280")

    novela = obras["no-llegues-tarde"]
    cap1 = q1("select id from chapters where work_id=:w and chapter_number=1", w=novela["id"])
    r = c.get(f"/api/works/{novela['id']}/chapters/{cap1}")
    check(r.status_code == 200 and "6:42" in r.json()["novel_content_md"] and r.json()["pages"] == [],
          "No llegues tarde: novela ligera con su texto")
    lili = q1("select id from users where username='lili'")
    check(lili and q1("select pen_name from mangala_profiles where user_id=:u", u=lili) == "@lili", "autora de ejemplo @lili")
    check(bool(login(c, "lili", DEMO_PASSWORD)), "lili puede iniciar sesión con la contraseña de demostración")

    torneo = c.get("/api/reader/tournament", params={"league": "SERIALIZADOS"}).json()["editions"]
    ranking = [row["work"]["title"] for e in torneo for row in e["ranking"]]
    check(set(ranking) == {"No llegues tarde", "El Último León de Montaña"},
          f"M3 Serializados: solo compiten las obras de ejemplo nuevas ({ranking})")
    check(all(row["final_score"] > 0 for e in torneo for row in e["ranking"]), "M3: cada obra tiene su puntaje oficial")
    top = c.get("/api/public/tournament/top").json()["leagues"]
    en_top = {row["work"]["title"] for liga in top for row in liga["top"]}
    check(en_top <= NUEVAS and "Cenizas de Copán" in en_top, f"landing: el top solo muestra obras de ejemplo nuevas ({sorted(en_top)})")

    P = auth(login(c, "prueba"))
    estudio = c.get("/api/payments/studio/tournament", headers=P).json()["entries"]
    leon_w6 = next((e for e in estudio if e["work"]["title"] == "El Último León de Montaña"), None)
    check(leon_w6 is not None and leon_w6["position"] in (1, 2) and leon_w6["competitors"] == 2,
          "W6 de prueba: El Último León compite contra 1 obra (las ocultas no cuentan)")
    resenas = c.get(f"/api/works/{novela['id']}/reviews").json()
    check(len(resenas["reviews"]) >= 3 and any(rv["has_spoilers"] for rv in resenas["reviews"]),
          "reseñas de ejemplo con marca de spoiler")
    rebeca = q1("select id from users where username='rebeca'")
    top4 = [row[0] for row in q("select w.slug from user_top_favorites f join works w on w.id=f.work_id where f.user_id=:u order by f.rank_slot", u=rebeca)]
    check(top4 == ["cenizas-de-copan", "el-ultimo-leon-de-montana", "no-llegues-tarde"], f"Top 4 de Rebeca: las obras nuevas ({top4})")

    tienda = c.get(f"/api/works/{leon['id']}").json().get("merch_items", [])
    check(len(tienda) == 2 and all(i["price_usd"] > 0 for i in tienda), "M4: tienda oficial de ejemplo en El Último León")

    cap1 = c.get(f"/api/works/{leon['id']}").json()["chapters"][0]["id"]
    coms = c.get(f"/api/works/{leon['id']}/chapters/{cap1}/comments", headers=P).json()
    check(len(coms["comments"]) >= 3 and any(x["has_spoilers"] for x in coms["comments"])
          and coms["counts_by_page"].get("1", 0) >= 1, "M5A: comentarios de página de ejemplo (uno con spoiler)")

    # HU-03.2 / HU-03.3: encuestas de ejemplo y capítulos de la novela con 800 palabras o más
    cap1_novela = q1("select id from chapters where work_id=:w and chapter_number=1", w=novela["id"])
    L = auth(login(c, "lili"))  # la autora ve los resultados de su encuesta
    lectura = c.get(f"/api/works/{novela['id']}/chapters/{cap1_novela}", headers=L).json()
    check((lectura.get("poll") or {}).get("total_votes") == 4 and lectura["word_count"] >= 800,
          "No llegues tarde: encuesta de ejemplo con 4 respuestas y capítulo de 800 palabras o más")
    palabras = [c.get(f"/api/works/{novela['id']}/chapters/{ch['id']}", headers=P).json()["word_count"]
                for ch in c.get(f"/api/works/{novela['id']}").json()["chapters"]]
    check(len(palabras) == 3 and min(palabras) >= 800, f"los 3 capítulos de la novela cuentan para el torneo ({palabras})")

    # M9 · perfil público del autor (HU-02.2 / HU-32)
    lili_pid = q1("select id from mangala_profiles where pen_name='@lili'")
    perfil = c.get(f"/api/public/mangalas/{lili_pid}")
    pj = perfil.json() if perfil.status_code == 200 else {}
    check(perfil.status_code == 200 and [w["slug"] for w in pj.get("works", [])] == ["no-llegues-tarde"]
          and len(pj.get("merch", [])) == 2 and pj["stats"]["published_works"] == 1
          and pj["stats"]["rating_count"] >= 3, "M9: perfil público de @lili con su obra, su tienda y sus cifras")
    check(not any(k in perfil.text for k in ("phone", "bank", "earnings", "escrow_usd", "password")),
          "M9: el perfil público no expone teléfono, banco ni saldos")
    carlos_pid = q1("select p.id from mangala_profiles p join users u on u.id=p.user_id where u.username='carlos_hn'")
    check(c.get(f"/api/public/mangalas/{carlos_pid}").json()["works"] == [],
          "M9: las obras ocultas no salen en el perfil público")
    check(c.get("/api/public/mangalas/999999").status_code == 404, "M9: autor inexistente → 404")

    antes = conteos()
    res2 = aplicar()
    check(conteos() == antes and res2["hidden"] == [], "aplicar otra vez no duplica nada")

    with Session(engine) as s:
        restauradas = ejemplos.restaurar(s)
        s.commit()
    check(set(restauradas) >= ANTERIORES, "restaurar: vuelve a publicar las anteriores")
    check(q1("select moderation_status from works where slug='la-leyenda-del-cadejo-negro'") == "IN_REVIEW",
          "restaurar: cada obra vuelve a su estado anterior (la que estaba en revisión sigue en revisión)")
    check({w["work"]["title"] for w in c.get("/api/works").json()} >= ANTERIORES | NUEVAS, "tras restaurar se ven las 9 obras")
    aplicar()
    check({w["work"]["title"] for w in c.get("/api/works").json()} == NUEVAS, "aplicar de nuevo vuelve a ocultarlas")

terminar()
