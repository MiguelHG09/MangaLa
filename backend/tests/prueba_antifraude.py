"""
HU-21 (M3): puntaje oficial del torneo 40/35/15/10 y ranking ordenado por ese puntaje.
HU-23 (M6): antifraude del voto: 1 voto por obra al mes por dispositivo; cuarentena para ráfagas desde una
misma IP y para cuentas de menos de 24 horas sin teléfono verificado. Un voto en cuarentena no suma hasta que
el SuperAdmin lo acepta en SA3 (HU-36).
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
"""
import threading
import time

from fastapi.testclient import TestClient

from tests.apoyo import ADMIN_PASSWORD, DEMO_PASSWORD, auth, check, cliente, login, q, q1, terminar

from app import torneo
from app.auth import hash_password
from app.main import app
from app.models import TournamentEnrollment

TS = int(time.time())


def lector(nombre, dias=30):
    """Lector con cuenta de `dias` días de antigüedad (0 = recién creada)."""
    return q1("""insert into users (username, email, password_hash, full_name, birth_date, is_over_16, country_code,
                                   role, status, token_balance, has_mangala_pass, reader_theme_pref, reader_font_size,
                                   reader_font_family, reader_line_height, bio, created_at)
                 values (:u, :e, :pw, 'Lector', '2000-01-01', true, 'HN', 'READER', 'ACTIVE', 0, false,
                         'OLED', 18, 'SANS', 1.5, '', (now() at time zone 'utc') - make_interval(days => :d))
                 returning id""",
              u=f"{nombre}_{TS}", e=f"{nombre}_{TS}@mangala.lat", pw=hash_password(DEMO_PASSWORD), d=dias)


def obra(nombre, perfil, categoria):
    w = q1("""insert into works (author_profile_id, category_id, title, slug, format, reading_dir, age_rating,
                                publication_status, content_warnings, synopsis, cover_url, moderation_status,
                                is_tournament_winner, boost_48h_active, hiatus_active, verified_votes_count,
                                verified_readers_count, created_at, published_at)
              values (:p, :c, :t, :s, 'MANGA_COMIC', 'RTL', 'ATP', 'ONGOING', '[]'::json, 'Sinopsis',
                      '/media/cover.webp', 'PUBLISHED', false, false, false, 0, 0, now(), now()) returning id""",
           p=perfil, c=categoria, t=f"Obra {nombre} {TS}", s=f"obra-{nombre}-{TS}")
    ch = q1("""insert into chapters (work_id, chapter_number, title, requires_tokens, token_cost, novel_content_md,
                                    sha256_authorship_seal, moderation_status, published_at)
               values (:w, 1, 'Cap 1', false, 0, '', '', 'PUBLISHED', now()) returning id""", w=w)
    return w, ch


def inscribir(t, w, votos, lectores, retencion, rating, editorial):
    q("""insert into tournament_enrollments (tournament_id, work_id, verified_votes, verified_readers, retention_rate,
                                            rating_avg, editorial_score, final_score, is_winner, is_disqualified, enrolled_at)
         values (:t, :w, :v, :r, :ret, :rat, :ed, 0, false, false, now())""",
      t=t, w=w, v=votos, r=lectores, ret=retencion, rat=rating, ed=editorial)


def leyo(user_id, chapter_id):
    q("""insert into reading_telemetry (user_id, chapter_id, last_page_read, max_page_reached, total_pages,
                                       scroll_pct, active_seconds, proof_of_read_ok, updated_at)
         values (:u, :c, 10, 10, 10, 100, 60, true, now())""", u=user_id, c=chapter_id)


def inscripcion(t, w):
    return q("select verified_votes, verified_readers, rating_avg, final_score from tournament_enrollments "
             "where tournament_id=:t and work_id=:w", t=t, w=w)[0]


def esperado(votos, lider, lectores, ret, media, minimo, rating, editorial):
    """El puntaje oficial calculado a mano (HU-07.2, DoD-3), para comparar con el del backend."""
    ret_bayes = (lectores * ret + minimo * media) / (lectores + minimo)
    return round(0.40 * 100 * votos / lider + 0.35 * ret_bayes + 0.15 * rating / 5 * 100 + 0.10 * editorial, 1)


