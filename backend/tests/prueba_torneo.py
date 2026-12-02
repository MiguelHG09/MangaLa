"""
Bloque 2 (HU-21 y HU-23): Inscripción a torneos, control de cupo mensual de votos y vinculación de votos.

Reglas que se comprueban:
- Inscripción (POST /api/works/{work_id}/enroll):
  - 401 si no hay sesión.
  - 404 si la obra no existe.
  - 403 si el usuario no es el autor ni co-autor de la obra.
  - 400 si la obra no está en estado PUBLISHED.
  - 404 si el torneo no existe.
  - 400 si el torneo no está en estado ACTIVE o SCHEDULED.
  - 400 si ya pasó la fecha genre_freeze_at (congelación de catálogo).
  - 400 si el formato no coincide con el del torneo (cuando tournament.format != 'ALL').
  - 400 en liga NOVATOS si la obra ya fue ganadora previa (is_tournament_winner=True).
  - 400 en liga SERIALIZADOS si la obra tiene < 2 capítulos (a menos que sea ONE_SHOT).
  - 409 si la obra ya está inscrita en ese torneo.
  - 201 si cumple todos los requisitos, creando TournamentEnrollment y registrando auditoría.

- Voto y antifraude (POST /api/reader/vote):
  - Control de cupo mensual:
    - Base: 10 votos al mes.
    - Con Pase MangaLa: 13 votos al mes (+3 extra).
    - 403 cuando se alcanza el límite mensual.
    - La respuesta incluye monthly_votes_remaining.
  - Vinculación a torneo:
    - Si la obra compite en un torneo activo, vote.tournament_id se asocia a la edición.
    - Incrementa verified_votes y verified_readers en TournamentEnrollment.
    - 409 si el usuario ya votó por esa obra en esa edición de torneo.
    - Antifraude: registra device_fingerprint, ip_address y views_at_vote.
    - IP real: X-Real-IP (lo escribe el Worker con CF-Connecting-IP); X-Forwarded-For NO se usa.
    - Huella del dispositivo: máximo 200 caracteres.
    - views_at_vote = lecturas verificadas de la obra; el voto NO entrega insignias.

- Inscripción, reglas de liga (HU-07.1, DoD-2):
  - Una obra ganadora no vuelve a inscribirse en ninguna liga.
  - Liga Novatos: primera obra del autor o sus primeros 3 meses como Mangala.

- Cierre del torneo (SA3 certifica al ganador → app/torneo.py):
  - Top 3 con posición final (la ganadora certificada va primero).
  - Insignia "Cazatalentos Oficial de [Obra]" para quien votó una obra del Top 3 con < 100 lecturas;
    no cuentan los votos en cuarentena ni las obras fuera del Top 3; nunca se duplica.

- Consulta de Torneo (GET /api/reader/tournament):
  - Sin token: respuesta estándar con phase y editions (sin user_vote_status).
  - Con token de usuario: incluye user_vote_status (monthly_limit, monthly_used, monthly_remaining, has_pass).
"""
import os

os.environ.setdefault("JWT_SECRET", "x" * 48)
os.environ.setdefault("SEED_ADMIN_PASSWORD", "AdminSecreta-123")
os.environ.setdefault("SEED_DEMO_PASSWORD", "DemoSecreta-456")

from datetime import datetime
from sqlmodel import Session
from starlette.requests import Request as StarletteRequest
from tests.apoyo import ADMIN_PASSWORD, auth, check, cliente, login, q, q1, terminar
from app import torneo
from app.auth import hash_password
from app.database import engine
from app.models import TournamentEdition
from app.routers.reader_router import _client_ip

def insertar_obra(slug, title, profile_id, cat_id, fmt="MANGA_COMIC"):
    return q1("""insert into works (author_profile_id, category_id, title, slug, format, reading_dir, age_rating,
                                   publication_status, content_warnings, synopsis, cover_url, moderation_status,
                                   is_tournament_winner, boost_48h_active, hiatus_active, verified_votes_count,
                                   verified_readers_count, created_at, published_at)
                 values (:p, :c, :t, :s, :fmt, 'RTL', 'ATP', 'ONGOING', '[]'::json, 'Sinopsis',
                         '/media/cover.webp', 'PUBLISHED', false, true, false, 0, 0, now(), now()) returning id""",
              p=profile_id, c=cat_id, t=title, s=slug, fmt=fmt)

