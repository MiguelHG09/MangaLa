"""
Bloque 1 (HU-20 y HU-23): telemetría de lectura, voto verificado y retención de W3.

Reglas que se comprueban:
- La telemetría guarda UNA fila por lector y capítulo (el progreso no baja y la certificación no se pierde).
- Solo se acepta para capítulos que el lector puede abrir (obra visible, candado +16, estreno desbloqueado).
- El voto exige que el capítulo pertenezca a la obra, que la obra esté publicada, calificación válida,
  propina acotada, y no deja votar la obra propia ni votar dos veces.
- La telemetría suma una lectura verificada a la obra la primera vez que el lector certifica un capítulo de ella.
- La retención de W3 solo la ven el autor, el co-autor y el SuperAdmin.

Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
"""
from tests.apoyo import ADMIN_PASSWORD, auth, check, cliente, login, q, q1, terminar

with cliente() as c:
    M = auth(login(c, "marco_lector"))
    J = auth(login(c, "joven_lector"))
    P = auth(login(c, "prueba"))
    C = auth(login(c, "carlos_hn"))

    # ---------- datos de la semilla ----------
    uid_marco = q1("select id from users where username='marco_lector'")
    libre = q("""select ch.id, ch.work_id, u.username from chapters ch join works w on w.id=ch.work_id
                 join mangala_profiles mp on mp.id=w.author_profile_id join users u on u.id=mp.user_id
                 where w.moderation_status='PUBLISHED' and w.age_rating<>'PLUS_16' and ch.chapter_number=1
                   and u.username not in ('marco_lector','joven_lector')
                   and not exists (select 1 from tournament_votes_and_reviews tvr where tvr.user_id=:u and tvr.work_id=w.id)
                 order by w.id limit 1""", u=uid_marco)
    check(bool(libre), "semilla: hay un capítulo 1 publicado para probar")
    ch_libre, wk_libre, autor_libre = libre[0]
    otra_obra = q1("select id from works where id<>:w and moderation_status='PUBLISHED' order by id limit 1", w=wk_libre)

    # ---------- telemetría: validaciones ----------
    def tele(headers, chapter_id, **kw):
        body = {"chapter_id": chapter_id, "last_page_read": 1, "max_page_reached": 1, "total_pages": 10,
                "scroll_pct": 10, "active_seconds": 5}
        body.update(kw)
        return c.post("/api/reader/telemetry", headers=headers, json=body)

    check(c.post("/api/reader/telemetry", json={"chapter_id": ch_libre}).status_code == 401, "telemetría sin sesión → 401")
    check(tele(M, 99999999).status_code == 404, "telemetría de un capítulo inexistente → 404")
    check(tele(M, ch_libre, scroll_pct=150).status_code == 400, "telemetría: recorrido mayor a 100 % → 400")
    check(tele(M, ch_libre, scroll_pct=-1).status_code == 400, "telemetría: recorrido negativo → 400")
    check(tele(M, ch_libre, active_seconds=-3).status_code == 400, "telemetría: segundos negativos → 400")
    check(tele(M, ch_libre, last_page_read=11).status_code == 400, "telemetría: página fuera del total → 400")
    check(tele(M, ch_libre, total_pages=0, last_page_read=1).status_code == 400, "telemetría: total de páginas inválido → 400")
    check(tele(M, ch_libre, last_page_read=5, max_page_reached=3).status_code == 400, "telemetría: máxima menor que la última → 400")

    # ---------- telemetría: una fila por lector y capítulo ----------
    uid_marco = q1("select id from users where username='marco_lector'")
    q("delete from reading_telemetry where user_id=:u and chapter_id=:c", u=uid_marco, c=ch_libre)
    lecturas = lambda: q1("select verified_readers_count from works where id=:w", w=wk_libre)
    ya_certificado = q1("""select count(*) from reading_telemetry rt join chapters ch on ch.id=rt.chapter_id
                           where rt.user_id=:u and ch.work_id=:w and rt.proof_of_read_ok""", u=uid_marco, w=wk_libre) > 0
    lecturas_antes = lecturas()
    r = tele(M, ch_libre, last_page_read=4, max_page_reached=6, scroll_pct=40, active_seconds=20)
    check(r.status_code == 200 and r.json()["proof_of_read_ok"] is False, "telemetría: lectura corta no certifica")
    check(lecturas() == lecturas_antes, "lecturas: una lectura corta no suma lectura verificada a la obra")
    r = tele(M, ch_libre, last_page_read=9, max_page_reached=9, scroll_pct=80, active_seconds=60)
    check(r.status_code == 200 and r.json()["proof_of_read_ok"] is True, "telemetría: 75 % y 45 s certifican la lectura")
    check(lecturas() == lecturas_antes + (0 if ya_certificado else 1),
          "lecturas: el primer capítulo certificado suma 1 lectura verificada a la obra (una por lector)")
    r = tele(M, ch_libre, last_page_read=2, max_page_reached=2, scroll_pct=10, active_seconds=5)
    check(lecturas() == lecturas_antes + (0 if ya_certificado else 1), "lecturas: volver a enviar progreso no vuelve a sumar")
    fila = q("select count(*), max(scroll_pct), max(active_seconds), bool_and(proof_of_read_ok), max(max_page_reached), max(last_page_read) "
             "from reading_telemetry where user_id=:u and chapter_id=:c", u=uid_marco, c=ch_libre)[0]
    check(fila[0] == 1, "telemetría: una sola fila por lector y capítulo")
    check(fila[1] == 80 and fila[2] == 60 and fila[4] == 9, "telemetría: el progreso máximo nunca baja")
    check(fila[3] is True and r.json()["proof_of_read_ok"] is True, "telemetría: la certificación no se pierde")
    check(fila[5] == 2, "telemetría: la última página leída sí se actualiza")

    # ---------- telemetría: acceso al capítulo ----------
    premiere = q("""select ch.id, ch.work_id from chapters ch join works w on w.id=ch.work_id
                    where ch.requires_tokens and ch.chapter_number>3 and w.moderation_status='PUBLISHED'
                      and w.age_rating<>'PLUS_16' and (ch.fast_pass_until is null or ch.fast_pass_until>now())
                      and not exists (select 1 from chapter_unlocks cu where cu.chapter_id=ch.id and cu.user_id=:u) limit 1""", u=uid_marco)
    if premiere:
        check(tele(M, premiere[0][0]).status_code == 403, "telemetría: estreno sin desbloquear → 403")
    else:
        print("nota: marco ya desbloqueó todos los estrenos; se omite la prueba de estreno bloqueado")

    plus16 = q1("""select ch.id from chapters ch join works w on w.id=ch.work_id
                   where w.moderation_status='PUBLISHED' and w.age_rating='PLUS_16' and ch.chapter_number=1 limit 1""")
    if plus16:
        check(tele(J, plus16).status_code == 404, "telemetría: lector menor de 16 no abre obras +16 → 404")
        check(c.post("/api/reader/vote", headers=J, json={"work_id": 1, "chapter_id": plus16, "stars": 4}).status_code in (400, 404),
              "voto: lector menor de 16 no vota obras +16")
    en_revision = q("""select ch.id, w.id, u.username from chapters ch join works w on w.id=ch.work_id
                       join mangala_profiles mp on mp.id=w.author_profile_id join users u on u.id=mp.user_id
                       where w.moderation_status<>'PUBLISHED' limit 1""")
    if en_revision:
        ch_rev, wk_rev, autor_rev = en_revision[0]
        check(tele(M, ch_rev).status_code == 404, "telemetría: obra no publicada no se ve → 404")
        check(c.post("/api/reader/vote", headers=M, json={"work_id": wk_rev, "chapter_id": ch_rev, "stars": 4}).status_code == 404,
              "voto: obra no publicada → 404")
        check(c.get(f"/api/reader/retention/{wk_rev}", headers=M).status_code == 404, "retención: obra no publicada oculta al lector → 404")
        check(c.get(f"/api/reader/retention/{wk_rev}").status_code == 404, "retención: obra no publicada oculta al visitante → 404")
        if autor_rev == "carlos_hn":
            check(c.get(f"/api/reader/retention/{wk_rev}", headers=C).status_code == 200, "retención: el autor ve su obra en revisión")

    # ---------- retención ----------
    check(c.get(f"/api/reader/retention/{wk_libre}").status_code == 404, "retención: sin sesión no se ve (dato del autor) → 404")
    check(c.get(f"/api/reader/retention/{wk_libre}", headers=M).status_code == 404, "retención: un lector no la ve → 404")
    AUT = auth(login(c, autor_libre))
    check(c.get(f"/api/reader/retention/{wk_libre}", headers=AUT).status_code == 200, "retención: el autor sí la ve")
    ADM = auth(login(c, "admin", ADMIN_PASSWORD))
    check(c.get(f"/api/reader/retention/{wk_libre}", headers=ADM).status_code == 200, "retención: el SuperAdmin sí la ve")
    check(c.get("/api/reader/retention/99999999").status_code == 404, "retención: obra inexistente → 404")

    # ---------- voto: validaciones ----------
    def voto(headers, **kw):
        body = {"work_id": wk_libre, "chapter_id": ch_libre, "stars": 4.5, "review_text": "Muy buena", "has_spoilers": False, "tip_tokens": 0}
        body.update(kw)
        return c.post("/api/reader/vote", headers=headers, json=body)

    check(c.post("/api/reader/vote", json={"work_id": wk_libre, "chapter_id": ch_libre, "stars": 4}).status_code == 401, "voto sin sesión → 401")
    check(voto(M, work_id=otra_obra).status_code == 400, "voto: capítulo de otra obra → 400")
    check(voto(M, stars=0.3).status_code == 400, "voto: calificación fuera de los pasos de 0.5 → 400")
    check(voto(M, stars=5.5).status_code == 400, "voto: calificación mayor a 5 → 400")
    check(voto(M, stars=0).status_code == 400, "voto: calificación 0 → 400")
    check(voto(M, tip_tokens=-5).status_code == 400, "voto: propina negativa → 400")
    check(voto(M, tip_tokens=100000).status_code == 400, "voto: propina excesiva → 400")
    check(voto(M, review_text="x" * 2001).status_code == 400, "voto: reseña demasiado larga → 400")
    check(voto(M, chapter_id=99999999).status_code == 404, "voto: capítulo inexistente → 404")

    # ---------- voto: no se vota la obra propia ----------
    autor_headers = {"carlos_hn": C, "prueba": P}.get(autor_libre)
    if autor_headers is None:
        autor_headers = auth(login(c, autor_libre))
    tele(autor_headers, ch_libre, last_page_read=9, max_page_reached=9, scroll_pct=100, active_seconds=90)
    check(voto(autor_headers).status_code == 403, "voto: el autor no puede votar su propia obra → 403")

    # ---------- voto: camino feliz y duplicado ----------
    ya_voto = q1("select count(*) from tournament_votes_and_reviews where user_id=:u and chapter_id=:c", u=uid_marco, c=ch_libre)
    if ya_voto:
        print("nota: marco ya votó ese capítulo en la semilla; se omite el voto válido")
    else:
        antes = q1("select verified_votes_count from works where id=:w", w=wk_libre)
        saldo = q1("select token_balance from users where id=:u", u=uid_marco)
        r = voto(M, tip_tokens=0)
        check(r.status_code == 200 and r.json()["status"] == "vote_recorded", "voto: válido con lectura certificada")
        check(q1("select verified_votes_count from works where id=:w", w=wk_libre) == antes + 1, "voto: suma un voto verificado a la obra")
        check(q1("select token_balance from users where id=:u", u=uid_marco) == saldo, "voto sin propina no mueve Plumas")
        check(voto(M).status_code == 409, "voto: repetido en el mismo capítulo → 409")
        check(q1("select verified_votes_count from works where id=:w", w=wk_libre) == antes + 1, "voto repetido no suma otro voto")
terminar()
