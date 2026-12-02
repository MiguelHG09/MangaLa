"""
HU-08 (W6): desglose del puntaje del torneo para el autor.
HU-36 (SA3): revisar votos en cuarentena (aceptar → cuenta; rechazar → no cuenta y su reseña se oculta).
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
"""
from tests.apoyo import ADMIN_PASSWORD, DEMO_PASSWORD, auth, check, cliente, login, q, q1, terminar

from app.auth import hash_password


def crear_lector(username):
    return q1("""insert into users (username, email, password_hash, full_name, birth_date, is_over_16, country_code,
                                   role, status, token_balance, has_mangala_pass, reader_theme_pref, reader_font_size,
                                   reader_font_family, reader_line_height, bio, created_at)
                 values (:u, :e, :pw, 'Lector', '2000-01-01', true, 'HN', 'READER', 'ACTIVE', 0, false,
                         'OLED', 18, 'SANS', 1.5, '', now()) returning id""",
              u=username, e=f"{username}@mangala.lat", pw=hash_password(DEMO_PASSWORD))


def voto_en_cuarentena(user_id, work_id, tournament_id, review, ip="198.51.100.7"):
    chapter = q1("select id from chapters where work_id=:w order by chapter_number limit 1", w=work_id)
    return q1("""insert into tournament_votes_and_reviews (user_id, work_id, chapter_id, tournament_id, stars, review_text,
                                                          has_spoilers, tip_tokens, likes_count, is_hidden_by_admin,
                                                          ip_address, views_at_vote, is_quarantined, created_at)
                 values (:u, :w, :c, :t, 5.0, :r, false, 0, 0, false, :ip, 500, true, now()) returning id""",
              u=user_id, w=work_id, c=chapter, t=tournament_id, r=review, ip=ip)


