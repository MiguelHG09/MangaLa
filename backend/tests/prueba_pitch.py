"""Prueba de la historia del pitch (app/demo_pitch.py): Laura, Rebeca, Diego y Cenizas de Copán."""
from sqlmodel import Session

from tests.apoyo import ADMIN_PASSWORD, auth, check, cliente, login, q, q1, terminar

from app import demo_pitch
from app.database import engine


def cargar(fase):
    with Session(engine) as s:
        r = demo_pitch.load(s, fase)
        s.commit()
        return r


with cliente() as c:
    A = auth(login(c, "admin", ADMIN_PASSWORD))

    # ======================= Fase "torneo" =======================
    r1 = cargar("torneo")
    ganancias = q1("select count(*) from creator_earnings e join works w on w.id=e.work_id where w.slug='cenizas-de-copan'")
    r2 = cargar("torneo")  # se puede repetir sin duplicar nada
    check(q1("select count(*) from users where username in ('laura','rebeca','diego')") == 3, "pitch: existen laura, rebeca y diego")
    check(q1("select count(*) from chapters c join works w on w.id=c.work_id where w.slug='cenizas-de-copan'") == 5
          and q1("select count(*) from tournament_votes_and_reviews v join users u on u.id=v.user_id where u.username='rebeca'") == 1
          and q1("select count(*) from chapter_unlocks x join users u on u.id=x.user_id where u.username='rebeca'") == 1
          and q1("select count(*) from token_ledger l join users u on u.id=l.user_id where u.username='rebeca' and l.tx_type='AUTHOR_TIP'") == 1
          and q1("select count(*) from creator_earnings e join works w on w.id=e.work_id where w.slug='cenizas-de-copan'") == ganancias,
          "pitch: correrlo dos veces no duplica capítulos, votos, desbloqueos ni propinas")
    L, R, D = (auth(login(c, u)) for u in ("laura", "rebeca", "diego"))
    me = c.get("/api/auth/me", headers=R).json()["user"]
    check(me["is_over_16"] is True and me["role"] == "READER" and me["has_mangala_pass"] is True and me["reader_theme_pref"] == "OLED",
          "Rebeca: 18 años, lectora con Pase MangaLa y tema OLED")
    cont = c.get("/api/reader/continue", headers=R).json()
    check(cont and cont[0]["work"]["title"] == "Cenizas de Copán" and cont[0]["chapter"]["chapter_number"] == 4,
          "Rebeca (M2): 'Seguir leyendo' Cenizas de Copán, capítulo 4")
    obra = q1("select id from works where slug='cenizas-de-copan'")
    det = c.get(f"/api/works/{obra}", headers=R).json()
    check(det["author"]["pen_name"] == "@laura_dibuja" and det["presale_campaign"] is None and len(det["chapters"]) == 5,
          "M4: Cenizas de Copán de @laura_dibuja, 5 capítulos y aún sin preventa")
    resenas = c.get(f"/api/works/{obra}/reviews", headers=R).json()["reviews"]
    check(any(x["author_username"] == "rebeca" for x in resenas), "M4/M7: la reseña de Rebeca se ve")
    t = c.get("/api/reader/tournament?league=NOVATOS", headers=R).json()["editions"]
    check(t and t[0]["ranking"][0]["work"]["title"] == "Cenizas de Copán", "M3: Cenizas de Copán va primera en la Liga Novatos")
    top = c.get("/api/public/tournament/top").json()["leagues"]
    novatos = next(l for l in top if l["league"] == "NOVATOS")
    check(novatos["top"][0]["work"]["title"] == "Cenizas de Copán", "W1: la landing muestra Cenizas primera en Novatos")
    ret = c.get(f"/api/reader/retention/{obra}", headers=L).json()  # W3 es un dato del autor: va con la sesión de Laura
    caida = next(p for p in ret["pages_funnel"] if p["page_number"] == 9)
    check(caida["retention_pct"] == 72 and caida["drop_alert_note"], "W3: el embudo de Laura muestra la caída en la página 9")
    fin_l = c.get("/api/payments/studio/finance", headers=L).json()
    fin_d = c.get("/api/payments/studio/finance", headers=D).json()
    check(fin_l["available_usd"] >= fin_l["min_payout_usd"] and fin_d["earned_total_usd"] > 0 and fin_l["earned_total_usd"] > fin_d["earned_total_usd"],
          f"W6: Laura (${fin_l['available_usd']}) ya puede retirar y Diego cobra su 40 % (Smart Split 60/40)")
    check(q1("select verification_status from mangala_profiles where pen_name='@laura_dibuja'") == "VERIFIED", "Laura: KYC verificado")

    # ======================= Fase "preventa" =======================
    cargar("preventa")
    pre = next((p for p in c.get("/api/public/presales").json()["presales"] if p["work"]["title"] == "Cenizas de Copán"), None)
    check(pre is not None and pre["reserved_copies"] == 99 and pre["goal_copies"] == 100, "preventa: Cenizas ganó y su preventa está en 99/100")
    check(q1("select count(*) from user_badges b join users u on u.id=b.user_id where u.username='rebeca' and b.badge_code='CAZATALENTOS'") == 1,
          "preventa: Rebeca tiene la insignia Cazatalentos ('yo lo descubrí')")
    r = c.post("/api/payments/checkout", headers=R, json={"item_type": "PRESALE", "presale_campaign_id": pre["id"], "quantity": 1,
               "payment_method": "TIGO_KASH_HN", "sales_channel": "PLAY_STORE", "delivery_city": "Tegucigalpa"})
    check(r.status_code == 200 and q1("select reserved_copies from presale_campaigns where id=:p", p=pre["id"]) == 100,
          "en vivo: Rebeca reserva la copia 100 (pago simulado con Tigo Money)" + ("" if r.status_code == 200 else f" → {r.text[:150]}"))
    r = c.post(f"/api/admin/presales/{pre['id']}/settle", headers=A)
    check(r.status_code == 200 and r.json()["status"] == "IN_PRINTING", "en vivo: el SuperAdmin cierra la campaña → a la imprenta")

    # ======================= Volver a "torneo" (ensayo) =======================
    res = cargar("torneo")
    check(q1("select status from tournament_editions te join works w on w.id=:w where te.winner_work_id is null and te.status='ACTIVE' "
             "and exists (select 1 from tournament_enrollments e where e.tournament_id=te.id and e.work_id=:w)", w=obra) == "ACTIVE"
          and q1("select count(*) from user_badges b join users u on u.id=b.user_id where u.username='rebeca'") == 0
          and res["notes"], "ensayo: volver a 'torneo' reabre el torneo y avisa que la preventa con compras queda")

    # ======================= Segundo ensayo del momento en vivo =======================
    cargar("preventa")
    check(q1("select reserved_copies from presale_campaigns where id=:p", p=pre["id"]) == 99
          and q1("select escrow_status from presale_campaigns where id=:p", p=pre["id"]) == "COLLECTING_IN_ESCROW",
          "ensayo: volver a correr 'preventa' deja otra vez la campaña en 99/100 juntando fondos")
    r = c.post("/api/payments/checkout", headers=R, json={"item_type": "PRESALE", "presale_campaign_id": pre["id"], "quantity": 1,
               "payment_method": "CARD_HN", "sales_channel": "PLAY_STORE", "delivery_city": "Tegucigalpa"})
    r2 = c.post(f"/api/admin/presales/{pre['id']}/settle", headers=A)
    check(r.status_code == 200 and r2.status_code == 200 and r2.json()["status"] == "IN_PRINTING",
          "ensayo: el momento en vivo (copia 100 → imprenta) se puede repetir")

    # ======================= Protección =======================
    q("update users set email='otra.laura@correo.hn' where username='laura'")
    try:
        cargar("torneo"); protegido = False
    except ValueError:
        protegido = True
    q("update users set email='laura@mangala.lat' where username='laura'")
    check(protegido, "pitch: nunca toca una cuenta real que ya use el nombre 'laura'")

terminar()
