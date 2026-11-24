"""Prueba de la base para Dev 2 (validación compartida, subida segura de imágenes, tareas automáticas y SA3)."""
from io import BytesIO

from tests.apoyo import (
    ADMIN_PASSWORD, auth, check, cliente, login, q, q1, terminar, utc_iso,
)

from PIL import Image

from app import jobs
from app.media import MEDIA_DIR


def imagen(formato="JPEG", size=(1200, 900), color=(200, 60, 40), exif_gps=False, modo="RGB"):
    img = Image.new(modo, size, color)
    out = BytesIO()
    extra = {}
    if exif_gps:
        exif = Image.Exif()
        exif[0x0110] = "Telefono de prueba"  # Model
        exif[0x8825] = {1: "N", 2: (14.0, 5.0, 0.0)}  # GPSInfo
        extra["exif"] = exif.tobytes()
    img.save(out, formato, **extra)
    return out.getvalue()


def ruta(url):
    return MEDIA_DIR / url[len("/media/"):]


with cliente() as c:
    A = auth(login(c, "admin", ADMIN_PASSWORD))
    P = auth(login(c, "prueba"))
    M = auth(login(c, "marco_lector"))

    # ======================= Subida segura de imágenes (media.py) =======================
    subir = lambda h, data, nombre="foto.jpg", **form: c.post("/api/auth/me/media", headers=h,
                                                             files={"file": (nombre, data)}, data=form)
    check(c.post("/api/auth/me/media", files={"file": ("a.jpg", imagen())}).status_code == 401, "media: exige sesión")
    check(subir(M, imagen(), kind="sticker").status_code == 400, "media: tipo inválido → 400")
    check(subir(M, imagen(), kind="avatar", target="mangala").status_code == 404, "media: un lector sin perfil Mangala no sube banner de autor → 404")
    check(subir(M, b"%PDF-1.7 ...", "capitulo.pdf", kind="avatar").status_code == 400, "media: PDF rechazado")
    check(subir(M, b"no soy una imagen", "trampa.png", kind="avatar").status_code == 400, "media: texto con extensión .png → 400 (decide el contenido)")
    gif = BytesIO(); Image.new("RGB", (10, 10)).save(gif, "GIF")
    check(subir(M, gif.getvalue(), "a.gif", kind="avatar").status_code == 400, "media: GIF no permitido")
    check(subir(M, b"\xff\xd8" + b"0" * (5 * 1024 * 1024 + 10), kind="avatar").status_code == 413, "media: avatar de más de 5 MB → 413")
    check(subir(M, imagen("PNG", size=(8000, 6000)), "enorme.png", kind="banner").status_code == 400, "media: 48 megapíxeles → 400 (bomba de descompresión)")
    r = subir(M, imagen(exif_gps=True), kind="avatar"); d = r.json()
    url1 = d.get("url", "")
    guardada = Image.open(ruta(url1)) if url1 else None
    check(r.status_code == 200 and url1.startswith("/media/avatar/") and url1.endswith(".webp") and d["width"] == 512 and d["height"] == 512,
          "media: avatar guardado como WebP cuadrado 512×512 con nombre aleatorio")
    check(guardada is not None and guardada.format == "WEBP" and not guardada.getexif(), "media: se borran los metadatos EXIF (GPS, modelo)")
    check(d.get("user", {}).get("avatar_url") == url1 and c.get(url1).status_code == 200, "media: queda en la cuenta y se sirve en /media")
    url2 = subir(M, imagen(color=(10, 90, 200)), kind="avatar").json()["url"]
    check(url2 != url1 and not ruta(url1).exists() and ruta(url2).exists(), "media: al reemplazar el avatar se borra el archivo anterior")
    r = subir(P, imagen("PNG", size=(3000, 1000), modo="RGBA", color=(0, 0, 0, 0)), "banner.png", kind="banner", target="mangala")
    check(r.status_code == 200 and r.json()["width"] == 1600 and r.json()["mangala_profile"]["banner_url"] == r.json()["url"],
          "media: banner del autor reducido a 1600 px y guardado en su perfil Mangala")
    check(c.patch("/api/auth/me", headers=M, json={"avatar_url": "https://otro-sitio.com/x.jpg"}).status_code == 400, "media: enlace externo rechazado")
    check(c.patch("/api/auth/me", headers=M, json={"avatar_url": "/media/../app/main.py"}).status_code == 400, "media: ruta con .. rechazada")
    r = c.patch("/api/auth/me", headers=M, json={"avatar_url": None})
    check(r.status_code == 200 and r.json()["user"]["avatar_url"] is None and not ruta(url2).exists(), "media: quitar el avatar borra el archivo")

    # ======================= Tareas automáticas (jobs.py) =======================
    estado = c.get("/api/admin/jobs", headers=A).json()
    nombres = {j["name"] for j in estado["jobs"]}
    check(estado["enabled"] is False and {"torneos_programados", "preventas_vencidas"} <= nombres, "jobs: lista las tareas (apagadas solas en pruebas)")
    check(c.get("/api/admin/jobs", headers=M).status_code == 403, "jobs: solo SUPERADMIN")
    check(c.post("/api/admin/jobs/no_existe/run", headers=A).status_code == 404, "jobs: tarea inexistente → 404")

    r = c.post("/api/admin/tournaments", headers=A, json={"name": "Torneo de Prueba Jobs", "league": "ABIERTA", "format": "ALL",
               "starts_at": utc_iso(3), "genre_freeze_at": utc_iso(20), "ends_at": utc_iso(30), "prize_description": "Premio"})
    tid = r.json()["tournament"]["id"]
    q("update tournament_editions set starts_at = now() at time zone 'utc' - interval '1 hour' where id=:t", t=tid)
    r = c.post("/api/admin/jobs/torneos_programados/run", headers=A).json()
    check(r["last_ok"] is True and q1("select status from tournament_editions where id=:t", t=tid) == "ACTIVE"
          and q1("select count(*) from security_audit_logs where action='TOURNAMENT_STARTED' and actor_user_id is null") == 1,
          "jobs: el torneo programado pasa a ACTIVE en su fecha (actor: Sistema)")

    nahual = q1("select id from presale_campaigns where work_id=(select id from works where slug='el-ultimo-nahual')")
    retenidos = q1("select count(*) from commerce_orders where escrow_status='HELD_ESCROW'")
    q("update presale_campaigns set closes_at = now() at time zone 'utc' - interval '1 day' where id=:p", p=nahual)
    check(all(p["id"] != nahual for p in c.get("/api/public/presales").json()["presales"]),
          "jobs: la landing ya no muestra la preventa vencida")
    r = c.post("/api/admin/jobs/preventas_vencidas/run", headers=A).json()
    check(r["last_ok"] is True and q1("select escrow_status from presale_campaigns where id=:p", p=nahual) == "REFUNDED",
          "jobs: preventa vencida sin meta → REFUNDED solo")
    check(q1("select count(*) from commerce_orders where escrow_status='HELD_ESCROW'") < retenidos
          and q1("select count(*) from creator_earnings where source_type='PRESALE' and net_usd < 0") >= 1,
          "jobs: pedidos reembolsados y ganancias compensadas (libro de solo inserción)")
    r2 = c.post("/api/admin/jobs/preventas_vencidas/run", headers=A).json()
    check(r2["last_ok"] is True and "Ninguna" in r2["last_summary"], "jobs: correrla otra vez no vuelve a reembolsar")

    @jobs.job("tarea_rota_de_prueba", every_minutes=1, description="Falla a propósito")
    def _rota(session):
        raise RuntimeError("falla simulada")
    r = c.post("/api/admin/jobs/tarea_rota_de_prueba/run", headers=A)
    check(r.status_code == 200 and r.json()["last_ok"] is False and "falla simulada" in r.json()["last_summary"]
          and c.get("/api/health").status_code == 200, "jobs: una tarea que falla queda anotada y el servidor sigue arriba")
    jobs.JOBS.pop("tarea_rota_de_prueba")
    antes = {n: t.runs for n, t in jobs.JOBS.items()}
    for t in jobs.JOBS.values():
        t.last_started = None
    jobs.run_due()
    check(all(jobs.JOBS[n].runs == antes[n] + 1 for n in antes), "jobs: run_due corre las tareas pendientes")

    # ======================= SA3: evaluación editorial y descalificación =======================
    novatos = q1("select id from tournament_editions where slug='torneo-2026-11-novatos'")
    jade = q1("select id from works where slug='sombra-de-jade'")
    morazan = q1("select id from works where slug like 'ecos%'")
    rev = lambda t, w, h=A, **kw: c.put(f"/api/admin/tournaments/{t}/enrollments/{w}", headers=h, json=kw)
    check(rev(novatos, jade, h=P, editorial_score=90, reason="porque sí").status_code == 403, "SA3: solo SUPERADMIN")
    check(rev(99999, jade, editorial_score=90, reason="motivo válido").status_code == 404, "SA3: torneo inexistente → 404")
    check(rev(novatos, 99999, editorial_score=90, reason="motivo válido").status_code == 404, "SA3: obra no inscrita → 404")
    check(rev(novatos, jade, reason="motivo válido").status_code == 400, "SA3: sin cambios indicados → 400")
    check(rev(novatos, jade, editorial_score=90, reason="no").status_code == 400, "SA3: motivo obligatorio")
    check(rev(novatos, jade, editorial_score=150, reason="motivo válido").status_code == 400, "SA3: evaluación fuera de 0–100 → 400")
    r = rev(novatos, jade, editorial_score=87.5, reason="Guion sólido y arte consistente.")
    check(r.status_code == 200 and r.json()["enrollment"]["editorial_score"] == 87.5
          and q1("select count(*) from security_audit_logs where action='TOURNAMENT_ENROLLMENT_REVIEWED'") == 1,
          "SA3: evaluación editorial guardada (10 % del puntaje) y auditada")
    check(rev(novatos, jade, editorial_score=87.5, reason="otra vez igual").status_code == 409, "SA3: sin cambios reales → 409")
    en_top = lambda: any(w["work"]["id"] == morazan for liga in c.get("/api/public/tournament/top").json()["leagues"] for w in liga["top"])
    antes_top = en_top()
    r = rev(novatos, morazan, disqualified=True, reason="Votos comprados detectados en la auditoría.")
    check(antes_top and r.status_code == 200 and r.json()["enrollment"]["is_disqualified"] is True and not en_top(),
          "SA3: obra descalificada sale del top público (antes sí estaba)")
    check(rev(novatos, morazan, disqualified=False, reason="Apelación aceptada.").json()["enrollment"]["is_disqualified"] is False,
          "SA3: obra reincorporada")
    c.post(f"/api/admin/tournaments/{novatos}/declare-winner", headers=A, json={"winner_work_id": jade, "force_early_close": True})
    check(rev(novatos, jade, editorial_score=10, reason="Cambio tardío.").status_code == 409, "SA3: con el torneo cerrado ya no se cambian puntajes")

    # Preventa que sí llegó a la meta → imprenta
    camp = q1("select id from presale_campaigns where work_id=:w", w=jade)
    q("update presale_campaigns set reserved_copies = goal_copies, closes_at = now() at time zone 'utc' - interval '1 hour' where id=:p", p=camp)
    c.post("/api/admin/jobs/preventas_vencidas/run", headers=A)
    check(q1("select escrow_status from presale_campaigns where id=:p", p=camp) == "IN_PRINTING", "jobs: preventa vencida con meta cumplida → IN_PRINTING")

terminar()
