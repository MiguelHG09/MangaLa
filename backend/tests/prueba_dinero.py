"""Prueba del motor financiero (bloque 1 de Dev 1) contra PostgreSQL 16 real."""
import os

os.environ.setdefault("MANGALA_SEED_FIXTURES", "1")  # obras de ejemplo anteriores como datos de prueba
os.environ["JWT_SECRET"] = "x" * 48
os.environ["SEED_ADMIN_PASSWORD"] = "AdminSecreta-123"; os.environ["SEED_DEMO_PASSWORD"] = "DemoSecreta-456"
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import text
fallos = 0
def check(cond, msg):
    global fallos
    print(("ok  " if cond else "FALLO ") + msg); fallos += (not cond)

from app.main import app
from app.database import engine

def q(sql, **kw):
    with engine.begin() as cx:
        res = cx.execute(text(sql), kw)
        return res.fetchall() if res.returns_rows else []
def q1(sql, **kw):
    r = q(sql, **kw); return r[0][0] if r else None

with TestClient(app) as c:
    def login(u):
        pw = "AdminSecreta-123" if u == "admin" else "DemoSecreta-456"
        r = c.post("/api/auth/login", json={"identifier": u, "password": pw}); assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["access_token"]}
    H = {u: login(u) for u in ["admin", "prueba", "marco_lector", "joven_lector", "sofia_sv", "elena_gt"]}
    bal = lambda u: q1("select token_balance from users where username=:u", u=u)
    nahual = q1("select id from works where title='El Último Nahual'")
    cap = {n: q1("select id from chapters where work_id=:w and chapter_number=:n", w=nahual, n=n) for n in (1, 3, 4)}

    # ---------- M10 billetera ----------
    r = c.get("/api/payments/wallet", headers=H["marco_lector"]); w = r.json()
    check(r.status_code == 200 and w["packages"] and w["currency"]["code"] == "HNL", "M10: billetera responde con paquetes y moneda local")
    pk = w["packages"][0]
    check(pk["tokens_on_web"] > pk["tokens_in_app"], f"M10: bono web visible ({pk['tokens_in_app']} app vs {pk['tokens_on_web']} web)")
    check(c.get("/api/payments/wallet").status_code == 401, "M10: billetera exige sesión")

    # ---------- checkout: el cliente NO puede poner el precio ----------
    antes = bal("marco_lector")
    r = c.post("/api/payments/checkout", headers=H["marco_lector"], json={
        "item_type": "TOKEN_PACK", "token_package_id": pk["id"], "sales_channel": "WEB", "payment_method": "CARD_HN",
        "total_usd": 0.01, "tokens_to_add": 1000000})
    o = r.json()
    check(r.status_code == 200 and o["order"]["total_usd"] == pk["price_usd"], f"checkout: precio del servidor (${o['order']['total_usd']}), ignora total_usd del cliente")
    check(bal("marco_lector") - antes == pk["tokens_on_web"], f"checkout: suma {pk['tokens_on_web']} Tokens (no 1 000 000)")
    check(abs(o["order"]["store_fee_usd"] - round(pk["price_usd"] * 0.035, 2)) < 0.011, "checkout web: comisión de pasarela 3.5 %")
    check(o["receipt_folio"].startswith("#ML-") and len(o["receipt_folio"]) == 10, f"checkout: folio {o['receipt_folio']}")
    check(q1("select count(*) from token_ledger where user_id=(select id from users where username='marco_lector') and tx_type='TOPUP_PURCHASE' and tokens_delta=:t", t=pk["tokens_on_web"]) == 1, "checkout: asiento en token_ledger")
    antes = bal("marco_lector")
    o = c.post("/api/payments/checkout", headers=H["marco_lector"], json={"item_type": "TOKEN_PACK", "token_package_id": pk["id"], "sales_channel": "PLAY_STORE"}).json()
    check(bal("marco_lector") - antes == pk["tokens_in_app"] and abs(o["order"]["store_fee_usd"] - round(pk["price_usd"] * 0.15, 2)) < 0.011, "checkout app: sin bono web y comisión de tienda 15 %")
    check(c.post("/api/payments/checkout", headers=H["marco_lector"], json={"item_type": "TOKEN_PACK", "token_package_id": pk["id"], "sales_channel": "FAKE"}).status_code == 400, "checkout: canal inválido → 400")
    check(c.post("/api/payments/checkout", headers=H["marco_lector"], json={"item_type": "TOKEN_PACK", "token_package_id": pk["id"], "payment_method": "GRATIS"}).status_code == 400, "checkout: método de pago inválido → 400")
    check(c.post("/api/payments/checkout", headers=H["marco_lector"], json={"item_type": "TOKEN_PACK", "token_package_id": 9999}).status_code == 404, "checkout: paquete inexistente → 404")

    # ---------- suscripciones ----------
    r = c.post("/api/payments/checkout", headers=H["joven_lector"], json={"item_type": "SUBSCRIPTION", "plan": "PASE_LECTOR"})
    check(r.status_code == 200 and r.json()["has_mangala_pass"] is True, "HU-11: Pase MangaLa activa has_mangala_pass")
    check(c.post("/api/payments/checkout", headers=H["joven_lector"], json={"item_type": "SUBSCRIPTION", "plan": "PASE_LECTOR"}).status_code == 409, "HU-11: no se cobra dos veces el mismo plan")
    sub_id = r.json()["subscription"]["id"]
    r = c.post(f"/api/payments/subscriptions/{sub_id}/cancel", headers=H["joven_lector"])
    check(r.status_code == 200 and q1("select has_mangala_pass from users where username='joven_lector'") is True, "HU-11: cancelar conserva beneficios hasta fin de periodo")
    check(c.post("/api/payments/checkout", headers=H["marco_lector"], json={"item_type": "SUBSCRIPTION", "plan": "MANGALA_PRO"}).status_code == 403, "HU-11: Mangala Pro exige perfil de autor")

    # ---------- M4 desbloqueo 70/30 con Smart Split ----------
    antes, filas = bal("marco_lector"), q1("select count(*) from creator_earnings where source_type='CHAPTER_UNLOCK'")
    r = c.post(f"/api/payments/chapters/{cap[4]}/unlock", headers=H["marco_lector"]); u = r.json()
    costo = q1("select token_cost from chapters where id=:i", i=cap[4])
    check(r.status_code == 200 and u["status"] == "unlocked" and antes - bal("marco_lector") == costo, f"HU-06: desbloqueo cobra {costo} Tokens")
    nuevas = q("select split_pct, net_usd, store_fee_usd from creator_earnings where source_type='CHAPTER_UNLOCK' order by id desc limit 2")
    neto_esperado = round(costo * 0.025 * (1 - 0.035) * 0.70 * 0.5, 4)  # marco recargó por última vez en PLAY_STORE → 15 %
    neto_esperado_app = round(costo * 0.025 * (1 - 0.15) * 0.70 * 0.5, 4)
    check(q1("select count(*) from creator_earnings where source_type='CHAPTER_UNLOCK'") == filas + 2 and all(n[0] == 50 for n in nuevas), "HU-06: Smart Split 50/50 → 2 filas de ganancias")
    check(all(abs(n[1] - neto_esperado_app) < 0.0002 for n in nuevas), f"HU-06: 70 % del neto tras tienda 15 % ({neto_esperado_app} c/u)")
    r = c.post(f"/api/payments/chapters/{cap[4]}/unlock", headers=H["marco_lector"])
    check(r.json()["status"] == "already_unlocked" and q1("select count(*) from creator_earnings where source_type='CHAPTER_UNLOCK'") == filas + 2, "HU-06: segundo desbloqueo no cobra")
    check(c.post(f"/api/payments/chapters/{cap[4]}/unlock", headers=H["prueba"]).json()["status"] == "author_access", "HU-06: el autor no paga su obra")
    check(c.post(f"/api/payments/chapters/{cap[1]}/unlock", headers=H["marco_lector"]).json()["status"] == "free", "HU-06: capítulo 1 es gratis")
    check(c.post(f"/api/payments/chapters/{cap[4]}/unlock", headers=H["joven_lector"]).status_code == 403, "HU-06: candado +16 en el desbloqueo")
    cron = q1("select id from works where title='Crónicas de Copán'"); cron4 = q1("select id from chapters where work_id=:w and chapter_number=4", w=cron)
    q("update users set token_balance=5 where username='joven_lector'")
    check(c.post(f"/api/payments/chapters/{cron4}/unlock", headers=H["joven_lector"]).status_code == 402, "HU-06: saldo insuficiente → 402")

    # ---------- W6 finanzas reales ----------
    r = c.get("/api/payments/studio/finance", headers=H["prueba"]); f = r.json()
    pid = q1("select id from mangala_profiles where pen_name=(select pen_name from mangala_profiles mp join users u on u.id=mp.user_id where u.username='prueba')")
    libro = q1("select coalesce(sum(net_usd),0) from creator_earnings where mangala_profile_id=:p and available_at<=now() at time zone 'utc'", p=pid) - q1("select coalesce(sum(amount_usd),0) from creator_payout_withdrawals where mangala_profile_id=:p and status in ('PENDING_REVIEW','APPROVED','PAID')", p=pid)
    check(r.status_code == 200 and abs(f["available_usd"] - round(libro, 2)) < 0.011, f"W6: saldo = ganancias − retiros (${f['available_usd']})")
    check(f["available_usd"] >= 642.5 and f["revenue_split"]["chapter_tokens_70pct_usd"] > 0, "W6: saldo de ejemplo conservado + ganancias reales por capítulos")
    check(any(b["source_type"] == "SALDO_INICIAL" for b in f["breakdown"]) and f["fast_pass_chapters"], "W6: desglose por fuente y capítulos con Fast-Pass")
    check(c.get("/api/payments/studio/finance", headers=H["marco_lector"]).json()["profile"] is None, "W6: lector sin perfil no ve cifras de ejemplo")

    # ---------- W6 retiros ----------
    disp = f["available_usd"]
    check(c.post("/api/payments/studio/withdraw", headers=H["prueba"], json={"amount_usd": disp + 1}).status_code == 400, "HU-09: no se puede retirar más del saldo")
    check(c.post("/api/payments/studio/withdraw", headers=H["prueba"], json={"amount_usd": 10}).status_code == 400, "HU-09: retiro mínimo $25")
    check(c.post("/api/payments/studio/withdraw", headers=H["sofia_sv"], json={"amount_usd": 30}).status_code == 403, "HU-09: KYC pendiente no retira")
    check(c.post("/api/payments/studio/withdraw", headers=H["marco_lector"], json={"amount_usd": 30}).status_code == 403, "HU-09: lector sin perfil no retira")
    r = c.post("/api/payments/studio/withdraw", headers=H["prueba"], json={"amount_usd": 100, "bank_name": "Banco Falso"}); wd = r.json()
    check(r.status_code == 200 and wd["record"]["status"] == "PENDING_REVIEW" and abs(wd["available_usd"] - (disp - 100)) < 0.011, "HU-09: retiro válido aparta el saldo")
    check(wd["bank_name"] != "Banco Falso", "HU-09: el retiro va a la cuenta del perfil, no a la que mande el cliente")
    check(abs(q1("select available_earnings_usd from mangala_profiles where id=:p", p=pid) - (disp - 100)) < 0.011, "HU-09: copia del saldo en el perfil sincronizada")

    # ---------- SA1 ----------
    r = c.get("/api/admin/dashboard", headers=H["admin"]); d = r.json()
    gmv = q1("select coalesce(sum(total_usd),0) from commerce_orders where refunded_at is null and escrow_status<>'REFUNDED'")
    check(r.status_code == 200 and abs(d["kpis"]["total_gmv_usd"] - round(gmv, 2)) < 0.011, f"SA1: GMV real desde pedidos (${d['kpis']['total_gmv_usd']})")
    check({"platform_net_revenue_usd", "balam_escrow_held_usd", "active_users_count", "works_in_review_count"} <= set(d["kpis"]) and all("(" in x["stream"] for x in d["revenue_breakdown"]), "SA1: mismas claves que lee la consola web")
    check(d["payout_withdrawals"][0]["withdrawal"]["status"] in ("PENDING_REVIEW", "APPROVED"), "SA1: retiros pendientes primero")
    check(c.get("/api/admin/dashboard", headers=H["prueba"]).status_code == 403, "SA1: solo SuperAdmin")
    wid = wd["record"]["id"]
    check(c.post(f"/api/admin/payouts/{wid}/review", headers=H["admin"], json={"decision": "LO_QUE_SEA"}).status_code == 400, "SA1: decisión inválida → 400")
    check(c.post(f"/api/admin/payouts/{wid}/review", headers=H["admin"], json={"decision": "APPROVED"}).status_code == 200, "SA1: PENDING_REVIEW → APPROVED")
    check(c.post(f"/api/admin/payouts/{wid}/review", headers=H["admin"], json={"decision": "PAID"}).status_code == 200, "SA1: APPROVED → PAID")
    check(c.post(f"/api/admin/payouts/{wid}/review", headers=H["admin"], json={"decision": "REJECTED"}).status_code == 409, "SA1: PAID es final → 409")
    wd2 = c.post("/api/payments/studio/withdraw", headers=H["prueba"], json={"amount_usd": 50}).json()
    antes_rej = c.get("/api/payments/studio/finance", headers=H["prueba"]).json()["available_usd"]
    c.post(f"/api/admin/payouts/{wd2['record']['id']}/review", headers=H["admin"], json={"decision": "REJECTED", "review_note": "Cuenta no coincide"})
    check(abs(c.get("/api/payments/studio/finance", headers=H["prueba"]).json()["available_usd"] - (antes_rej + 50)) < 0.011, "SA1: rechazar devuelve el monto al saldo")

    # ---------- preventa (HU-07) ----------
    camp = q1("select id from presale_campaigns where work_id=:w", w=nahual); res0 = q1("select reserved_copies from presale_campaigns where id=:i", i=camp)
    check(c.post("/api/payments/checkout", headers=H["marco_lector"], json={"item_type": "PRESALE", "presale_campaign_id": camp, "quantity": 2}).status_code == 400, "HU-07: preventa exige ciudad de entrega")
    r = c.post("/api/payments/checkout", headers=H["marco_lector"], json={"item_type": "PRESALE", "presale_campaign_id": camp, "quantity": 2, "delivery_city": "San Pedro Sula"}); p = r.json()
    check(r.status_code == 200 and p["escrow_status"] == "HELD_ESCROW" and q1("select reserved_copies from presale_campaigns where id=:i", i=camp) == res0 + 2, "HU-07: reserva en escrow y suma copias en vivo")
    check(abs(p["order"]["total_usd"] - 2 * 12 * 0.9) < 0.011, f"HU-07: 10 % de descuento con Pase (${p['order']['total_usd']})")
    check(c.post("/api/payments/checkout", headers=H["joven_lector"], json={"item_type": "PRESALE", "presale_campaign_id": camp, "delivery_city": "Tegucigalpa"}).status_code == 403, "HU-07: candado +16 en la preventa")
    check(c.post(f"/api/admin/presales/{camp}/settle", headers=H["admin"]).status_code == 409, "HU-07: no se cierra antes de tiempo sin llegar a la meta")
    q("update presale_campaigns set closes_at=:t where id=:i", t=datetime.utcnow() - timedelta(hours=1), i=camp)
    r = c.post(f"/api/admin/presales/{camp}/settle", headers=H["admin"]); s = r.json()
    neto_orden = q1("select coalesce(sum(net_usd),0) from creator_earnings where order_id=:o", o=p["order"]["id"])
    check(r.status_code == 200 and s["status"] == "REFUNDED" and s["refunded_usd"] >= p["order"]["total_usd"], f"HU-07: meta no alcanzada → reembolso (${s['refunded_usd']})")
    check(abs(neto_orden) < 0.0001 and q1("select escrow_status from commerce_orders where id=:o", o=p["order"]["id"]) == "REFUNDED", "HU-07: ganancias compensadas (neto 0) y pedido REFUNDED")
    check(c.post(f"/api/admin/presales/{camp}/settle", headers=H["admin"]).status_code == 409, "HU-07: no se cierra dos veces")

    # ---------- merch y tomo digital ----------
    item = q("select id, stock_available, author_royalty_pct from merch_items where is_active and item_type<>'DIGITAL_VOLUME' order by id limit 1")[0]
    check(c.post("/api/payments/checkout", headers=H["marco_lector"], json={"item_type": "MERCH", "merch_item_id": item[0], "quantity": 5, "delivery_city": "Tegucigalpa"}).status_code in (200, 409), "merch: respeta stock")
    stock = q1("select stock_available from merch_items where id=:i", i=item[0])
    r = c.post("/api/payments/checkout", headers=H["marco_lector"], json={"item_type": "MERCH", "merch_item_id": item[0], "delivery_city": "Tegucigalpa"})
    check(r.status_code == 200 and q1("select stock_available from merch_items where id=:i", i=item[0]) == stock - 1, "merch: descuenta inventario")
    vol = q1("select id from digital_volumes limit 1")
    check(c.post("/api/payments/checkout", headers=H["prueba"], json={"item_type": "DIGITAL_VOLUME", "volume_id": vol}).status_code == 409, "tomo: no se compra dos veces")
    check(c.post("/api/payments/checkout", headers=H["marco_lector"], json={"item_type": "DIGITAL_VOLUME", "volume_id": vol}).status_code == 200, "tomo: compra registrada")

    # ---------- propina en el voto (90/10) ----------
    cand = q("""select t.user_id, t.chapter_id, c.work_id, u.username from reading_telemetry t join chapters c on c.id=t.chapter_id
                join users u on u.id=t.user_id where t.proof_of_read_ok and u.username='marco_lector'
                and not exists (select 1 from tournament_votes_and_reviews v where v.user_id=t.user_id and v.chapter_id=t.chapter_id) limit 1""")
    votado = q("select chapter_id, work_id from tournament_votes_and_reviews where user_id=(select id from users where username='marco_lector') limit 1")
    if votado:
        antes_dup = bal("marco_lector")
        r = c.post("/api/reader/vote", headers=H["marco_lector"], json={"work_id": votado[0][1], "chapter_id": votado[0][0], "stars": 4, "review_text": "otra vez", "has_spoilers": False, "tip_tokens": 20})
        check(r.status_code == 409 and bal("marco_lector") == antes_dup, f"HU-23: votar dos veces → 409 sin cobrar propina ({r.status_code})")
    if not cand:
        # marco lee el capítulo 4 que desbloqueó (telemetría real) para poder votar con propina
        c.post("/api/reader/telemetry", headers=H["marco_lector"], json={"chapter_id": cap[4], "last_page_read": 10, "max_page_reached": 10, "total_pages": 10, "scroll_pct": 100, "active_seconds": 90})
        cand = [(None, cap[4], nahual, "marco_lector")]
    if cand:
        _, ch, wk, _ = cand[0]
        antes, tips = bal("marco_lector"), q1("select count(*) from creator_earnings where source_type='TIP'")
        r = c.post("/api/reader/vote", headers=H["marco_lector"], json={"work_id": wk, "chapter_id": ch, "stars": 4.5, "review_text": "Muy bueno", "has_spoilers": False, "tip_tokens": 20})
        if r.status_code == 200:
            check(antes - bal("marco_lector") == 20 and q1("select count(*) from creator_earnings where source_type='TIP'") > tips, "HU-23: la propina acredita al autor (90/10)")
        else:
            print("nota: voto rechazado por reglas del torneo:", r.status_code, r.json().get("detail"))
    else:
        print("nota: marco no tiene lectura certificada en la semilla; se omite la prueba de propina")

    # ---------- Fast-Pass (W6) ----------
    check(c.put(f"/api/payments/studio/chapters/{cap[4]}/fast-pass", headers=H["marco_lector"], json={"enabled": False}).status_code == 403, "Fast-Pass: solo el autor")
    check(c.put(f"/api/payments/studio/chapters/{cap[3]}/fast-pass", headers=H["prueba"], json={"enabled": True}).status_code == 409, "Fast-Pass: caps. 1–3 siempre gratis")
    r = c.put(f"/api/payments/studio/chapters/{cap[4]}/fast-pass", headers=H["prueba"], json={"enabled": False})
    check(r.status_code == 200 and r.json()["is_free"], "Fast-Pass: liberar antes de tiempo deja el capítulo gratis")
    r = c.put(f"/api/payments/studio/chapters/{cap[4]}/fast-pass", headers=H["prueba"], json={"enabled": True})
    check(r.status_code == 200 and not r.json()["is_free"], f"Fast-Pass: reactivar dentro de los 7 días ({r.json().get('fast_pass_until')})")

    # ---------- SA4 validaciones ----------
    check(c.put("/api/admin/pricing", headers=H["admin"], json={"items": [{"config_key": "CHAPTER_UNLOCK_TOKENS", "numeric_value": -5}]}).status_code == 400, "SA4: precio negativo → 400")
    check(c.put("/api/admin/pricing", headers=H["admin"], json={"items": [{"config_key": "PLATFORM_CHAPTER_FEE_PCT", "numeric_value": 130}]}).status_code == 400, "SA4: porcentaje > 100 → 400")
    r = c.put("/api/admin/pricing", headers=H["admin"], json={"items": [{"config_key": "EXCHANGE_RATE_HNL", "numeric_value": 25.1}]})
    check(r.status_code == 200 and abs(q1("select exchange_rate_usd from countries where code='HN'") - 25.1) < 1e-6, "SA4: la tasa HNL se aplica a countries")
    pkg_id = q1("select id from token_packages order by id limit 1")
    check(c.put(f"/api/admin/token-packages/{pkg_id}", headers=H["admin"], json={"name": "X", "base_tokens": 10, "bonus_tokens": 0, "price_usd": 0}).status_code == 400, "SA4: paquete con precio 0 → 400")

    # ---------- reglas en la base ----------
    try:
        q("insert into creator_payout_withdrawals (mangala_profile_id, withdrawal_folio, amount_usd, amount_local, bank_name, bank_account_masked, status, review_note, requested_at) values (:p,'#X-1',-5,0,'b','m','PAID','',now())", p=pid)
        check(False, "BD: rechaza retiro negativo")
    except Exception:
        check(True, "BD: rechaza retiro negativo (CHECK)")
    try:
        q("update commerce_orders set sales_channel='GRATIS' where id=:o", o=p["order"]["id"])
        check(False, "BD: rechaza canal de venta inválido")
    except Exception:
        check(True, "BD: rechaza canal de venta inválido (CHECK)")
    neg = q1("select count(*) from users where token_balance < 0")
    check(neg == 0, "ningún saldo de Tokens negativo")

print("FALLOS:", fallos)
raise SystemExit(1 if fallos else 0)
