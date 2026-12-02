"""
HU-12/13 (W4): portada de la obra por media.py.
HU-14/15/16 (W5A/W5B): subida de capítulos por media.py (límites, PDF rechazado, webtoon por ancho, sin archivos
sueltos si una página falla, número repetido → 409) e ilustraciones para novela ligera.
HU-20 (M5A): comentarios por página (leer, escribir, límites, candados, reportar, borrar y vista del autor).
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
"""
import time
from io import BytesIO

from PIL import Image

from tests.apoyo import ADMIN_PASSWORD, auth, check, cliente, login, q, q1, terminar

from app.media import MEDIA_DIR

TS = int(time.time())


def imagen(w=800, h=1200, fmt="PNG", color=(200, 30, 60)):
    buf = BytesIO()
    Image.new("RGB", (w, h), color).save(buf, fmt)
    return buf.getvalue()


def archivos(tipo):
    carpeta = MEDIA_DIR / tipo
    return set(carpeta.iterdir()) if carpeta.exists() else set()


def en_disco(url):
    return (MEDIA_DIR / url[len("/media/"):]).exists()


with cliente() as c:
    A = auth(login(c, "admin", ADMIN_PASSWORD))
    P = auth(login(c, "prueba"))          # autor de El Último Nahual (manga, +16)
    E = auth(login(c, "elena_gt"))        # autora de Crónicas de Copán (novela, +13)
    S = auth(login(c, "sofia_sv"))        # autora de Sombra de Jade (webtoon, +13)
    M = auth(login(c, "marco_lector"))
    J = auth(login(c, "joven_lector"))    # 15 años
    nahual = q1("select id from works where slug='el-ultimo-nahual'")
    cronicas = q1("select id from works where slug='cronicas-de-copan'")
    jade = q1("select id from works where slug='sombra-de-jade'")

    # ======================= HU-12/13: portada =======================
    def portada(headers, data, nombre="portada.png"):
        return c.post(f"/api/works/{nahual}/cover", headers=headers, files={"file": (nombre, data)})

    check(c.post(f"/api/works/{nahual}/cover", files={"file": ("a.png", imagen())}).status_code == 401, "portada: exige sesión")
    check(portada(M, imagen()).status_code == 403, "portada: solo el autor de la obra → 403")
    check(c.post("/api/works/99999999/cover", headers=P, files={"file": ("a.png", imagen())}).status_code == 404, "portada: obra inexistente → 404")
    check(portada(P, b"%PDF-1.4 falso", "portada.pdf").status_code == 400, "portada: PDF rechazado")
    check(portada(P, b"no soy una imagen").status_code == 400, "portada: archivo que no es imagen → 400")
    check(portada(P, b"\0" * (8 * 1024 * 1024 + 10)).status_code == 413, "portada: más de 8 MB → 413")
    r = portada(P, imagen(2000, 3000, "JPEG"), "portada.jpg")
    primera = r.json().get("cover_url", "") if r.status_code == 200 else ""
    check(r.status_code == 200 and primera.startswith("/media/cover/") and primera.endswith(".webp") and r.json()["height"] == 1200,
          "portada: se guarda como WebP reescalada a 1200 px")
    check(en_disco(primera) and q1("select cover_url from works where id=:w", w=nahual) == primera, "portada: queda en disco y en la obra")
    r = portada(P, imagen(900, 1200, color=(10, 120, 200)))
    check(r.status_code == 200 and not en_disco(primera) and en_disco(r.json()["cover_url"]),
          "portada: al cambiarla se borra la anterior")
    check(q1("select count(*) from security_audit_logs where action='WORK_COVER_UPDATED'") >= 2, "portada: el cambio queda en la bitácora")

    # ======================= HU-14/15/16: capítulos =======================
    def capitulo(headers, work, numero, paginas=(), texto="", titulo="Capítulo de prueba", **extra):
        data = {"chapter_number": numero, "title": titulo, "requires_tokens": "false", "token_cost": "0",
                "novel_content_md": texto, **extra}
        files = [("files", (n, d)) for n, d in paginas]
        return c.post(f"/api/works/{work}/chapters", headers=headers, data=data, files=files or None)

    numero = 100 + TS % 800
    check(capitulo(P, nahual, numero).status_code == 400, "capítulo de manga sin páginas → 400")
    check(capitulo(P, nahual, numero, [("p.png", imagen())], titulo="x" * 121).status_code == 400, "capítulo: título de más de 120 caracteres → 400")
    check(capitulo(P, nahual, numero, [("p.png", imagen())], requires_tokens="true", token_cost="0").status_code == 400,
          "capítulo de estreno: el costo en Tokens debe ser 1 o más → 400")
    check(capitulo(P, nahual, numero, [(f"p{i}.png", imagen(10, 10)) for i in range(61)]).status_code == 400,
          "capítulo: más de 60 páginas → 400")
    antes = archivos("page")
    r = capitulo(P, nahual, numero, [("p1.png", imagen()), ("p2.png", imagen()), ("p3.pdf", b"%PDF-1.7 falso")])
    check(r.status_code == 400 and "PDF" in r.json()["detail"], "capítulo: una página PDF rechaza el capítulo")
    check(archivos("page") == antes, "capítulo rechazado: no deja archivos sueltos de las páginas ya procesadas")
    r = capitulo(P, nahual, numero, [("p1.png", imagen()), ("p2.png", b"\0" * (15 * 1024 * 1024 + 1))])
    check(r.status_code == 413 and archivos("page") == antes, "capítulo: página de más de 15 MB → 413 sin archivos sueltos")

    r = capitulo(P, nahual, numero, [("p1.jpg", imagen(1600, 2400, "JPEG")), ("p2.png", imagen(3000, 2000))])
    ok = r.status_code == 200
    check(ok and r.json()["webp_pages_count"] == 2 and len(r.json()["sha256_authorship_seal"]) == 64,
          "capítulo de manga: publicado con 2 páginas y sello SHA-256" + ("" if ok else f" → {r.text[:150]}"))
    ch_id = r.json()["chapter"]["id"] if ok else None
    paginas = q("select image_webp_url, width_px, height_px, has_double_spread_warning from chapter_pages "
                "where chapter_id=:c order by page_number", c=ch_id)
    check(len(paginas) == 2 and all(p[0].startswith("/media/page/") and en_disco(p[0]) for p in paginas),
          "capítulo: cada página queda como WebP en /media/page/")
    check(len(paginas) == 2 and (paginas[1][1], paginas[1][2]) == (2400, 1600) and paginas[1][3] and not paginas[0][3],
          "capítulo: página doble reescalada a 2400 px y marcada como doble página")
    check(capitulo(P, nahual, numero, [("p.png", imagen())]).status_code == 409, "capítulo: número repetido → 409")
    r = c.get(f"/api/works/{nahual}/chapters/{ch_id}", headers=M)
    check(r.status_code == 200 and [p["image_url"] for p in r.json()["pages"]] == [p[0] for p in paginas],
          "capítulo: el lector recibe las páginas nuevas")

    r = capitulo(S, jade, numero, [("t1.png", imagen(800, 6000)), ("t2.png", imagen(2000, 9000))])
    tiras = q("select width_px, height_px from chapter_pages where chapter_id=:c order by page_number",
              c=r.json()["chapter"]["id"]) if r.status_code == 200 else []
    check(tiras == [(800, 6000), (1600, 7200)], f"webtoon: la tira se limita por ancho (1600 px), no se achica ({tiras})")
    check(capitulo(S, jade, numero + 1, [("larga.png", imagen(400, 17000))]).status_code == 400,
          "webtoon: tira de más de 16383 px de alto → 400 (pide cortarla)")

    check(capitulo(E, cronicas, numero).status_code == 400, "novela ligera sin texto → 400")
    r = capitulo(E, cronicas, numero, texto="# Capítulo nuevo\n\nEl texto de la novela.")
    check(r.status_code == 200 and r.json()["webp_pages_count"] == 0, "novela ligera: se publica con su texto")
    r = c.post(f"/api/works/{cronicas}/illustrations", headers=E, files={"file": ("ilus.png", imagen(1200, 800))})
    ilus = r.json() if r.status_code == 200 else {}
    check(ilus.get("url", "").startswith("/media/page/") and ilus.get("markdown") == f"![Ilustración]({ilus.get('url')})",
          "novela ligera: la ilustración devuelve su URL y el Markdown para pegarla en el texto")
    check(c.post(f"/api/works/{cronicas}/illustrations", headers=M, files={"file": ("i.png", imagen())}).status_code == 403,
          "ilustración: solo el autor → 403")

    # ======================= HU-20: comentarios por página =======================
    ch1 = q1("select id from chapters where work_id=:w and chapter_number=1", w=nahual)
    paginas_ch1 = q1("select count(*) from chapter_pages where chapter_id=:c", c=ch1) or 1
    base = f"/api/works/{nahual}/chapters/{ch1}/comments"
    r = c.get(base)
    check(r.status_code == 200 and isinstance(r.json()["comments"], list), "comentarios: un capítulo gratis se lee sin sesión")
    base_total = r.json()["total"] if r.status_code == 200 else 0
    base_p1 = r.json()["counts_by_page"].get("1", 0) if r.status_code == 200 else 0
    check(c.post(base, json={"page_number": 1, "text": "Hola"}).status_code == 401, "comentar: exige sesión")
    check(c.post(base, headers=M, json={"page_number": 0, "text": "Hola"}).status_code == 400, "comentar: página 0 → 400")
    check(c.post(base, headers=M, json={"page_number": paginas_ch1 + 1, "text": "Hola"}).status_code == 400,
          "comentar: página que no existe en el capítulo → 400")
    check(c.post(base, headers=M, json={"page_number": 1, "text": "   "}).status_code == 400, "comentar: texto vacío → 400")
    check(c.post(base, headers=M, json={"page_number": 1, "text": "x" * 501}).status_code == 400, "comentar: más de 500 caracteres → 400")
    r = c.post(base, headers=M, json={"page_number": 1, "text": "¡Qué viñeta!", "has_spoilers": False})
    check(r.status_code == 201 and r.json()["comment"]["is_mine"] and r.json()["comment"]["author"]["username"] == "marco_lector",
          "comentar: se guarda con su autor")
    id_marco = r.json()["comment"]["id"] if r.status_code == 201 else None
    r2 = c.post(base, headers=P, json={"page_number": 1, "text": "El nahual aparece al final", "has_spoilers": True})
    id_autor = r2.json()["comment"]["id"] if r2.status_code == 201 else None
    r = c.get(base, params={"page_number": 1})
    datos = r.json()
    check(datos["counts_by_page"].get("1") == base_p1 + 2 and not any(x["is_mine"] for x in datos["comments"]),
          "comentarios: contador por página y nadie es dueño sin sesión")
    nuevos = [x for x in datos["comments"] if x["id"] in (id_marco, id_autor)]
    check([(x["id"], x["has_spoilers"]) for x in nuevos] == [(id_marco, False), (id_autor, True)],
          "comentarios: en orden y con su marca de spoiler")
    check(any(x["is_mine"] and x["id"] == id_marco for x in c.get(base, headers=M).json()["comments"]),
          "comentarios: con sesión, el lector reconoce el suyo")
    check(c.get(base, headers=J).status_code in (403, 404), "comentarios: el candado +16 también aplica (cuenta de 15 años)")

    estreno = q1("""select c.id from chapters c where c.work_id=:w and c.requires_tokens and c.chapter_number > 3
                    and (c.fast_pass_until is null or c.fast_pass_until > now())
                    and not exists (select 1 from chapter_unlocks u where u.chapter_id=c.id
                                    and u.user_id=(select id from users where username='marco_lector'))
                    order by c.chapter_number limit 1""", w=nahual)
    if estreno is None:
        estreno = q1("""insert into chapters (work_id, chapter_number, title, requires_tokens, token_cost, novel_content_md,
                                             sha256_authorship_seal, moderation_status, published_at)
                        values (:w, :n, 'Estreno', true, 15, '', '', 'PUBLISHED', now()) returning id""", w=nahual, n=numero + 5)
    check(c.post(f"/api/works/{nahual}/chapters/{estreno}/comments", headers=M, json={"page_number": 1, "text": "Hola"}).status_code == 402,
          "comentar un capítulo de estreno sin desbloquearlo → 402")

    r = c.post("/api/reports", headers=M, json={"target_type": "PAGE_COMMENT", "target_id": id_autor, "reason": "SPOILER_SIN_MARCAR"})
    check(r.status_code == 201, "comentarios: se pueden reportar (POST /api/reports)")
    q("update page_comments set is_hidden_by_admin=true where id=:i", i=id_autor)
    check(c.get(base).json()["total"] == base_total + 1, "comentarios: uno oculto por SA2 ya no se muestra")

    r = c.get(f"/api/works/{nahual}/comments", headers=P)
    check(r.status_code == 200 and [x["id"] for x in r.json()["comments"]][:1] == [id_marco] and r.json()["comments"][0]["chapter_number"] == 1,
          "W5: el autor ve los comentarios de su obra con el capítulo")
    check(c.get(f"/api/works/{nahual}/comments", headers=M).status_code == 403, "W5: un lector no ve el panel de comentarios del autor → 403")

    check(c.delete(f"{base}/{id_marco}", headers=E).status_code == 403, "borrar: el comentario de otra persona → 403")
    check(c.delete(f"/api/works/{nahual}/chapters/{estreno}/comments/{id_marco}", headers=M).status_code == 404,
          "borrar: el comentario debe ser de ese capítulo → 404")
    check(c.delete(f"{base}/{id_marco}", headers=M).status_code == 200 and c.get(base).json()["total"] == base_total,
          "borrar: el dueño borra su comentario")
    r = c.post(base, headers=E, json={"page_number": 1, "text": "Comentario a moderar"})
    id_elena = r.json()["comment"]["id"]
    check(c.delete(f"{base}/{id_elena}", headers=A).status_code == 200
          and q1("select count(*) from security_audit_logs where action='PAGE_COMMENT_DELETED'") == 1,
          "borrar: el SuperAdmin borra cualquiera y queda en la bitácora")

    marco = q1("select id from users where username='marco_lector'")
    for i in range(20):
        q("insert into page_comments (user_id, chapter_id, page_number, text, has_spoilers, likes_count, is_hidden_by_admin, created_at) "
          "values (:u, :c, 1, :t, false, 0, false, now() at time zone 'utc')", u=marco, c=ch1, t=f"spam {i}")
    check(c.post(base, headers=M, json={"page_number": 1, "text": "uno más"}).status_code == 429,
          "comentar: más de 20 comentarios en 10 minutos → 429")

    novela_ch = q1("select id from chapters where work_id=:w and chapter_number=1", w=cronicas)
    r = c.post(f"/api/works/{cronicas}/chapters/{novela_ch}/comments", headers=J, json={"page_number": 37, "text": "Me encantó este párrafo"})
    check(r.status_code == 201, "novela ligera: el comentario se ancla a una pantalla o párrafo (+13 sí lo ve una cuenta de 15 años)")

terminar()
