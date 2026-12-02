"""
HU-03: cambiar y recuperar la contraseña; HU-38: restablecerla desde SA5.

Reglas que se comprueban:
- Cambiar con sesión: pide la contraseña actual, valida la nueva, cierra las demás sesiones y devuelve
  un token nuevo. 5 intentos con la contraseña actual equivocada bloquean el cambio 15 minutos.
- Recuperar: la respuesta de "olvidé mi contraseña" es igual exista o no la cuenta y nunca trae el código;
  el código (6 dígitos) solo vale si se pidió hace menos de 30 minutos, se vuelve inútil al usarlo y
  hay límites de pedidos y de intentos fallidos.
- SA5: contraseña temporal que se muestra una sola vez, obliga a cambiarla al entrar y solo deja ver el
  perfil hasta entonces; las cuentas SuperAdmin están protegidas.
Se ejecuta desde backend/ con una base PostgreSQL nueva:  bash tests/run_all.sh
"""
import contextlib
import io
import re
import time

from tests.apoyo import ADMIN_PASSWORD, DEMO_PASSWORD, auth, check, cliente, login, q, q1, terminar

from app.auth import hash_password

NUEVA = "OtraClave-2026"


def crear_lector(username):
    return q1("""insert into users (username, email, password_hash, full_name, birth_date, is_over_16, country_code,
                                   role, status, token_balance, has_mangala_pass, reader_theme_pref, reader_font_size,
                                   reader_font_family, reader_line_height, bio, created_at)
                 values (:u, :e, :pw, 'Lector Contraseñas', '2000-01-01', true, 'HN', 'READER', 'ACTIVE', 0, false,
                         'OLED', 18, 'SANS', 1.5, '', now()) returning id""",
              u=username, e=f"{username}@mangala.lat", pw=hash_password(DEMO_PASSWORD))


def pedir_codigo(c, identifier):
    salida = io.StringIO()
    with contextlib.redirect_stdout(salida):
        r = c.post("/api/auth/password/forgot", json={"identifier": identifier})
    encontrado = re.findall(r"contraseña de @\S+: (\d{6})", salida.getvalue())
    return r, (encontrado[-1] if encontrado else None)


