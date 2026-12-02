"""Prueba del bloque 4 (SuperAdmin SA2, SA3 y SA5 · HU-35, HU-36 y HU-38) contra PostgreSQL 16 real."""
import os

os.environ.setdefault("MANGALA_SEED_FIXTURES", "1")  # obras de ejemplo anteriores como datos de prueba
os.environ["JWT_SECRET"] = "x" * 48
os.environ["SEED_ADMIN_PASSWORD"] = "AdminSecreta-123"; os.environ["SEED_DEMO_PASSWORD"] = "DemoSecreta-456"
from datetime import date, datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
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
def years_ago(n):
    t = date.today(); return date(t.year - n, t.month, min(t.day, 28))
def rechaza_bd(sql):
    try:
        q(sql); return False
    except IntegrityError:
        return True
def iso(dias):
    return (datetime.utcnow() + timedelta(days=dias)).replace(microsecond=0).isoformat()

with TestClient(app) as c:
    def auth(tok): return {"Authorization": "Bearer " + tok}
    def login(u, pw="DemoSecreta-456"): return c.post("/api/auth/login", json={"identifier": u, "password": pw})
    A = auth(login("admin", "AdminSecreta-123").json()["access_token"])
    admin_id = q1("select id from users where username='admin'")
    uid = lambda u: q1("select id from users where username=:u", u=u)

    # ======================= SA5 (HU-38): alta de cuentas =======================
    base = {"username": "lector_sa5", "email": "lector.sa5@correo.hn", "password": "Lectura2026", "full_name": "Lector SA5",
            "birth_date": str(years_ago(22)), "country_code": "HN", "role": "READER", "token_balance": 50}
    def crear(**cambios):
        datos = {**base, **cambios}
        return c.post("/api/admin/users", headers=A, json={k: v for k, v in datos.items() if v is not None})
    check(crear(password=None).status_code == 422, "SA5 alta: sin contraseña → 422 (ya no hay contraseña por defecto)")
    check(crear(password="MangaLa").status_code == 400, "SA5 alta: contraseña débil → 400")
    check(crear(birth_date=None).status_code == 422, "SA5 alta: sin fecha de nacimiento → 422 (ya no se inventa)")
    check(crear(birth_date=str(years_ago(10))).status_code == 400, "SA5 alta: menor de 13 años → 400")
    check(crear(role="MANGALA").status_code == 400, "SA5 alta: MANGALA → 400 (se activa desde W2 con teléfono y banco)")
    check(crear(role="DIOS").status_code == 400, "SA5 alta: rol inexistente → 400")
    check(crear(role="SUPERADMIN", username="admin_joven", email="joven@correo.hn", birth_date=str(years_ago(16))).status_code == 400,
          "SA5 alta: SUPERADMIN menor de edad → 400")
    check(crear(token_balance=5000).status_code == 400, "SA5 alta: más de 1000 Plumas iniciales → 400")
    check(crear(country_code="MX").status_code == 400, "SA5 alta: país fuera de Centroamérica → 400")
    check(crear(username="con espacio").status_code == 400, "SA5 alta: usuario con espacios → 400")
    r = crear(); lector = r.json().get("user", {})
    check(r.status_code == 200 and lector["role"] == "READER" and lector["token_balance"] == 50 and "password_hash" not in lector,
          "SA5 alta: lector creado con 50 Plumas y sin exponer el hash")
    check(q1("select count(*) from token_ledger where user_id=:u and tx_type='ADMIN_GRANT' and tokens_delta=50", u=lector["id"]) == 1,
          "SA5 alta: las Plumas iniciales quedan en token_ledger (ADMIN_GRANT)")
    check(q1("select count(*) from security_audit_logs where action='USER_CREATED' and target_user_id=:u", u=lector["id"]) == 1,
          "SA5 alta: queda en la bitácora")
    check(crear(username="LECTOR_SA5", email="otro@correo.hn").status_code == 409, "SA5 alta: usuario repetido (sin importar mayúsculas) → 409")
    L = auth(login("lector_sa5", "Lectura2026").json()["access_token"])
    check(c.get("/api/auth/me", headers=L).status_code == 200, "SA5 alta: la cuenta nueva inicia sesión con su contraseña")
    r = crear(username="admin_dos", email="admin2@mangala.lat", role="SUPERADMIN", token_balance=0)
    admin2 = r.json().get("user", {})
    check(r.status_code == 200 and q1("select severity from security_audit_logs where action='USER_CREATED' and target_user_id=:u", u=admin2.get("id")) == "CRITICAL",
          "SA5 alta: crear un SUPERADMIN queda como CRITICAL en la bitácora")

    # ======================= SA5: auto-protección =======================
    estado = lambda u, **kw: c.put(f"/api/admin/users/{u}/status", headers=kw.pop("h", A), json=kw)
    check(estado(admin_id, status="SUSPENDED", reason="prueba").status_code == 400, "auto-protección: no te puedes suspender a ti mismo")
    check(estado(admin_id, status="ACTIVE", role="READER", reason="prueba").status_code == 400, "auto-protección: no te puedes quitar el rol")
    check(c.delete(f"/api/admin/users/{admin_id}", headers=A).status_code == 400, "auto-protección: no te puedes borrar a ti mismo")
    check(estado(admin2["id"], status="SUSPENDED", reason="prueba").status_code == 403, "auto-protección: otro SUPERADMIN no se puede suspender")
    check(c.delete(f"/api/admin/users/{admin2['id']}", headers=A).status_code == 403, "auto-protección: otro SUPERADMIN no se puede borrar")
    A2 = auth(login("admin_dos", "Lectura2026").json()["access_token"])
    check(estado(admin_id, h=A2, status="SUSPENDED", reason="golpe").status_code == 403, "auto-protección: un SUPERADMIN no puede suspender al otro")
    usuarios = c.get("/api/admin/users", headers=A).json()["users"]
    marca = {u["user"]["username"]: (u["is_self"], u["is_protected"]) for u in usuarios}
    check(marca["admin"] == (True, True) and marca["admin_dos"] == (False, True) and marca["prueba"] == (False, False),
          "SA5: la lista marca tu cuenta y las protegidas para ocultar esos botones")

    # ======================= SA5: suspender, reactivar, rol y baja =======================
    check(estado(lector["id"], status="DELETED", reason="x").status_code == 400, "estado: DELETED solo con Borrar → 400")
    check(estado(lector["id"], status="BANEADO", reason="x").status_code == 400, "estado: valor inválido → 400")
    check(estado(lector["id"], status="SUSPENDED", reason="   ").status_code == 400, "estado: motivo vacío → 400")
    r = estado(lector["id"], status="SUSPENDED", reason="Spam en reseñas")
    check(r.status_code == 200 and c.get("/api/auth/me", headers=L).status_code == 403, "suspender: la sesión abierta deja de funcionar al instante")
    check(estado(lector["id"], status="SUSPENDED", reason="otra vez").status_code == 409, "suspender dos veces → 409")
    r = estado(lector["id"], status="ACTIVE", reason="Apelación aceptada")
    check(r.status_code == 200 and q1("select count(*) from security_audit_logs where action='USER_REACTIVATED' and target_user_id=:u", u=lector["id"]) == 1,
          "reactivar: queda USER_REACTIVATED en la bitácora")
    check(estado(lector["id"], status="ACTIVE", role="MANGALA", reason="x").status_code == 400, "rol MANGALA sin perfil Mangala → 400")
    check(estado(uid("carlos_hn"), status="ACTIVE", role="READER", reason="x").status_code == 400, "quitar MANGALA a quien tiene obras → 400")
    r = c.delete(f"/api/admin/users/{lector['id']}", headers=A)
    check(r.status_code == 200 and login("lector_sa5", "Lectura2026").status_code != 200, "borrar: baja lógica y ya no inicia sesión")
    check(c.delete(f"/api/admin/users/{lector['id']}", headers=A).status_code == 409, "borrar dos veces → 409")
    check(rechaza_bd("update users set status='BANEADO' where username='prueba'"), "BD: CHECK impide un estado de cuenta inválido")

    # ======================= SA5 (HU-38): KYC =======================
    sofia = uid("sofia_sv")
    cola = c.get("/api/admin/kyc", headers=A).json()["profiles"]
    fila = next((p for p in cola if p["user_id"] == sofia), None)
    check(fila is not None and fila["checklist"]["phone_verified"] is False and fila["can_verify"] is False and "phone_sms_verified" not in fila,
          "KYC: @sofia_sv está en la cola con el teléfono sin verificar (sin exponer el número)")
    kyc = lambda u, **kw: c.post(f"/api/admin/users/{u}/kyc", headers=kw.pop("h", A), json=kw)
    r = kyc(sofia, decision="VERIFIED")
    check(r.status_code == 400 and "teléfono" in r.json()["detail"], "KYC: no se aprueba sin teléfono verificado con código")
    check(kyc(sofia, decision="REJECTED", note="corto").status_code == 400, "KYC: rechazar exige motivo (10+ caracteres)")
    check(kyc(sofia, decision="TAL_VEZ").status_code == 400, "KYC: decisión inválida → 400")
    r = kyc(sofia, decision="REJECTED", note="Confirma tu teléfono con el código SMS.")
    check(r.status_code == 200 and r.json()["mangala_profile"]["verification_status"] == "REJECTED", "KYC: rechazado con motivo")
    check(kyc(sofia, decision="REJECTED", note="Confirma tu teléfono con el código SMS.").status_code == 409, "KYC: rechazar dos veces → 409")
    S = auth(login("sofia_sv").json()["access_token"])
    fin = c.get("/api/payments/studio/finance", headers=S).json()
    check("rechazada" in fin["withdraw_blocked_reason"] and "código SMS" in fin["withdraw_blocked_reason"], "KYC: W6 le muestra a la autora el motivo del rechazo")
    check(kyc(admin_id, decision="VERIFIED").status_code == 400, "KYC: nadie decide su propio KYC")
    check(kyc(uid("marco_lector"), decision="VERIFIED").status_code == 404, "KYC: cuenta sin perfil Mangala → 404")

    # Autora nueva por el flujo real: registro → OTP → activación → KYC PENDING → rechazo → corrige banco → aprobación
    tags = [t["slug"] for t in c.get("/api/auth/options").json()["tags"]][:3]
    r = c.post("/api/auth/register", json={"username": "autora_kyc", "email": "autora.kyc@correo.hn", "password": "Lectura2026",
               "full_name": "Autora KYC", "birth_date": str(years_ago(25)), "country_code": "HN", "favorite_tags": tags})
    K = auth(r.json()["access_token"]); autora = r.json()["user"]["id"]
    otp = c.post("/api/auth/phone/request-otp", headers=K, json={"phone_e164": "+50431112222"}).json()
    c.post("/api/auth/phone/verify", headers=K, json={"phone_e164": "+50431112222", "code": otp["demo_code"]})
    r = c.post("/api/auth/activate-mangala", headers=K, json={"pen_name": "autora_kyc", "display_name": "Autora KYC", "phone_e164": "+50431112222",
               "creator_role": "INTEGRAL", "bank_name": "BAC Credomatic (HN)", "bank_account_last4": "4321", "bank_currency": "HNL",
               "collab_status": "CERRADO", "social_links": {}, "sworn_originality": True})
    check(r.status_code == 200, "KYC: autora nueva activa su Estudio por el flujo real")
    fila = next(p for p in c.get("/api/admin/kyc", headers=A).json()["profiles"] if p["user_id"] == autora)
    check(fila["can_verify"] is True and fila["checklist"]["missing"] == [] and fila["checklist"]["phone_masked"] == "****2222",
          "KYC: con teléfono, banco y declaración aparece lista para aprobar")
    check(kyc(autora, decision="REJECTED", note="El banco no coincide con tu nombre.").status_code == 200, "KYC: el SuperAdmin la rechaza")
    r = c.patch("/api/auth/mangala-profile", headers=K, json={"bank_account_last4": "8765"})
    check(r.status_code == 200 and r.json()["kyc_reset"] is True and r.json()["mangala_profile"]["verification_status"] == "PENDING",
          "KYC: al corregir su banco vuelve sola a revisión (PENDING)")
    r = kyc(autora, decision="VERIFIED", note="Datos bancarios confirmados.")
    check(r.status_code == 200 and r.json()["mangala_profile"]["verification_status"] == "VERIFIED", "KYC: aprobado")
    check(q1("select count(*) from security_audit_logs where action in ('MANGALA_KYC_VERIFIED','MANGALA_KYC_REJECTED') and target_user_id=:u", u=autora) == 2,
          "KYC: cada decisión queda en la bitácora")
    check(c.get("/api/admin/kyc", headers=auth(login("prueba").json()["access_token"])).status_code == 403, "KYC: solo SUPERADMIN ve la cola")
    check(rechaza_bd("update mangala_profiles set verification_status='APROBADO' where pen_name='@autora_kyc'"), "BD: CHECK impide un estado KYC inválido")

    # SA1: no se paga un retiro si el KYC del autor no está verificado
    retiro = q1("select id from creator_payout_withdrawals where status='PENDING_REVIEW' order by id limit 1")
    perfil_retiro = q1("select mangala_profile_id from creator_payout_withdrawals where id=:i", i=retiro)
    q("update mangala_profiles set verification_status='PENDING' where id=:p", p=perfil_retiro)
    r = c.post(f"/api/admin/payouts/{retiro}/review", headers=A, json={"decision": "PAID", "review_note": "x"})
    check(r.status_code == 409 and q1("select status from creator_payout_withdrawals where id=:i", i=retiro) == "PENDING_REVIEW",
          "SA1: retiro de un autor sin KYC verificado → 409")
    q("update mangala_profiles set verification_status='VERIFIED' where id=:p", p=perfil_retiro)

    # ======================= Reportes (HU-28 → cola SA2, HU-35) =======================
    M = auth(login("marco_lector").json()["access_token"])
    marco = uid("marco_lector")
    resena = q1("select id from tournament_votes_and_reviews where review_text <> '' and not is_hidden_by_admin and user_id <> :m order by id limit 1", m=marco)
    duena = q1("select user_id from tournament_votes_and_reviews where id=:i", i=resena)
    obra_resena = q1("select work_id from tournament_votes_and_reviews where id=:i", i=resena)
    rep = lambda h, **kw: c.post("/api/reports", headers=h, json=kw)
    check(c.post("/api/reports", json={"target_type": "REVIEW", "target_id": resena, "reason": "ACOSO"}).status_code == 401, "reportar: exige sesión")
    check(len(c.get("/api/reports/reasons").json()["reasons"]) == 5, "reportar: lista pública de motivos")
    check(rep(M, target_type="REVIEW", target_id=resena, reason="ME_CAE_MAL").status_code == 400, "reportar: motivo inválido → 400")
    check(rep(M, target_type="CHAT", target_id=resena, reason="ACOSO").status_code == 400, "reportar: tipo inválido → 400")
    check(rep(M, target_type="REVIEW", target_id=999999, reason="ACOSO").status_code == 404, "reportar: contenido inexistente → 404")
    check(rep(M, target_type="REVIEW", target_id=resena, reason="OTRO", details="feo").status_code == 400, "reportar: 'Otro' exige explicar")
    D = auth(login(q1("select username from users where id=:u", u=duena)).json()["access_token"])
    check(rep(D, target_type="REVIEW", target_id=resena, reason="ACOSO").status_code == 400, "reportar: no se reporta lo propio")
    r = rep(M, target_type="REVIEW", target_id=resena, reason="SPOILER_SIN_MARCAR", details="Cuenta el final.")
    check(r.status_code == 201, "reportar: reseña reportada (201)")
    check(rep(M, target_type="REVIEW", target_id=resena, reason="ACOSO").status_code == 409, "reportar: repetir un reporte abierto → 409")
    P = auth(login("prueba").json()["access_token"])
    if duena != uid("prueba"):
        rep(P, target_type="REVIEW", target_id=resena, reason="SPOILER_SIN_MARCAR")
    else:
        rep(auth(login("elena_gt").json()["access_token"]), target_type="REVIEW", target_id=resena, reason="SPOILER_SIN_MARCAR")
    morazan = q1("select id from works where slug like 'ecos%'")
    C = auth(login("carlos_hn").json()["access_token"])
    check(rep(C, target_type="WORK", target_id=morazan, reason="PLAGIO").status_code == 400, "reportar: el autor no reporta su propia obra")
    q("insert into content_reports (reporter_user_id, target_type, target_id, reason, details, status, created_at) "
      "select :u, 'WORK', :w, 'OTRO', 'relleno de prueba', 'RESOLVED_KEPT', now() at time zone 'utc' from generate_series(1, 20)",
      u=uid("elena_gt"), w=morazan)
    check(rep(auth(login("elena_gt").json()["access_token"]), target_type="WORK", target_id=morazan, reason="PLAGIO").status_code == 429,
          "reportar: más de 20 reportes en 24 h → 429")
    check(rechaza_bd(f"insert into content_reports (reporter_user_id, target_type, target_id, reason, details, status, created_at) "
                     f"values ({marco}, 'WORK', {morazan}, 'ME_CAE_MAL', '', 'OPEN', now())"), "BD: CHECK impide un motivo de reporte inválido")

    check(c.get("/api/admin/reports", headers=M).status_code == 403, "cola SA2: solo SUPERADMIN")
    cola = c.get("/api/admin/reports", headers=A).json()
    filas = {(f["report"]["target_type"], f["report"]["target_id"]): f for f in cola["reports"]}
    f_resena = filas.get(("REVIEW", resena))
    f_comentario = next((f for f in cola["reports"] if f["report"]["target_type"] == "PAGE_COMMENT"), None)
    check(cola["open_count"] == 3 and f_resena and f_resena["open_reports_same_target"] == 2 and f_resena["target"]["text"]
          and f_resena["reporter"] and f_resena["reason_label"], "cola SA2: 3 abiertos, con vista previa, quién reporta y cuántos reportes tiene")
    check(f_comentario is not None and f_comentario["target"]["context"].startswith("Cap."), "cola SA2: el comentario sembrado muestra capítulo y página")
    rid = f_resena["report"]["id"]
    resolver = lambda i, **kw: c.post(f"/api/admin/reports/{i}/resolve", headers=A, json=kw)
    check(resolver(rid, decision="BORRAR", note="motivo largo").status_code == 400, "resolver: decisión inválida → 400")
    check(resolver(rid, decision="HIDE", note="ok").status_code == 400, "resolver: exige motivo")
    r = resolver(rid, decision="HIDE", note="Spoiler del final sin aviso.")
    check(r.status_code == 200 and r.json()["closed_reports"] == 2 and q1("select is_hidden_by_admin from tournament_votes_and_reviews where id=:i", i=resena) is True,
          "resolver HIDE: reseña oculta y se cierran los 2 reportes")
    visibles = [x["id"] for x in c.get(f"/api/works/{obra_resena}/reviews", headers=M).json()["reviews"]]
    check(resena not in visibles, "resolver HIDE: la reseña ya no aparece en M4/M7")
    check(resolver(rid, decision="KEEP", note="Cambio de opinión").status_code == 409, "resolver: un reporte cerrado no se reabre → 409")
    check(rep(P, target_type="REVIEW", target_id=resena, reason="ACOSO").status_code == 404, "reportar: contenido oculto ya no se puede reportar")
    r = resolver(f_comentario["report"]["id"], decision="KEEP", note="No revela nada importante.")
    check(r.status_code == 200 and q1("select is_hidden_by_admin from page_comments where id=:i", i=f_comentario["report"]["target_id"]) is False
          and q1("select status from content_reports where id=:i", i=f_comentario["report"]["id"]) == "RESOLVED_KEPT", "resolver KEEP: el comentario sigue visible")
    r = rep(M, target_type="WORK", target_id=morazan, reason="PLAGIO", details="Copia de otra obra.")
    r = resolver(r.json()["report_id"], decision="HIDE", note="Plagio confirmado por el equipo editorial.")
    publicas = [w.get("work", w)["id"] for w in c.get("/api/works", headers=M).json()]
    check(r.status_code == 200 and q1("select moderation_status from works where id=:w", w=morazan) == "SUSPENDED" and morazan not in publicas
          and q1("select count(*) from editorial_moderation_logs where work_id=:w and new_status='SUSPENDED'", w=morazan) == 1,
          "resolver HIDE de una obra: queda SUSPENDED, sale del catálogo y queda en la bitácora editorial")
    check(c.get("/api/admin/reports", headers=A).json()["open_count"] == 0, "cola SA2: vacía al terminar")

    # ======================= SA2: moderación, categorías y #Tags =======================
    mod = lambda w, **kw: c.put(f"/api/admin/works/{w}/moderation", headers=A, json=kw)
    check(mod(morazan, moderation_status="BORRADO", reason="x").status_code == 400, "SA2: estado editorial inválido → 400")
    check(mod(morazan, moderation_status="PUBLISHED", age_rating="PLUS_18", reason="x").status_code == 400, "SA2: +18 prohibido → 400")
    check(mod(morazan, moderation_status="PUBLISHED", category_id=99999, reason="x").status_code == 400, "SA2: categoría inexistente → 400")
    check(mod(morazan, moderation_status="PUBLISHED", title="   ", reason="x").status_code == 400, "SA2: título vacío → 400")
    check(mod(morazan, moderation_status="PUBLISHED", reason=" ").status_code == 400, "SA2: motivo vacío → 400")
    r = mod(morazan, moderation_status="published", reason="Apelación aceptada: es obra original.")
    check(r.status_code == 200 and r.json()["work"]["moderation_status"] == "PUBLISHED", "SA2: volver a publicar (acepta minúsculas)")
    check(rechaza_bd(f"update works set moderation_status='BORRADOR' where id={morazan}"), "BD: CHECK impide un estado editorial inválido")
    cat = lambda **kw: c.post("/api/admin/categories", headers=A, json=kw)
    check(cat(name="A").status_code == 400, "SA2: categoría de 1 letra → 400")
    check(cat(name="Ciencia Ficción Maya").status_code == 200 and cat(name="Ciencia Ficción Maya").status_code == 409, "SA2: categoría nueva y repetida → 409")
    tag = lambda **kw: c.post("/api/admin/tags", headers=A, json=kw)
    check(tag(slug="con espacio", display_name="x").status_code == 400, "SA2: #Tag con espacios → 400")
    check(tag(slug="#Volcanes", display_name="Volcanes", tag_type="CLIMA").status_code == 400, "SA2: tipo de #Tag inválido → 400")
    n_tags = q1("select count(*) from tags")
    existente = q1("select slug from tags order by id limit 1")
    r = tag(slug=existente.lower(), display_name="Renombrado", tag_type="THEME")
    check(r.status_code == 200 and r.json()["status"] == "updated" and q1("select count(*) from tags") == n_tags, "SA2: #Tag con otras mayúsculas reactiva el existente, no duplica")
    check(tag(slug="Volcanes", display_name="Volcanes", tag_type="region").json().get("tag", {}).get("slug") == "#Volcanes", "SA2: #Tag nuevo (agrega #)")

    # ======================= SA3 (HU-36): torneos =======================
    torneo = {"name": "Torneo Diciembre 2026 — Liga Abierta", "league": "ABIERTA", "format": "ALL", "starts_at": iso(5), "genre_freeze_at": iso(28),
              "ends_at": iso(35), "min_verified_readers": 30, "proof_min_scroll_pct": 75, "proof_min_seconds": 45, "presale_goal_copies": 100,
              "prize_description": "Preventa física de 100 copias"}
    tor = lambda **kw: c.post("/api/admin/tournaments", headers=A, json={**torneo, **kw})
    check(tor(genre_freeze_at=iso(40)).status_code == 400, "SA3: congelación después del cierre → 400")
    check(tor(starts_at=iso(-40), genre_freeze_at=iso(-35), ends_at=iso(-30)).status_code == 400, "SA3: torneo que ya terminó → 400")
    check(tor(genre_freeze_at=iso(6), ends_at=iso(7)).status_code == 400, "SA3: torneo de 2 días → 400")
    check(tor(proof_min_scroll_pct=30).status_code == 400, "SA3: Proof-of-Read menor a 50 % → 400")
    check(tor(league="PRO").status_code == 400, "SA3: liga inválida → 400")
    r1, r2 = tor(), tor()
    check(r1.status_code == 200 and r1.json()["tournament"]["status"] == "SCHEDULED", "SA3: torneo futuro queda SCHEDULED")
    check(r2.status_code == 200 and r2.json()["tournament"]["slug"] != r1.json()["tournament"]["slug"], "SA3: mismo nombre → slug distinto")
    r = tor(name="Torneo Relámpago", starts_at=iso(-1), genre_freeze_at=iso(10), ends_at=iso(15))
    check(r.status_code == 200 and r.json()["tournament"]["status"] == "ACTIVE", "SA3: torneo que ya empezó queda ACTIVE")
    check(rechaza_bd("update tournament_editions set league='PRO' where id=1"), "BD: CHECK impide una liga inválida")

    novatos = q1("select id from tournament_editions where slug='torneo-2026-11-novatos'")
    serializados = q1("select id from tournament_editions where slug='torneo-2026-11-serializados'")
    jade = q1("select id from works where slug='sombra-de-jade'")
    nahual = q1("select id from works where slug='el-ultimo-nahual'")
    gana = lambda t, w, **kw: c.post(f"/api/admin/tournaments/{t}/declare-winner", headers=A, json={"winner_work_id": w, **kw})
    check(gana(serializados, nahual, force_early_close=True).status_code == 409, "SA3: torneo que ya tiene ganador → 409")
    check(gana(novatos, nahual, force_early_close=True).status_code == 400, "SA3: obra no inscrita en ese torneo → 400")
    r = gana(novatos, jade)
    check(r.status_code == 409 and "cierre anticipado" in r.json()["detail"], "SA3: antes del cierre exige confirmar el cierre anticipado")
    q("update tournament_enrollments set is_disqualified=true where tournament_id=:t and work_id=:w", t=novatos, w=morazan)
    check(gana(novatos, morazan, force_early_close=True).status_code == 400, "SA3: obra descalificada no gana")
    q("update tournament_editions set min_verified_readers=1000 where id=:t", t=novatos)
    check(gana(novatos, jade, force_early_close=True).status_code == 400, "SA3: sin el mínimo de lectores verificados no gana")
    q("update tournament_editions set min_verified_readers=30 where id=:t", t=novatos)
    check(gana(novatos, jade, force_early_close=True, unit_price_usd=0).status_code == 400, "SA3: precio por copia fuera de rango → 400")
    r = gana(novatos, jade, force_early_close=True); d = r.json()
    check(r.status_code == 200 and d["presale"]["reserved_copies"] == 0 and d["presale"]["closes_at"] and d["early_close"] is True
          and d["presale"]["unit_price_usd"] == 12.0, "SA3: ganador certificado; preventa en 0 copias, con cierre y precio de SA4")
    check(q1("select is_winner from tournament_enrollments where tournament_id=:t and work_id=:w", t=novatos, w=jade) is True
          and q1("select status from tournament_editions where id=:t", t=novatos) == "CLOSED", "SA3: inscripción ganadora y torneo cerrado")
    check(q1("select severity from security_audit_logs where action='TOURNAMENT_WINNER_CERTIFIED' order by id desc limit 1") == "WARN",
          "SA3: el cierre anticipado queda como WARN en la bitácora")
    check(gana(novatos, jade, force_early_close=True).status_code == 409, "SA3: certificar dos veces → 409")
    publicas = c.get("/api/public/presales").json()
    check(any(p["work"]["id"] == jade for p in publicas["presales"]), "SA3: la preventa nueva aparece en la landing (W1)")

print("FALLOS:", fallos)
raise SystemExit(1 if fallos else 0)
