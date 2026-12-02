"""Prueba del bloque 2 (identidad, HU-01 a HU-04) contra PostgreSQL 16 real."""
import os

os.environ.setdefault("MANGALA_SEED_FIXTURES", "1")  # obras de ejemplo anteriores como datos de prueba
os.environ["JWT_SECRET"] = "x" * 48
os.environ["SEED_ADMIN_PASSWORD"] = "AdminSecreta-123"; os.environ["SEED_DEMO_PASSWORD"] = "DemoSecreta-456"
from datetime import date, datetime, timedelta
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
def years_ago(n, days=0):
    t = date.today(); return date(t.year - n, t.month, min(t.day, 28)) - timedelta(days=days)

with TestClient(app) as c:
    def auth(tok): return {"Authorization": "Bearer " + tok}
    def login(u, pw="DemoSecreta-456"): return c.post("/api/auth/login", json={"identifier": u, "password": pw})

    o = c.get("/api/auth/options").json()
    tags = [t["slug"] for t in o["tags"]][:3]
    check(len(o["countries"]) == 6 and all(x["phone_prefix"] for x in o["countries"]) and len(o["tags"]) >= 3, "options: países con prefijo y #Tags activos (público)")
    base = {"username": "nueva_lectora", "email": "nueva@correo.hn", "password": "Lectura2026", "full_name": "Nueva Lectora",
            "birth_date": str(years_ago(20)), "country_code": "HN", "favorite_tags": tags}
    def reg(**cambios): return c.post("/api/auth/register", json={**base, **cambios})

    # ---------- HU-01 / HU-02 registro ----------
    check(reg(password="abc").status_code == 400, "registro: contraseña corta → 400")
    check(reg(password="solopalabras").status_code == 400, "registro: contraseña sin números → 400")
    check(reg(password="nueva_lectora1", username="nueva_lectora1").status_code == 400, "registro: contraseña igual al usuario → 400")
    check(reg(username="con espacio").status_code == 400, "registro: usuario con espacios → 400")
    check(reg(email="no-es-correo").status_code == 422, "registro: correo inválido → 422")
    check(reg(favorite_tags=tags[:2]).status_code == 400, "registro: menos de 3 #Tags → 400")
    n_tags = q1("select count(*) from tags")
    check(reg(favorite_tags=tags[:2] + ["#InventadoPorMi"]).status_code == 400 and q1("select count(*) from tags") == n_tags, "registro: #Tag inexistente → 400 y no se crea")
    check(reg(country_code="MX").status_code == 400, "registro: país fuera de Centroamérica → 400")
    check(reg(birth_date=str(date.today() + timedelta(days=1))).status_code == 400, "registro: fecha futura → 400")
    check(reg(birth_date=str(years_ago(10))).status_code == 400, "registro: menor de 13 años → 400")
    r = reg(); d = r.json()
    check(r.status_code == 200 and d["is_over_16"] is True and d["user"]["token_balance"] == 120, "registro: adulto creado con bono de 120 Tokens")
    check("password_hash" not in d["user"], "registro: no expone el hash de la contraseña")
    uid = d["user"]["id"]
    check(q1("select count(*) from token_ledger where user_id=:u and tx_type='WELCOME_BONUS' and tokens_delta=120", u=uid) == 1, "registro: bono asentado en token_ledger")
    check(q1("select count(*) from user_favorite_tags where user_id=:u", u=uid) == 3, "registro: 3 #Tags favoritos guardados")
    check(reg(email="otra@correo.hn", username="NUEVA_LECTORA").status_code == 409, "registro: usuario repetido (sin importar mayúsculas) → 409")
    check(reg(username="otra_persona", email="NUEVA@correo.hn").status_code == 409, "registro: correo repetido → 409")
    r = reg(username="chico_14", email="chico14@correo.hn", birth_date=str(years_ago(14)))
    joven_tok = r.json()["access_token"]
    check(r.status_code == 200 and r.json()["is_over_16"] is False, "registro: 14 años → is_over_16 = false")
    catalogo = c.get("/api/works", headers=auth(joven_tok)).json()
    check(all(w.get("work", w).get("age_rating") != "PLUS_16" for w in catalogo), "HU-02: el menor de 16 no ve obras +16 en el catálogo")

    # ---------- inmutables de la cuenta ----------
    tok = d["access_token"]
    r = c.patch("/api/auth/me", headers=auth(tok), json={"birth_date": "1990-01-01"})
    check(r.status_code == 400 and "birth_date" in r.json()["detail"], "HU-02 DoD-3: PATCH /me con birth_date → 400")
    check(c.patch("/api/auth/me", headers=auth(tok), json={"token_balance": 99999}).status_code == 400, "PATCH /me: no se puede tocar el saldo")
    check(c.patch("/api/auth/me", headers=auth(tok), json={"reader_font_size": 30}).status_code == 400, "PATCH /me: tamaño de letra fuera de 14–24 → 400")
    check(c.patch("/api/auth/me", headers=auth(tok), json={"avatar_url": "javascript:alert(1)"}).status_code == 400, "PATCH /me: avatar con URL peligrosa → 400")
    r = c.patch("/api/auth/me", headers=auth(tok), json={"bio": "Leo de todo", "reader_theme_pref": "SEPIA"})
    check(r.status_code == 200 and r.json()["user"]["bio"] == "Leo de todo", "PATCH /me: edita bio y tema")
    try:
        q("update users set birth_date='1990-01-01' where id=:u", u=uid); check(False, "BD: birth_date inmutable")
    except Exception:
        check(True, "BD: el trigger impide cambiar birth_date")

    # ---------- HU-03 login con bloqueo ----------
    for _ in range(5):
        login("nueva_lectora", "Equivocada1")
    r = login("nueva_lectora", "Lectura2026")
    check(r.status_code == 429, f"HU-03: 6.º intento tras 5 fallos → 429 aunque la contraseña sea correcta ({r.status_code})")
    check(login("marco_lector").status_code == 200, "HU-03: el bloqueo no afecta a otras cuentas")
    for _ in range(4):
        login("chico_14", "Equivocada1")
    check(login("chico_14", "Lectura2026").status_code == 200, "HU-03: 4 fallos + acierto → entra")
    check(login("chico_14", "Equivocada1").status_code == 401 and login("chico_14", "Lectura2026").status_code == 200, "HU-03: el acierto reinicia el contador")
    check(login("NUEVA@CORREO.HN", "x").status_code in (401, 429), "HU-03: el correo se compara sin mayúsculas")
    q("alter table security_audit_logs disable trigger trg_security_audit_logs_append_only")  # solo en la prueba: simular 20 min
    q("update security_audit_logs set created_at = created_at - interval '20 minutes' where target_user_id=:u and action='LOGIN_FAILED'", u=uid)
    q("alter table security_audit_logs enable trigger trg_security_audit_logs_append_only")
    check(login("nueva_lectora", "Lectura2026").status_code == 200, "HU-03: el bloqueo expira a los 15 minutos")

    # ---------- HU-04 OTP ----------
    A = auth(login("nueva_lectora", "Lectura2026").json()["access_token"])
    check(c.post("/api/auth/phone/request-otp", json={"phone_e164": "+50433334444"}).status_code == 401, "OTP: exige sesión")
    check(c.post("/api/auth/phone/request-otp", headers=A, json={"phone_e164": "123"}).status_code == 400, "OTP: teléfono inválido → 400")
    check(c.post("/api/auth/phone/request-otp", headers=A, json={"phone_e164": "+504 9900-1122"}).status_code == 409, "OTP: teléfono de otra cuenta → 409 (1 teléfono = 1 cuenta)")
    r = c.post("/api/auth/phone/request-otp", headers=A, json={"phone_e164": "+504 3333-4444"}); otp = r.json()
    check(r.status_code == 200 and len(otp.get("demo_code", "")) == 6 and otp["phone_e164"] == "+50433334444", "OTP: código enviado (modo demo) y teléfono normalizado")
    check(q1("select count(*) from phone_verifications where code_hash=:c", c=otp["demo_code"]) == 0, "OTP: el código no se guarda en claro")
    check(c.post("/api/auth/phone/request-otp", headers=A, json={"phone_e164": "+50433334444"}).status_code == 429, "OTP: espera de 60 s entre códigos → 429")
    malo = "000000" if otp["demo_code"] != "000000" else "111111"
    r = c.post("/api/auth/phone/verify", headers=A, json={"phone_e164": "+50433334444", "code": malo})
    check(r.status_code == 400 and "4 intento" in r.json()["detail"], "OTP: código incorrecto → 400 con intentos restantes")
    r = c.post("/api/auth/activate-mangala", headers=A, json={"pen_name": "nueva_autora", "display_name": "Nueva Autora", "phone_e164": "+50433334444",
               "bank_name": "BAC Credomatic (HN)", "bank_account_last4": "1234", "sworn_originality": True})
    check(r.status_code == 403, "HU-04: activar sin teléfono verificado → 403")
    r = c.post("/api/auth/phone/verify", headers=A, json={"phone_e164": "+50433334444", "code": otp["demo_code"]})
    check(r.status_code == 200 and r.json()["status"] == "verified", "OTP: código correcto → verificado")
    # agotar intentos con otro usuario
    B = auth(login("chico_14", "Lectura2026").json()["access_token"])
    otp_b = c.post("/api/auth/phone/request-otp", headers=B, json={"phone_e164": "+50455556666"}).json()
    for _ in range(5):
        c.post("/api/auth/phone/verify", headers=B, json={"phone_e164": "+50455556666", "code": malo if malo != otp_b["demo_code"] else "222222"})
    check(c.post("/api/auth/phone/verify", headers=B, json={"phone_e164": "+50455556666", "code": otp_b["demo_code"]}).status_code == 429, "OTP: tras 5 intentos el código queda inservible")
    q("update phone_verifications set created_at = created_at - interval '2 minutes', expires_at = now() at time zone 'utc' - interval '1 minute' where user_id=(select id from users where username='chico_14')")
    otp_c = c.post("/api/auth/phone/request-otp", headers=B, json={"phone_e164": "+50455556666"}).json()
    q("update phone_verifications set expires_at = now() at time zone 'utc' - interval '1 second' where user_id=(select id from users where username='chico_14') and verified_at is null")
    check(c.post("/api/auth/phone/verify", headers=B, json={"phone_e164": "+50455556666", "code": otp_c["demo_code"]}).status_code == 400, "OTP: código vencido → 400")

    # ---------- HU-04 activación ----------
    act = {"pen_name": "nueva_autora", "display_name": "Nueva Autora", "phone_e164": "+504 3333 4444", "creator_role": "ESCRITOR",
           "bank_name": "BAC Credomatic (HN)", "bank_account_last4": "1234", "bank_currency": "HNL", "collab_status": "ABIERTO_ILUSTRADOR",
           "social_links": {"instagram": "@nueva.autora"}, "sworn_originality": True}
    check(c.post("/api/auth/activate-mangala", headers=A, json={**act, "sworn_originality": False}).status_code == 400, "HU-04: sin Declaración Jurada → 400")
    pen_prueba = q1("select pen_name from mangala_profiles mp join users u on u.id=mp.user_id where u.username='prueba'")
    check(c.post("/api/auth/activate-mangala", headers=A, json={**act, "pen_name": pen_prueba.upper()}).status_code == 409, "HU-04: pseudónimo repetido (sin importar mayúsculas) → 409")
    check(c.post("/api/auth/activate-mangala", headers=A, json={**act, "creator_role": "JEFE"}).status_code == 400, "HU-04: rol creativo inválido → 400")
    check(c.post("/api/auth/activate-mangala", headers=A, json={**act, "bank_account_last4": "12345678"}).status_code == 400, "HU-04: cuenta completa rechazada (solo últimos 4)")
    r = c.post("/api/auth/activate-mangala", headers=A, json=act); p = r.json().get("mangala_profile", {})
    check(r.status_code == 200 and p["verification_status"] == "PENDING" and p["bank_account_masked"] == "****-1234" and p["phone_sms_verified"] == "+50433334444", "HU-04: perfil creado con KYC PENDING, cuenta enmascarada y teléfono E.164")
    check(p["open_to_collab"] is True and q1("select role from users where id=:u", u=uid) == "MANGALA", "HU-04: rol MANGALA y 'Abierto a Dupla'")
    check(c.post("/api/auth/activate-mangala", headers=A, json=act).status_code == 409, "HU-04: no se activa dos veces")
    check(login("nueva_lectora", "Lectura2026").json()["landing_view"] == "W3", "HU-03: con perfil, el login lleva a W3")
    check(c.post("/api/auth/phone/request-otp", headers=B, json={"phone_e164": "+50433334444"}).status_code == 409, "HU-04: el teléfono ya quedó reservado para esta cuenta")

    # ---------- HU-04 edición (DoD-2 / DoD-3) ----------
    r = c.patch("/api/auth/mangala-profile", headers=A, json={"verification_status": "VERIFIED"})
    check(r.status_code == 400 and "verification_status" in r.json()["detail"], "HU-04 DoD-3: no se puede autoverificar el KYC")
    check(c.patch("/api/auth/mangala-profile", headers=A, json={"available_earnings_usd": 9999}).status_code == 400, "HU-04 DoD-3: no se puede tocar el saldo")
    check(c.patch("/api/auth/mangala-profile", headers=A, json={"social_links": {"myspace": "x"}}).status_code == 400, "HU-04: red social no soportada → 400")
    check(c.patch("/api/auth/mangala-profile", headers=A, json={"social_links": {"web": "http://inseguro.hn"}}).status_code == 400, "HU-04: web sin https → 400")
    r = c.patch("/api/auth/mangala-profile", headers=A, json={"bio": "Escribo terror lenca", "collab_status": "CERRADO", "pen_name": "autora_lenca",
                "social_links": {"tiktok": "@lenca", "web": "https://lenca.hn"}, "avatar_url": "/media/avatar_x.webp"})
    pp = r.json().get("mangala_profile", {})
    check(r.status_code == 200 and pp["pen_name"] == "@autora_lenca" and pp["open_to_collab"] is False and pp["social_links"]["web"] == "https://lenca.hn", "HU-04 DoD-2: edita pseudónimo, bio, dupla, redes y avatar")
    check(c.patch("/api/auth/mangala-profile", headers=A, json={"phone_e164": "+50477778888"}).status_code == 403, "HU-04: cambiar teléfono sin OTP → 403")
    P = auth(login("prueba").json()["access_token"])
    r = c.patch("/api/auth/mangala-profile", headers=P, json={"bank_account_last4": "9999"})
    check(r.status_code == 200 and r.json()["kyc_reset"] is True and r.json()["mangala_profile"]["verification_status"] == "PENDING", "HU-04: cambiar la cuenta bancaria devuelve el KYC a revisión")
    check(c.post("/api/payments/studio/withdraw", headers=P, json={"amount_usd": 30}).status_code == 403, "HU-04 + HU-09: con KYC en revisión no se puede retirar")
    check(q1("select count(*) from security_audit_logs where action='BANK_DETAILS_CHANGED'") == 1, "auditoría: cambio de cuenta registrado (SA5)")
    check(login("admin", "AdminSecreta-123").json()["landing_view"] == "SA1", "HU-03: admin → SA1")

print("FALLOS:", fallos)
raise SystemExit(1 if fallos else 0)