with cliente() as c:
    A = auth(login(c, "admin", ADMIN_PASSWORD))

    # ======================= Cambiar con sesión =======================
    crear_lector("clave_uno")
    tok_a = login(c, "clave_uno")
    time.sleep(1.1)  # el token viejo debe quedar emitido antes del cambio
    tok_b = login(c, "clave_uno")
    B = auth(tok_b)
    check(c.post("/api/auth/me/password", json={"current_password": DEMO_PASSWORD, "new_password": NUEVA}).status_code == 401,
          "cambiar: sin sesión → 401")
    r = c.post("/api/auth/me/password", headers=B, json={"current_password": "equivocada-1", "new_password": NUEVA})
    check(r.status_code == 400 and "actual" in r.json()["detail"], "cambiar: contraseña actual equivocada → 400")
    check(c.post("/api/auth/me/password", headers=B, json={"current_password": DEMO_PASSWORD, "new_password": "corta1"}).status_code == 400,
          "cambiar: contraseña nueva débil → 400")
    check(c.post("/api/auth/me/password", headers=B, json={"current_password": DEMO_PASSWORD, "new_password": DEMO_PASSWORD}).status_code == 400,
          "cambiar: la nueva igual a la actual → 400")
    time.sleep(1.1)
    r = c.post("/api/auth/me/password", headers=B, json={"current_password": DEMO_PASSWORD, "new_password": NUEVA})
    check(r.status_code == 200 and r.json()["access_token"] and "password_hash" not in r.json()["user"],
          "cambiar: éxito devuelve un token nuevo y nunca el hash")
    nuevo = auth(r.json()["access_token"])
    check(c.get("/api/auth/me", headers=nuevo).status_code == 200, "cambiar: el token nuevo sigue con sesión en este dispositivo")
    viejo = c.get("/api/auth/me", headers=auth(tok_a))
    check(viejo.status_code == 401 and "contraseña cambió" in viejo.json()["detail"], "cambiar: las sesiones anteriores se cierran (401)")
    check(c.post("/api/auth/login", json={"identifier": "clave_uno", "password": DEMO_PASSWORD}).status_code == 401,
          "cambiar: la contraseña vieja ya no entra")
    check(c.post("/api/auth/login", json={"identifier": "clave_uno", "password": NUEVA}).status_code == 200,
          "cambiar: la contraseña nueva sí entra")
    check(q1("select count(*) from security_audit_logs where action='PASSWORD_CHANGED' and target_user_id=(select id from users where username='clave_uno')") == 1,
          "cambiar: queda en la bitácora")

    crear_lector("clave_dos")
    D = auth(login(c, "clave_dos"))
    for _ in range(5):
        c.post("/api/auth/me/password", headers=D, json={"current_password": "mala-123", "new_password": NUEVA})
    check(c.post("/api/auth/me/password", headers=D, json={"current_password": DEMO_PASSWORD, "new_password": NUEVA}).status_code == 429,
          "cambiar: 5 intentos con la contraseña actual equivocada bloquean 15 minutos → 429")

    # ======================= Recuperar con código =======================
    crear_lector("clave_tres")
    tok_viejo = login(c, "clave_tres")
    r_x, cod_x = pedir_codigo(c, "no_existe_nadie")
    r, codigo = pedir_codigo(c, "clave_tres@mangala.lat")
    check(r.status_code == 200 and r_x.status_code == 200 and r.json()["detail"] == r_x.json()["detail"] and cod_x is None,
          "olvidé: misma respuesta exista o no la cuenta (no revela quién está registrado)")
    check(codigo is not None and codigo not in r.text, "olvidé: el código va al log del servidor, nunca en la respuesta")
    malo = f"{(int(codigo) + 1) % 1_000_000:06d}"
    r = c.post("/api/auth/password/reset", json={"identifier": "clave_tres", "code": malo, "new_password": NUEVA})
    check(r.status_code == 400, "restablecer: código incorrecto → 400")
    check(c.post("/api/auth/password/reset", json={"identifier": "clave_tres", "code": codigo, "new_password": "debil"}).status_code == 400,
          "restablecer: contraseña nueva débil → 400")
    time.sleep(1.1)
    r = c.post("/api/auth/password/reset", json={"identifier": "clave_tres", "code": codigo, "new_password": NUEVA})
    check(r.status_code == 200, "restablecer: código correcto → 200")
    check(c.get("/api/auth/me", headers=auth(tok_viejo)).status_code == 401, "restablecer: cierra todas las sesiones anteriores")
    check(c.post("/api/auth/login", json={"identifier": "clave_tres", "password": NUEVA}).status_code == 200,
          "restablecer: entra con la contraseña nueva")
    check(c.post("/api/auth/password/reset", json={"identifier": "clave_tres", "code": codigo, "new_password": "Tercera-2026"}).status_code == 400,
          "restablecer: el mismo código no sirve dos veces")

    crear_lector("clave_cuatro")
    from sqlmodel import Session
    from app.database import engine
    from app.models import User
    from app.routers import auth_router
    with Session(engine) as s:
        u4 = s.exec(auth_router.select(User).where(User.username == "clave_cuatro")).one()
        sin_pedir = auth_router._reset_code(u4, auth_router._reset_window(auth_router.datetime.utcnow()))
    check(c.post("/api/auth/password/reset", json={"identifier": "clave_cuatro", "code": sin_pedir, "new_password": NUEVA}).status_code == 400,
          "restablecer: un código no sirve si nadie lo pidió")
    pedir_codigo(c, "clave_cuatro")
    for _ in range(4):
        c.post("/api/auth/password/reset", json={"identifier": "clave_cuatro", "code": "000000", "new_password": NUEVA})
    r = c.post("/api/auth/password/reset", json={"identifier": "clave_cuatro", "code": sin_pedir, "new_password": NUEVA})
    check(r.status_code == 429, "restablecer: 5 códigos fallidos bloquean la recuperación → 429")

    crear_lector("clave_cinco")
    codigos = [pedir_codigo(c, "clave_cinco")[1] for _ in range(4)]
    check(all(codigos[:3]) and codigos[3] is None, "olvidé: máximo 3 pedidos por hora (el 4.º no genera código)")

    # ======================= SA5: contraseña temporal =======================
    uid6 = crear_lector("clave_seis")
    tok6 = login(c, "clave_seis")
    time.sleep(1.1)
    check(c.post(f"/api/admin/users/{uid6}/reset-password", headers=auth(tok6)).status_code == 403,
          "SA5: un lector no puede restablecer contraseñas → 403")
    r = c.post(f"/api/admin/users/{uid6}/reset-password", headers=A)
    temporal = r.json().get("temporary_password", "")
    check(r.status_code == 200 and re.search(r"[A-Za-z]", temporal) and re.search(r"\d", temporal) and len(temporal) >= 12,
          "SA5: genera una contraseña temporal válida y la muestra una vez")
    check(c.get("/api/auth/me", headers=auth(tok6)).status_code == 401, "SA5: cierra las sesiones de esa cuenta")
    r = c.post("/api/auth/login", json={"identifier": "clave_seis", "password": temporal})
    check(r.status_code == 200 and r.json()["must_change_password"] is True, "SA5: el login avisa que debe cambiar la contraseña")
    T = auth(r.json()["access_token"])
    check(c.get("/api/auth/me", headers=T).status_code == 200, "contraseña temporal: puede ver su perfil")
    r = c.get("/api/payments/wallet", headers=T)
    check(r.status_code == 403 and "temporal" in r.json()["detail"], "contraseña temporal: el resto de la App queda bloqueado → 403")
    check(c.get("/api/works", headers=T).status_code == 200, "contraseña temporal: el catálogo público sigue abierto")
    time.sleep(1.1)
    r = c.post("/api/auth/me/password", headers=T, json={"current_password": temporal, "new_password": NUEVA})
    check(r.status_code == 200 and r.json()["user"]["must_change_password"] is False, "contraseña temporal: al cambiarla se libera la cuenta")
    check(c.get("/api/payments/wallet", headers=auth(r.json()["access_token"])).status_code == 200,
          "contraseña temporal: con la nueva ya usa la App normal")
    check(q1("select severity from security_audit_logs where action='ADMIN_PASSWORD_RESET' and target_user_id=:u", u=uid6) == "WARN",
          "SA5: el restablecimiento queda en la bitácora")

    uid_admin = q1("select id from users where username='admin'")
    check(c.post(f"/api/admin/users/{uid_admin}/reset-password", headers=A).status_code == 400,
          "SA5: el SuperAdmin no se restablece a sí mismo desde la consola")
    otro_admin = q1("""insert into users (username, email, password_hash, full_name, birth_date, is_over_16, country_code, role,
                                         status, token_balance, has_mangala_pass, reader_theme_pref, reader_font_size,
                                         reader_font_family, reader_line_height, bio, created_at)
                       values ('admin_dos', 'admin_dos@mangala.lat', :pw, 'Otro Admin', '1990-01-01', true, 'HN', 'SUPERADMIN',
                               'ACTIVE', 0, false, 'OLED', 18, 'SANS', 1.5, '', now()) returning id""", pw=hash_password(ADMIN_PASSWORD))
    check(c.post(f"/api/admin/users/{otro_admin}/reset-password", headers=A).status_code == 403,
          "SA5: las cuentas SuperAdmin están protegidas → 403")
    q("update users set status='DELETED' where username='clave_cinco'")
    uid5 = q1("select id from users where username='clave_cinco'")
    check(c.post(f"/api/admin/users/{uid5}/reset-password", headers=A).status_code == 409, "SA5: cuenta dada de baja → 409")

terminar()