with cliente() as c:
    A = auth(login(c, "admin", ADMIN_PASSWORD))
    C = auth(login(c, "carlos_hn"))
    perfil = q1("select id from mangala_profiles where user_id=(select id from users where username='carlos_hn')")
    categoria = q1("select id from categories order by id limit 1")
    t = q1("""insert into tournament_editions (name, slug, league, format, starts_at, ends_at, genre_freeze_at, status,
                                              min_verified_readers, proof_min_scroll_pct, proof_min_seconds,
                                              presale_goal_copies, prize_description, created_at)
              values (:n, :s, 'ABIERTA', 'ALL', now() - interval '10 days', now() + interval '10 days',
                      now() + interval '3 days', 'ACTIVE', 30, 75, 45, 100, 'Prueba', now()) returning id""",
           n=f"Torneo antifraude {TS}", s=f"torneo-antifraude-{TS}")
    w_votos, ch_votos = obra("votos", perfil, categoria)        # muchos votos, retención y rating bajos
    w_calidad, ch_calidad = obra("calidad", perfil, categoria)  # menos votos, mucha retención y rating
    w_pocos, ch_pocos = obra("pocos", perfil, categoria)        # 5 lectores con 100 % de retención
    inscribir(t, w_votos, 100, 120, 50.0, 3.0, 50.0)
    inscribir(t, w_calidad, 60, 400, 95.0, 4.8, 90.0)
    inscribir(t, w_pocos, 5, 5, 100.0, 5.0, 0.0)
    media = (50.0 + 95.0 + 100.0) / 3

    # ======================= HU-21: puntaje oficial =======================
    prueba = TournamentEnrollment(tournament_id=t, work_id=w_votos, verified_votes=50, verified_readers=30,
                                  retention_rate=80.0, rating_avg=4.0, editorial_score=70.0)
    check(torneo.puntaje_oficial(prueba, 100, 60.0, 30) == esperado(50, 100, 30, 80.0, 60.0, 30, 4.0, 70.0) == 63.5,
          "puntaje: 40 % votos vs líder + 35 % retención bayesiana + 15 % rating + 10 % editorial (63.5)")
    check(torneo.puntaje_oficial(prueba, 0, 0.0, 0) == round(0.35 * 80 + 0.15 * 80 + 0.10 * 70, 1),
          "puntaje: sin votos en la edición no divide entre cero")

    r = c.post("/api/admin/jobs/puntajes_torneo/run", headers=A)
    check(r.status_code == 200, "tarea puntajes_torneo: el SuperAdmin la corre al instante" + ("" if r.status_code == 200 else f" → {r.text[:120]}"))
    p_votos, p_calidad, p_pocos = (inscripcion(t, w)[3] for w in (w_votos, w_calidad, w_pocos))
    check(p_votos == esperado(100, 100, 120, 50.0, media, 30, 3.0, 50.0), f"puntaje guardado de la obra con más votos ({p_votos})")
    check(p_calidad == esperado(60, 100, 400, 95.0, media, 30, 4.8, 90.0), f"puntaje guardado de la obra de calidad ({p_calidad})")
    check(p_calidad > p_votos, "puntaje: más retención, rating y evaluación pueden ganarle a más votos")

    r = c.get("/api/reader/tournament", params={"league": "ABIERTA"})
    edicion = next((e for e in r.json()["editions"] if e["id"] == t), None)
    orden = [row["work"]["id"] for row in edicion["ranking"]] if edicion else []
    check(orden[:2] == [w_calidad, w_votos], "M3: el ranking va por puntaje oficial, no solo por votos")
    check(edicion and all("final_score" in row for row in edicion["ranking"]), "M3: cada fila trae su puntaje oficial")

    r = c.get("/api/payments/studio/tournament", headers=C)
    pocos = next((e for e in r.json()["entries"] if e["work"]["id"] == w_pocos), None)
    check(pocos and pocos["components"]["retention_rate"] == 100.0 and pocos["components"]["retention_adjusted"] < 90,
          "W6: con 5 lectores, el 100 % de retención se ajusta hacia la media de la edición (bayesiano)")

    r = c.put(f"/api/admin/tournaments/{t}/enrollments/{w_votos}", headers=A,
              json={"editorial_score": 100, "reason": "Revisión editorial del jurado"})
    check(r.status_code == 200 and inscripcion(t, w_votos)[3] == esperado(100, 100, 120, 50.0, media, 30, 3.0, 100.0),
          "SA3: la evaluación editorial actualiza el puntaje oficial al instante")

    # ======================= HU-23: antifraude del voto =======================
    def votar(user_id, work_id, chapter_id, ip, huella=None, estrellas=4.0):
        leyo(user_id, chapter_id)
        token = login(c, q1("select username from users where id=:u", u=user_id))
        body = {"work_id": work_id, "chapter_id": chapter_id, "stars": estrellas, "review_text": "", "tip_tokens": 0}
        if huella:
            body["device_fingerprint"] = huella
        return c.post("/api/reader/vote", headers={**auth(token), "X-Real-IP": ip}, json=body)

    antes = inscripcion(t, w_calidad)
    uno = lector("af_uno")
    r = votar(uno, w_calidad, ch_calidad, "203.0.113.50", "huella-telefono-1")
    despues = inscripcion(t, w_calidad)
    check(r.status_code == 200 and r.json()["status"] == "vote_recorded", "voto normal: cuenta de inmediato")
    check(despues[0] == antes[0] + 1 and despues[1] == antes[1] + 1, "voto normal: suma un voto y un lector a la inscripción")
    check(despues[2] == round((4.8 * 60 + 4.0) / 61, 2), f"voto normal: el rating promedio incluye el voto nuevo ({despues[2]})")
    check(despues[3] != antes[3], "voto normal: el puntaje oficial se recalcula sin esperar la tarea")

    dos = lector("af_dos")
    r = votar(dos, w_calidad, ch_calidad, "203.0.113.51", "huella-telefono-1")
    check(r.status_code == 409 and "dispositivo" in r.json()["detail"],
          "dispositivo: otra cuenta en el mismo teléfono no puede votar la misma obra este mes → 409")
    r = votar(dos, w_votos, ch_votos, "203.0.113.51", "huella-telefono-1")
    check(r.status_code == 200 and r.json()["status"] == "vote_recorded", "dispositivo: sí puede votar otra obra")

    rafaga = [lector(f"af_rafaga_{i}") for i in range(5)]
    respuestas = [votar(u, w_calidad, ch_calidad, "198.51.100.23", f"huella-rafaga-{i}") for i, u in enumerate(rafaga)]
    check(all(r.status_code == 200 and r.json()["status"] == "vote_recorded" for r in respuestas[:4]),
          "ráfaga: los 4 primeros votos desde la misma IP cuentan")
    obra_antes = q1("select verified_votes_count from works where id=:w", w=w_calidad)
    insc_antes = inscripcion(t, w_calidad)[0]
    quinto = respuestas[4]
    check(quinto.status_code == 200 and quinto.json()["status"] == "vote_quarantined",
          "ráfaga: el 5.º voto en 10 minutos desde la misma IP queda en cuarentena")
    check(q1("select verified_votes_count from works where id=:w", w=w_calidad) == obra_antes and inscripcion(t, w_calidad)[0] == insc_antes,
          "cuarentena: el voto no suma a la obra ni al torneo")
    motivo = q1("select quarantine_reason from tournament_votes_and_reviews where user_id=:u", u=rafaga[4])
    check(motivo and motivo.startswith("Ráfaga"), "cuarentena: guarda el motivo (ráfaga)")
    r = votar(rafaga[4], w_calidad, ch_calidad, "198.51.100.24", "huella-rafaga-4")
    check(r.status_code == 409, "cuarentena: no se puede volver a votar para saltarse la revisión → 409")

    nuevo = lector("af_nuevo", dias=0)
    r = votar(nuevo, w_votos, ch_votos, "192.0.2.10", "huella-nuevo")
    check(r.status_code == 200 and r.json()["status"] == "vote_quarantined" and "revisión" in r.json()["detail"],
          "cuenta nueva sin teléfono verificado: el voto queda en revisión")
    check(q1("select quarantine_reason from tournament_votes_and_reviews where user_id=:u", u=nuevo).startswith("Cuenta nueva"),
          "cuarentena: guarda el motivo (cuenta nueva)")
    con_tel = lector("af_con_tel", dias=0)
    q("""insert into phone_verifications (user_id, phone_e164, code_hash, attempts, expires_at, verified_at, created_at)
         values (:u, :p, 'x', 0, now(), now(), now())""", u=con_tel, p=f"+504{TS % 100000000:08d}")
    r = votar(con_tel, w_votos, ch_votos, "192.0.2.11", "huella-con-tel")
    check(r.status_code == 200 and r.json()["status"] == "vote_recorded", "cuenta nueva con teléfono verificado: el voto cuenta")

    r = c.get(f"/api/admin/tournaments/{t}/quarantine", headers=A)
    pendientes = {v["vote_id"]: v for v in r.json()["votes"]} if r.status_code == 200 else {}
    id_nuevo = q1("select id from tournament_votes_and_reviews where user_id=:u", u=nuevo)
    check(id_nuevo in pendientes and pendientes[id_nuevo]["reason"].startswith("Cuenta nueva"), "SA3: ve el voto en cuarentena con su motivo")
    antes = inscripcion(t, w_votos)
    r = c.post(f"/api/admin/votes/{id_nuevo}/quarantine", headers=A, json={"decision": "ACCEPT", "reason": "Lector legítimo, revisado"})
    despues = inscripcion(t, w_votos)
    check(r.status_code == 200 and despues[0] == antes[0] + 1 and despues[2] != antes[2] and despues[3] != antes[3],
          "SA3: aceptar el voto suma el voto, actualiza el rating y el puntaje oficial")

    # Dos votos al mismo tiempo a obras distintas de la misma edición: ninguno se bloquea con el otro.
    pares = [(lector("af_simul_a"), w_votos, ch_votos), (lector("af_simul_b"), w_pocos, ch_pocos)]
    for uid, _, ch in pares:
        leyo(uid, ch)
    tokens = [login(c, q1("select username from users where id=:u", u=uid)) for uid, _, _ in pares]
    resultados = [None, None]

    def votar_en_hilo(i):
        uid, w, ch = pares[i]
        otro = TestClient(app)  # sin "with": no vuelve a correr el arranque de la app en cada hilo
        resultados[i] = otro.post("/api/reader/vote", headers={**auth(tokens[i]), "X-Real-IP": f"192.0.2.{50 + i}"},
                                  json={"work_id": w, "chapter_id": ch, "stars": 5.0, "review_text": "", "tip_tokens": 0}).status_code

    hilos = [threading.Thread(target=votar_en_hilo, args=(i,)) for i in range(2)]
    [h.start() for h in hilos]
    [h.join(60) for h in hilos]
    check(resultados == [200, 200], f"votos simultáneos a obras distintas del mismo torneo: los dos cuentan ({resultados})")

terminar()