def insertar_capitulo(work_id, num, title):
    return q1("""insert into chapters (work_id, chapter_number, title, requires_tokens, token_cost,
                                       novel_content_md, sha256_authorship_seal, moderation_status, published_at)
                 values (:w, :n, :t, false, 0, '', '', 'PUBLISHED', now()) returning id""",
              w=work_id, n=num, t=title)

def insertar_lector(username, email, has_pass=False):
    return q1("""insert into users (username, email, password_hash, full_name, birth_date, is_over_16,
                                   country_code, role, status, token_balance, has_mangala_pass,
                                   reader_theme_pref, reader_font_size, reader_font_family, reader_line_height, bio, created_at)
                 values (:u, :e, :pw, 'Lector Test', '2000-01-01', true,
                         'HN', 'READER', 'ACTIVE', 50, :hp,
                         'OLED', 18, 'SANS', 1.5, '', now() - interval '30 days') returning id""",
              u=username, e=email, pw=hash_password("DemoSecreta-456"), hp=has_pass)

with cliente() as c:
    M = auth(login(c, "marco_lector"))
    J = auth(login(c, "joven_lector"))
    P = auth(login(c, "prueba"))
    C = auth(login(c, "carlos_hn"))
    E = auth(login(c, "elena_gt"))
    S = auth(login(c, "sofia_sv"))

    # =========================================================================
    # PARTE 1: INSCRIPCIÓN DE OBRAS AL TORNEO (POST /api/works/{id}/enroll)
    # =========================================================================
    wk_nahual = q1("select id from works where slug='el-ultimo-nahual'")
    wk_cronicas = q1("select id from works where slug='cronicas-de-copan'")
    wk_morazan = q1("select id from works where slug='ecos-del-morazan'")
    wk_cadejo = q1("select id from works where slug='la-leyenda-del-cadejo-negro'")  # IN_REVIEW

    tour_serializados = q1("select id from tournament_editions where slug like '%serializados%'")
    tour_novatos = q1("select id from tournament_editions where slug like '%novatos%'")

    # 1.1 Sin sesión -> 401
    check(c.post(f"/api/works/{wk_morazan}/enroll", json={"tournament_id": tour_novatos}).status_code == 401,
          "inscripción: sin sesión → 401")

    # 1.2 Obra inexistente -> 404
    check(c.post("/api/works/99999999/enroll", headers=C, json={"tournament_id": tour_novatos}).status_code == 404,
          "inscripción: obra inexistente → 404")

    # 1.3 No autor ni coautor -> 403 (marco_lector es lector, no autor de morazan)
    check(c.post(f"/api/works/{wk_morazan}/enroll", headers=M, json={"tournament_id": tour_novatos}).status_code == 403,
          "inscripción: usuario que no es autor ni coautor → 403")

    # 1.4 Obra no publicada (IN_REVIEW) -> 400
    check(c.post(f"/api/works/{wk_cadejo}/enroll", headers=C, json={"tournament_id": tour_novatos}).status_code == 400,
          "inscripción: obra en moderación/borrador no publicada → 400")

    # 1.5 Torneo inexistente -> 404
    check(c.post(f"/api/works/{wk_morazan}/enroll", headers=C, json={"tournament_id": 99999999}).status_code == 404,
          "inscripción: torneo inexistente → 404")

    # 1.6 Torneo cerrado -> 400
    q("update tournament_editions set status='CLOSED' where id=:t", t=tour_novatos)
    check(c.post(f"/api/works/{wk_morazan}/enroll", headers=C, json={"tournament_id": tour_novatos}).status_code == 400,
          "inscripción: torneo cerrado → 400")
    q("update tournament_editions set status='ACTIVE' where id=:t", t=tour_novatos)

    # 1.7 Congelación de catálogo vencida -> 400
    freeze_original = q1("select genre_freeze_at from tournament_editions where id=:t", t=tour_novatos)
    q("update tournament_editions set genre_freeze_at=now() - interval '1 hour' where id=:t", t=tour_novatos)
    check(c.post(f"/api/works/{wk_morazan}/enroll", headers=C, json={"tournament_id": tour_novatos}).status_code == 400,
          "inscripción: periodo de congelación vencido → 400")
    q("update tournament_editions set genre_freeze_at=:f where id=:t", t=tour_novatos, f=freeze_original)

    # 1.8 Regla de formato del torneo
    fmt_original = q1("select format from tournament_editions where id=:t", t=tour_novatos)
    q("update tournament_editions set format='WEBTOON_VERTICAL' where id=:t", t=tour_novatos)
    check(c.post(f"/api/works/{wk_morazan}/enroll", headers=C, json={"tournament_id": tour_novatos}).status_code == 400,
          "inscripción: incompatibilidad de formato con el torneo → 400")
    q("update tournament_editions set format=:fmt where id=:t", t=tour_novatos, fmt=fmt_original)

    # 1.9 Regla de liga NOVATOS: rechaza obras que ya fueron ganadoras previas (is_tournament_winner=True)
    check(c.post(f"/api/works/{wk_nahual}/enroll", headers=P, json={"tournament_id": tour_novatos}).status_code == 400,
          "inscripción: Liga Novatos rechaza obra ganadora previa → 400")
    check(c.post(f"/api/works/{wk_nahual}/enroll", headers=P, json={"tournament_id": tour_serializados}).status_code == 400,
          "inscripción: una obra que ya ganó no vuelve a inscribirse en ninguna liga → 400")

    # 1.10 Regla de liga SERIALIZADOS: exige >= 2 capítulos (a menos que sea ONE_SHOT)
    ts = int(datetime.utcnow().timestamp())
    pid_carlos = q1("select id from mangala_profiles where user_id=(select id from users where username='carlos_hn')")
    cat1 = q1("select id from categories limit 1")
    w_un_cap = insertar_obra(f"obra-un-cap-{ts}", "Obra Un Cap", pid_carlos, cat1)
    ch_single = insertar_capitulo(w_un_cap, 1, "Cap 1")

    check(c.post(f"/api/works/{w_un_cap}/enroll", headers=C, json={"tournament_id": tour_serializados}).status_code == 400,
          "inscripción: Liga Serializados rechaza obra con menos de 2 capítulos → 400")

    # Agregar segundo capítulo para que califique a Serializados
    insertar_capitulo(w_un_cap, 2, "Cap 2")

    # 1.11 Inscripción válida en SERIALIZADOS -> 201
    r_enroll = c.post(f"/api/works/{w_un_cap}/enroll", headers=C, json={"tournament_id": tour_serializados})
    check(r_enroll.status_code == 201 and r_enroll.json()["status"] == "enrolled",
          "inscripción: exitosa para obra válida → 201")

    # Comprobar en base de datos
    enr_row = q("select verified_votes, verified_readers from tournament_enrollments where tournament_id=:t and work_id=:w",
                t=tour_serializados, w=w_un_cap)
    check(bool(enr_row) and enr_row[0][0] == 0 and enr_row[0][1] == 0,
          "inscripción: registro TournamentEnrollment creado con 0 votos y 0 lectores")

    # Auditoría registrada
    check(q1("select count(*) from security_audit_logs where action='TOURNAMENT_WORK_ENROLLED' and actor_user_id=(select id from users where username='carlos_hn')") >= 1,
          "inscripción: evento registrado en security_audit_logs")

    # 1.12 Inscripción duplicada en el mismo torneo -> 409
    check(c.post(f"/api/works/{w_un_cap}/enroll", headers=C, json={"tournament_id": tour_serializados}).status_code == 409,
          "inscripción: repetida en el mismo torneo → 409")

    # 1.13 Liga Novatos: primera obra del autor o sus primeros 3 meses como Mangala (HU-07.1, DoD-2)
    w_nov = insertar_obra(f"obra-novato-{ts}", "Obra Novato", pid_carlos, cat1)
    insertar_capitulo(w_nov, 1, "Cap 1")
    check(c.post(f"/api/works/{w_nov}/enroll", headers=C, json={"tournament_id": tour_novatos}).status_code == 201,
          "Liga Novatos: autor en sus primeros 3 meses → 201 aunque ya tenga otras obras")
    alta_carlos = q1("select created_at from mangala_profiles where id=:p", p=pid_carlos)
    q("update mangala_profiles set created_at=now() - interval '120 days' where id=:p", p=pid_carlos)
    w_nov2 = insertar_obra(f"obra-novato-2-{ts}", "Obra Novato 2", pid_carlos, cat1)
    insertar_capitulo(w_nov2, 1, "Cap 1")
    r_nov2 = c.post(f"/api/works/{w_nov2}/enroll", headers=C, json={"tournament_id": tour_novatos})
    check(r_nov2.status_code == 400 and "Liga Novatos" in r_nov2.json()["detail"],
          "Liga Novatos: autor con más de 3 meses y obras anteriores publicadas → 400")
    q("update works set created_at=now() - interval '1 day' where author_profile_id=:p and id<>:w and moderation_status='PUBLISHED'",
      p=pid_carlos, w=w_nov2)
    q("update works set created_at=now() - interval '2 days' where id=:w", w=w_nov2)
    check(c.post(f"/api/works/{w_nov2}/enroll", headers=C, json={"tournament_id": tour_novatos}).status_code == 201,
          "Liga Novatos: la primera obra del autor sí entra aunque el autor tenga más de 3 meses")
    q("update mangala_profiles set created_at=:f where id=:p", p=pid_carlos, f=alta_carlos)

    # =========================================================================
    # PARTE 2: VOTO VERIFICADO, CUPO MENSUAL Y VINCULACIÓN (POST /api/reader/vote)
    # =========================================================================
    # Preparar telemetría Proof-of-Read para marco_lector en ch_single
    uid_marco = q1("select id from users where username='marco_lector'")
    q("delete from reading_telemetry where user_id=:u and chapter_id=:c", u=uid_marco, c=ch_single)
    q("""insert into reading_telemetry (user_id, chapter_id, last_page_read, max_page_reached, total_pages,
                                       scroll_pct, active_seconds, proof_of_read_ok, updated_at)
         values (:u, :c, 10, 10, 10, 100, 60, true, now())""",
      u=uid_marco, c=ch_single)

    # 2.1 Voto vinculado a torneo activo
    enr_votes_antes = q1("select verified_votes from tournament_enrollments where tournament_id=:t and work_id=:w",
                         t=tour_serializados, w=w_un_cap)
    enr_readers_antes = q1("select verified_readers from tournament_enrollments where tournament_id=:t and work_id=:w",
                           t=tour_serializados, w=w_un_cap)

    # Antifraude: la huella del dispositivo tiene un largo máximo (no se guarda nada si se pasa)
    r_huella = c.post("/api/reader/vote", headers=M, json={"work_id": w_un_cap, "chapter_id": ch_single, "stars": 5.0,
                                                           "device_fingerprint": "F" * 201})
    check(r_huella.status_code == 400 and q1("select count(*) from tournament_votes_and_reviews where user_id=:u and chapter_id=:c",
                                            u=uid_marco, c=ch_single) == 0,
          "antifraude: huella del dispositivo de más de 200 caracteres → 400 y no se guarda el voto")

    # Antifraude: X-Real-IP (lo escribe el Worker) manda; X-Forwarded-For lo puede inventar el celular
    def req(headers, client=("10.0.0.9", 1234)):
        return StarletteRequest({"type": "http", "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
                                 "client": client})
    check(_client_ip(req({"X-Forwarded-For": "6.6.6.6"})) == "10.0.0.9",
          "antifraude: la IP no se toma de X-Forwarded-For (el cliente lo puede falsificar)")
    check(_client_ip(req({"X-Real-IP": "203.0.113.7", "X-Forwarded-For": "6.6.6.6"})) == "203.0.113.7",
          "antifraude: la IP sale de X-Real-IP, que el Worker escribe con CF-Connecting-IP")

    r_vote = c.post("/api/reader/vote", headers={**M, "X-Real-IP": "203.0.113.7", "X-Forwarded-For": "6.6.6.6"}, json={
        "work_id": w_un_cap,
        "chapter_id": ch_single,
        "stars": 5.0,
        "review_text": "Excelente obra para el torneo",
        "has_spoilers": False,
        "tip_tokens": 0,
        "device_fingerprint": "fp-test-marco-12345",
    })
    check(r_vote.status_code == 200 and r_vote.json()["tournament_id"] == tour_serializados,
          "voto: vinculado automáticamente al torneo activo de la obra")
    check("monthly_votes_remaining" in r_vote.json(),
          "voto: respuesta incluye monthly_votes_remaining")

    # Comprobar incremento en TournamentEnrollment
    enr_votes_despues = q1("select verified_votes from tournament_enrollments where tournament_id=:t and work_id=:w",
                          t=tour_serializados, w=w_un_cap)
    enr_readers_despues = q1("select verified_readers from tournament_enrollments where tournament_id=:t and work_id=:w",
                            t=tour_serializados, w=w_un_cap)
    check(enr_votes_despues == enr_votes_antes + 1, "voto: incrementa verified_votes en la inscripción del torneo")
    check(enr_readers_despues == enr_readers_antes + 1, "voto: incrementa verified_readers en la inscripción del torneo")

    # Antifraude comprobado en BD
    vote_record = q("""select device_fingerprint, views_at_vote, tournament_id, ip_address
                       from tournament_votes_and_reviews where user_id=:u and chapter_id=:c""",
                    u=uid_marco, c=ch_single)[0]
    check(vote_record[0] == "fp-test-marco-12345" and vote_record[2] == tour_serializados,
          "voto: guarda device_fingerprint y tournament_id")
    check(vote_record[3] == "203.0.113.7", "voto: guarda la IP real (X-Real-IP), no la de X-Forwarded-For")
    check(vote_record[1] == q1("select verified_readers_count from works where id=:w", w=w_un_cap),
          "voto: views_at_vote guarda las lecturas verificadas de la obra al votar")

    # La insignia Cazatalentos NO se entrega al votar: se decide al cierre del torneo (Parte 4)
    has_cazatalentos = q1("select count(*) from user_badges where user_id=:u and badge_code='CAZATALENTOS'", u=uid_marco)
    check(has_cazatalentos == 0, "Cazatalentos: votar no entrega la insignia (se decide al cierre, Top 3)")

    # 2.2 Antifraude: máximo 1 voto por obra en la misma edición mensual del torneo
    ch3 = insertar_capitulo(w_un_cap, 3, "Cap 3")
    q("""insert into reading_telemetry (user_id, chapter_id, last_page_read, max_page_reached, total_pages,
                                       scroll_pct, active_seconds, proof_of_read_ok, updated_at)
         values (:u, :c, 10, 10, 10, 100, 60, true, now())""", u=uid_marco, c=ch3)

    r_vote_dupl_tour = c.post("/api/reader/vote", headers=M, json={
        "work_id": w_un_cap,
        "chapter_id": ch3,
        "stars": 4.5,
        "review_text": "Segundo voto en la misma obra y torneo",
    })
    check(r_vote_dupl_tour.status_code == 409,
          "voto antifraude: rechaza segundo voto para la misma obra en el mismo torneo → 409")

    # 2.3 Control de cupo mensual de votos
    u_cupo_id = insertar_lector(f"lector_cupo_{ts}", f"cupo_{ts}@mangala.lat", has_pass=False)
    L_cupo = auth(login(c, f"lector_cupo_{ts}", "DemoSecreta-456"))

    # El límite sin pase es 10 (VOTES_PER_MONTH). Llenamos 9 votos ficticios en el mes actual
    now = datetime.utcnow()
    for i in range(1, 10):
        dummy_wk = insertar_obra(f"dummy-work-{i}-{ts}", f"Dummy Work {i}", pid_carlos, cat1)
        dummy_ch = insertar_capitulo(dummy_wk, 1, "Cap 1")
        q("""insert into tournament_votes_and_reviews (user_id, work_id, chapter_id, stars, review_text,
                                                      has_spoilers, tip_tokens, likes_count, is_hidden_by_admin,
                                                      views_at_vote, is_quarantined, created_at)
             values (:u, :w, :c, 5.0, 'Voto dummy', false, 0, 0, false, 0, false, now())""",
          u=u_cupo_id, w=dummy_wk, c=dummy_ch)

    # Ahora tiene 9 votos emitidos. El voto 10 debe ser permitido
    w10 = insertar_obra(f"obra-diez-{ts}", "Obra Diez", pid_carlos, cat1)
    ch10 = insertar_capitulo(w10, 1, "Cap 1")
    q("""insert into reading_telemetry (user_id, chapter_id, last_page_read, max_page_reached, total_pages,
                                       scroll_pct, active_seconds, proof_of_read_ok, updated_at)
         values (:u, :c, 10, 10, 10, 100, 60, true, now())""", u=u_cupo_id, c=ch10)

    r_10 = c.post("/api/reader/vote", headers=L_cupo, json={"work_id": w10, "chapter_id": ch10, "stars": 5.0})
    check(r_10.status_code == 200 and r_10.json()["monthly_votes_remaining"] == 0,
          "cupo mensual: voto #10 permitido y agota cupo (quedan 0)")

    # El voto 11 sin pase debe ser rechazado con 403
    w11 = insertar_obra(f"obra-once-{ts}", "Obra Once", pid_carlos, cat1)
    ch11 = insertar_capitulo(w11, 1, "Cap 1")
    q("""insert into reading_telemetry (user_id, chapter_id, last_page_read, max_page_reached, total_pages,
                                       scroll_pct, active_seconds, proof_of_read_ok, updated_at)
         values (:u, :c, 10, 10, 10, 100, 60, true, now())""", u=u_cupo_id, c=ch11)

    r_11 = c.post("/api/reader/vote", headers=L_cupo, json={"work_id": w11, "chapter_id": ch11, "stars": 5.0})
    check(r_11.status_code == 403 and "límite mensual de votos" in r_11.json()["detail"],
          "cupo mensual: voto #11 rechazado con 403 por agotar límite de 10")

    # Activar Pase MangaLa al usuario -> obtiene +3 votos (límite 13)
    q("""insert into subscriptions (user_id, plan, status, price_usd, sales_channel, started_at, current_period_end, created_at)
         values (:u, 'PASE_LECTOR', 'ACTIVE', 2.99, 'WEB', now(), now() + interval '30 days', now())""", u=u_cupo_id)
    q("update users set has_mangala_pass=true where id=:u", u=u_cupo_id)
    r_11_con_pase = c.post("/api/reader/vote", headers=L_cupo, json={"work_id": w11, "chapter_id": ch11, "stars": 5.0})
    check(r_11_con_pase.status_code == 200 and r_11_con_pase.json()["monthly_votes_remaining"] == 2,
          "cupo mensual: Pase MangaLa otorga 3 votos extra (voto #11 aceptado, quedan 2)")

    # =========================================================================
    # PARTE 3: CONSULTA DEL TORNEO (GET /api/reader/tournament)
    # =========================================================================
    # 3.1 Consulta anónima
    r_anon = c.get("/api/reader/tournament")
    check(r_anon.status_code == 200 and "editions" in r_anon.json() and "user_vote_status" not in r_anon.json(),
          "torneo consulta: visitante anónimo no recibe user_vote_status")

    # 3.2 Consulta autenticada con lector
    r_auth = c.get("/api/reader/tournament", headers=L_cupo)
    check(r_auth.status_code == 200 and "user_vote_status" in r_auth.json(),
          "torneo consulta: lector autenticado recibe user_vote_status")
    uvs = r_auth.json()["user_vote_status"]
    check(uvs["monthly_limit"] == 13 and uvs["monthly_used"] == 11 and uvs["monthly_remaining"] == 2 and uvs["has_pass"] is True,
          "torneo consulta: datos de cupo mensual exactos (límite 13, usados 11, restantes 2, has_pass=True)")

    # =========================================================================
    # PARTE 4: CIERRE DEL TORNEO E INSIGNIA CAZATALENTOS (SA3 → app/torneo.py)
    # =========================================================================
    A = auth(login(c, "admin", ADMIN_PASSWORD))
    t4 = q1("""insert into tournament_editions (name, slug, league, format, starts_at, ends_at, genre_freeze_at, status,
                                               min_verified_readers, proof_min_scroll_pct, proof_min_seconds,
                                               presale_goal_copies, prize_description, created_at)
               values ('Torneo de Prueba de Cierre', :s, 'ABIERTA', 'ALL', now() - interval '20 days',
                       now() + interval '5 days', now() - interval '1 day', 'ACTIVE', 30, 75, 45, 100, 'Prueba', now())
               returning id""", s=f"torneo-cierre-{ts}")
    obras4 = {}
    for clave, score in (("gana", 50), ("segunda", 90), ("tercera", 80), ("cuarta", 70)):
        w = insertar_obra(f"cierre-{clave}-{ts}", f"Obra {clave} {ts}", pid_carlos, cat1)
        obras4[clave] = (w, insertar_capitulo(w, 1, "Cap 1"))
        q("""insert into tournament_enrollments (tournament_id, work_id, verified_votes, verified_readers, retention_rate,
                                                rating_avg, editorial_score, final_score, is_winner, is_disqualified, enrolled_at)
             values (:t, :w, 10, 40, 80, 4.5, 80, :sc, false, false, now())""", t=t4, w=w, sc=score)
    votantes = {n: insertar_lector(f"cazador_{n}_{ts}", f"cazador_{n}_{ts}@mangala.lat") for n in ("uno", "dos", "tres", "cuatro")}

    def voto_directo(user, clave, lecturas, cuarentena=False):
        w, ch = obras4[clave]
        q("""insert into tournament_votes_and_reviews (user_id, work_id, chapter_id, tournament_id, stars, review_text,
                                                      has_spoilers, tip_tokens, likes_count, is_hidden_by_admin,
                                                      views_at_vote, is_quarantined, created_at)
             values (:u, :w, :c, :t, 5.0, '', false, 0, 0, false, :v, :qq, now())""",
          u=votantes[user], w=w, c=ch, t=t4, v=lecturas, qq=cuarentena)

    voto_directo("uno", "gana", 12)                     # temprano + ganadora → insignia
    voto_directo("uno", "cuarta", 5)                    # temprano, pero la obra quedó 4.ª → nada
    voto_directo("dos", "segunda", 150)                 # la obra ya tenía 150 lecturas → nada
    voto_directo("tres", "tercera", 40, cuarentena=True)  # voto en cuarentena → nada
    voto_directo("cuatro", "tercera", 99)               # temprano + Top 3 → insignia

    r_cierre = c.post(f"/api/admin/tournaments/{t4}/declare-winner", headers=A,
                      json={"winner_work_id": obras4["gana"][0], "force_early_close": True})
    check(r_cierre.status_code == 200 and r_cierre.json()["cazatalentos_awarded"] == 2,
          "cierre: SA3 certifica al ganador y entrega 2 insignias Cazatalentos" + ("" if r_cierre.status_code == 200 else f" → {r_cierre.text[:150]}"))

    def insignias(user):
        return [r[0] for r in q("select badge_title from user_badges where user_id=:u and badge_code='CAZATALENTOS'", u=votantes[user])]
    check(insignias("uno") == [f"Cazatalentos Oficial de Obra gana {ts}"],
          "Cazatalentos: título por obra y solo por la obra del Top 3 (no por la 4.ª)")
    check(insignias("dos") == [], "Cazatalentos: no se entrega si la obra ya tenía 100 lecturas o más")
    check(insignias("tres") == [], "Cazatalentos: un voto en cuarentena no cuenta")
    check(insignias("cuatro") == [f"Cazatalentos Oficial de Obra tercera {ts}"], "Cazatalentos: también para la 3.ª del Top")
    rangos = dict(q("select work_id, final_rank from tournament_enrollments where tournament_id=:t", t=t4))
    check([rangos[obras4[k][0]] for k in ("gana", "segunda", "tercera", "cuarta")] == [1, 2, 3, None],
          "cierre: posición final del Top 3 (la ganadora certificada va primero)")
    with Session(engine) as s4:
        repetidas = torneo.otorgar_cazatalentos(s4, s4.get(TournamentEdition, t4))
        s4.commit()
    check(repetidas == 0 and len(insignias("uno")) == 1, "Cazatalentos: correr el cierre otra vez no duplica insignias")

terminar()