with cliente() as c:
    A = auth(login(c, "admin", ADMIN_PASSWORD))
    P = auth(login(c, "prueba"))
    M = auth(login(c, "marco_lector"))

    # ======================= HU-08: desglose del puntaje en W6 =======================
    check(c.get("/api/payments/studio/tournament").status_code == 401, "W6 puntaje: sin sesión → 401")
    r = c.get("/api/payments/studio/tournament", headers=M)
    check(r.status_code == 200 and r.json()["entries"] == [], "W6 puntaje: un lector sin perfil Mangala no tiene entradas")
    r = c.get("/api/payments/studio/tournament", headers=P)
    datos = r.json()
    check(r.status_code == 200 and sum(datos["weights"].values()) == 100, "W6 puntaje: pesos oficiales 40/35/15/10 (suman 100)")
    nahual = next((e for e in datos["entries"] if e["work"]["title"] == "El Último Nahual"), None)
    check(nahual is not None, "W6 puntaje: el autor ve su obra inscrita en el torneo")
    if nahual:
        comp = nahual["components"]
        check({"verified_votes", "leader_votes", "votes_pct_of_leader", "retention_rate", "rating_avg", "editorial_score"} <= set(comp),
              "W6 puntaje: trae los 4 componentes del puntaje")
        check(0 <= comp["votes_pct_of_leader"] <= 100 and comp["verified_votes"] <= comp["leader_votes"],
              "W6 puntaje: votos comparados con el líder de su edición")
        check(isinstance(nahual["position"], int) and nahual["position"] >= 1 and nahual["competitors"] >= nahual["position"],
              "W6 puntaje: posición en la liga")
        check(isinstance(nahual["meets_min_readers"], bool), "W6 puntaje: dice si ya llega al mínimo de lectores verificados")
    otras = q1("""select count(*) from tournament_enrollments te join works w on w.id=te.work_id
                  join mangala_profiles mp on mp.id=w.author_profile_id join users u on u.id=mp.user_id
                  where u.username<>'prueba'""")
    ajenas = [e for e in datos["entries"] if e["work"]["title"] not in
              [row[0] for row in q("""select w.title from works w join mangala_profiles mp on mp.id=w.author_profile_id
                                       join users u on u.id=mp.user_id where u.username='prueba'
                                       union select w.title from works w join smart_split_contracts s on s.work_id=w.id
                                       join mangala_profiles mp on mp.id=s.collaborator_author_id join users u on u.id=mp.user_id
                                       where u.username='prueba'""")]]
    check(otras > 0 and ajenas == [], "W6 puntaje: el autor no ve el puntaje de obras ajenas")
    tour_nahual = q1("select te.tournament_id from tournament_enrollments te join works w on w.id=te.work_id where w.slug='el-ultimo-nahual'")
    q("update tournament_enrollments set is_disqualified=true where tournament_id=:t and work_id=(select id from works where slug='el-ultimo-nahual')", t=tour_nahual)
    r = c.get("/api/payments/studio/tournament", headers=P)
    desc = next(e for e in r.json()["entries"] if e["work"]["title"] == "El Último Nahual")
    check(desc["is_disqualified"] is True and desc["position"] is None, "W6 puntaje: obra descalificada sin posición")
    q("update tournament_enrollments set is_disqualified=false where tournament_id=:t and work_id=(select id from works where slug='el-ultimo-nahual')", t=tour_nahual)

    # ======================= HU-36: votos en cuarentena =======================
    obra = q1("select id from works where slug='el-ultimo-nahual'")
    torneo = tour_nahual
    q("update tournament_editions set status='ACTIVE' where id=:t", t=torneo)
    sospechoso = crear_lector("lector_rafaga_1")
    otro = crear_lector("lector_rafaga_2")
    v1 = voto_en_cuarentena(sospechoso, obra, torneo, "Reseña de ráfaga uno")
    v2 = voto_en_cuarentena(otro, obra, torneo, "Reseña de ráfaga dos")
    votos_obra = q1("select verified_votes_count from works where id=:w", w=obra)
    votos_insc = q1("select verified_votes from tournament_enrollments where tournament_id=:t and work_id=:w", t=torneo, w=obra)

    check(c.get(f"/api/admin/tournaments/{torneo}/quarantine", headers=P).status_code == 403, "cuarentena: solo el SuperAdmin → 403")
    r = c.get(f"/api/admin/tournaments/{torneo}/quarantine", headers=A)
    filas = {f["vote_id"]: f for f in r.json()["votes"]}
    check(r.status_code == 200 and r.json()["pending"] >= 2 and filas[v1]["status"] == "PENDING"
          and filas[v1]["votes_from_same_ip"] >= 2 and filas[v1]["voter"] == "lector_rafaga_1",
          "cuarentena: lista los votos pendientes con IP, ráfaga desde la misma IP y lector")
    lista = next(t for t in c.get("/api/admin/tournaments", headers=A).json() if t["tournament"]["id"] == torneo)
    check(lista["quarantine_pending"] >= 2, "SA3: cada torneo dice cuántos votos esperan revisión")
    resenas = [x["review_text"] for x in c.get(f"/api/works/{obra}/reviews").json()["reviews"]]
    check("Reseña de ráfaga uno" not in resenas, "cuarentena: la reseña no se ve mientras el voto espera revisión")

    check(c.post(f"/api/admin/votes/{v1}/quarantine", headers=A, json={"decision": "QUIZAS", "reason": "x"}).status_code == 400,
          "cuarentena: decisión inválida → 400")
    check(c.post(f"/api/admin/votes/{v1}/quarantine", headers=A, json={"decision": "ACCEPT", "reason": ""}).status_code == 400,
          "cuarentena: exige motivo → 400")
    r = c.post(f"/api/admin/votes/{v1}/quarantine", headers=A, json={"decision": "ACCEPT", "reason": "Lector real, misma red de la universidad"})
    check(r.status_code == 200 and r.json()["status"] == "accepted", "cuarentena: aceptar un voto → 200")
    check(q1("select verified_votes_count from works where id=:w", w=obra) == votos_obra + 1
          and q1("select verified_votes from tournament_enrollments where tournament_id=:t and work_id=:w", t=torneo, w=obra) == votos_insc + 1,
          "cuarentena: al aceptarlo suma a la obra y a la inscripción del torneo")
    check("Reseña de ráfaga uno" in [x["review_text"] for x in c.get(f"/api/works/{obra}/reviews").json()["reviews"]],
          "cuarentena: al aceptarlo su reseña ya se ve")
    check(c.post(f"/api/admin/votes/{v1}/quarantine", headers=A, json={"decision": "REJECT", "reason": "otra vez"}).status_code == 409,
          "cuarentena: un voto ya aceptado no se vuelve a revisar → 409")

    r = c.post(f"/api/admin/votes/{v2}/quarantine", headers=A, json={"decision": "REJECT", "reason": "Cuenta creada para inflar votos"})
    check(r.status_code == 200 and r.json()["status"] == "rejected", "cuarentena: rechazar un voto → 200")
    check(q1("select verified_votes_count from works where id=:w", w=obra) == votos_obra + 1
          and q1("select is_hidden_by_admin from tournament_votes_and_reviews where id=:v", v=v2) is True,
          "cuarentena: el rechazado no suma y su reseña queda oculta")
    check(c.post(f"/api/admin/votes/{v2}/quarantine", headers=A, json={"decision": "ACCEPT", "reason": "x"}).status_code == 409,
          "cuarentena: un voto rechazado no se puede aceptar después → 409")
    normal = q1("select id from tournament_votes_and_reviews where is_quarantined=false limit 1")
    check(c.post(f"/api/admin/votes/{normal}/quarantine", headers=A, json={"decision": "ACCEPT", "reason": "x"}).status_code == 409,
          "cuarentena: un voto normal no está en cuarentena → 409")
    check(q1("select count(*) from security_audit_logs where action in ('VOTE_QUARANTINE_ACCEPTED','VOTE_QUARANTINE_REJECTED')") == 2,
          "cuarentena: cada decisión queda en la bitácora")

    v3 = voto_en_cuarentena(crear_lector("lector_rafaga_3"), obra, torneo, "Tarde")
    q("update tournament_editions set status='CLOSED' where id=:t", t=torneo)
    check(c.post(f"/api/admin/votes/{v3}/quarantine", headers=A, json={"decision": "ACCEPT", "reason": "x"}).status_code == 409,
          "cuarentena: con el torneo cerrado ya no se revisa → 409")

terminar()
