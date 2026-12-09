# Backend MangaLa — Guía para el equipo (Dev 1 y Dev 2)

FastAPI + SQLModel + PostgreSQL 16. Corre en el Raspberry Pi y se publica solo al fusionar en `main`
(ver el README principal). Esta guía explica **dónde va cada cosa y las reglas que todos seguimos**,
para que cualquier endpoint nuevo se comporte igual que los que ya existen.

## 1. Quién es dueño de qué

| Archivo | Dueño | Qué contiene |
| :--- | :--- | :--- |
| `routers/auth_router.py` | Dev 1 | Registro, login, cuenta (`/me`), imágenes de perfil, OTP, perfil Mangala (HU-01 a HU-04) |
| `routers/payments_router.py` | Dev 1 | Plumas, checkout, suscripciones, desbloqueo, W6 y retiros (HU-05 a HU-09, HU-11) |
| `routers/admin_router.py` | Dev 1 | Consola SA1–SA5 (HU-34 a HU-38) y tareas automáticas |
| `routers/public_router.py` | Dev 1 | Landing W1 sin sesión (HU-10) |
| `routers/reports_router.py` | Dev 1 | Reportes de la comunidad → cola SA2 |
| `routers/works_router.py` | Dev 2 | Obras, capítulos, subida de páginas, duplas, glosario, reseñas (HU-12 a HU-16, HU-19, HU-26) |
| `routers/reader_router.py` | Dev 2 | Telemetría, voto *Proof-of-Read*, torneo, retención W3 (HU-17 a HU-25) |
| `routers/community_router.py` *(por crear)* | Dev 2 | Likes, listas, Top 4, seguir autores, estanterías, perfiles públicos, offline (HU-27 a HU-33) |
| `finance.py`, `validation.py`, `media.py`, `jobs.py`, `auth.py` | Dev 1 (los usan todos) | Reglas compartidas. Si necesitas cambiarlas, avisa en el PR. |
| `visibility.py` | Compartido | Quién ve qué obra, candado +16, perfil público del autor |
| `models.py` + `migrations/` | Compartido | Toda tabla o columna nueva va con su migración (README principal, "Cambiar la base de datos") |

Las 46 tablas ya existen, incluidas las de comunidad (`review_likes`, `curated_lists`, `curated_list_items`,
`curated_list_reactions`, `user_top_favorites`, `user_badges`, `author_follows`, `reading_shelves`,
`page_comments`, `panel_clips`, `offline_encrypted_downloads`, `digital_volumes`, `volume_purchases`):
**para empezar no hace falta ninguna migración**.

## 2. Plantilla de un endpoint

```python
from datetime import timedelta
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlmodel import Session, select

from ..auth import get_current_user
from ..database import get_session
from ..models import CuratedList, User
from ..validation import audit, bad, check_rate, clean_text, optional_text

router = APIRouter(prefix="/api/community", tags=["7. Comunidad (M7, M8, M9, M11)"])


class ListCreateRequest(BaseModel):
    title: str
    description: str = ""
    is_public: bool = True


@router.post("/lists", status_code=status.HTTP_201_CREATED)
def create_curated_list(
    payload: ListCreateRequest,
    current_user: User = Depends(get_current_user),      # 401 sin sesión, 403 si la cuenta está suspendida
    session: Session = Depends(get_session),
):
    """M7 / M8 (HU-29): crea una lista curada. Máximo 20 listas por día."""
    title = clean_text(payload.title, "El título de la lista", 80)
    description = optional_text(payload.description, "La descripción", 500)
    check_rate(session, CuratedList, CuratedList.owner_user_id, current_user.id, 20, timedelta(days=1),
               "Creaste demasiadas listas hoy.")
    lista = CuratedList(owner_user_id=current_user.id, title=title, description=description, is_public=payload.is_public)
    session.add(lista)
    session.commit()
    session.refresh(lista)
    return {"status": "created", "list": lista}
```

Después: registra el router en `app/main.py` (`app.include_router(...)`), agrega sus pruebas y documenta
las rutas en `AI_CONTEXT.md` (sección 6).

## 3. Reglas de la casa

1. **Errores en español y con el código correcto** (`validation.bad`): 400 dato inválido · 401 sin sesión ·
   403 sin permiso · 404 no existe *o no lo puede ver* · 409 conflicto (duplicado, ya resuelto) · 413 archivo
   muy grande · 429 demasiados intentos. La App Móvil y la web muestran `detail` tal cual.
2. **Valida todo lo que llega**: textos con `clean_text`/`optional_text` (largo máximo siempre), listas cerradas
   con `choice`, números con `int_range`. Nunca confíes en el precio, el saldo ni el autor que manda el cliente.
3. **Permisos**: `get_current_user` (sesión obligatoria), `get_optional_user` (pública con extras si hay sesión),
   `get_current_superadmin` (SA). Para obras usa `is_work_visible` y `is_age_blocked` (+16) de `visibility.py`.
4. **Datos privados**: del autor solo se expone `public_profile()` (nunca teléfono, banco ni ganancias). De un
   lector, nunca correo, fecha de nacimiento ni saldo en rutas públicas.
5. **Contenido oculto por moderación**: filtra siempre `is_hidden_by_admin == False` en reseñas y comentarios,
   obras que no estén `PUBLISHED` y listas con `is_public == False`. El SuperAdmin oculta desde la cola de SA2.
6. **Dinero solo por `finance.py`**: `lock_user()` y luego `spend_tokens()` / `add_tokens()`. Nunca cambies
   `token_balance` a mano: el libro `token_ledger` y las ganancias del autor deben cuadrar.
7. **Bitácora**: todo lo sensible (dinero, moderación, permisos, cuentas) deja una fila con `validation.audit`.
8. **Fechas** siempre `datetime.utcnow()` (UTC sin zona). Si llegan con zona, `naive_utc()`.
9. **Listas largas paginadas** con `page_params(limit, offset)`; nunca devuelvas una tabla completa.
10. **Anti-spam**: toda acción que un usuario puede repetir (comentar, reportar, dar like) lleva `check_rate`
    o una regla `UNIQUE` en la base.
11. **Imágenes** solo por `media.py` (ver abajo). **Tareas periódicas** solo por `jobs.py`.
12. **Pruebas**: cada regla nueva lleva su comprobación en `tests/prueba_<tema>.py` (ver abajo). Sin pruebas
    en verde no se fusiona.

## 4. Imágenes subidas por usuarios (`app/media.py`)

```python
from fastapi import File, UploadFile
from ..media import read_upload, save_image

raw = await read_upload(file, "panel_clip")   # lee por partes; 413 si pasa del límite
saved = save_image(raw, "panel_clip")         # 400 si no es JPG/PNG/WebP, si es PDF o si es una "bomba"
clip.image_url = saved.url                    # "/media/panel_clip/<aleatorio>.webp"
```

Tipos disponibles (`PRESETS`): `avatar` (5 MB, 512×512 cuadrado), `banner` (8 MB, 1600 px), `cover`
(8 MB, 1200 px), `panel_clip` (8 MB, 1920 px), `page` (15 MB, 2400 px) y `strip` (15 MB, páginas de webtoon:
1600 px de **ancho**, el alto queda libre hasta 16383 px). Siempre se vuelve a codificar a WebP,
así se borran los metadatos (GPS, modelo del teléfono). `saved.sha256` es la huella del archivo original
(sirve como sello de autoría). Para reemplazar una imagen, `delete_uploaded(url_vieja)`.

La subida de capítulos (`works_router.upload_chapter_normalized`), la portada (`/cover`) y las ilustraciones de
novela (`/illustrations`) ya usan `media.py`. Si un paso falla después de guardar imágenes, bórralas con
`delete_uploaded` (así lo hace la subida de capítulos) para no dejar archivos sueltos.

## 5. Tareas automáticas (`app/jobs.py`)

El backend revisa cada minuto qué tareas tocan y las corre en un hilo aparte (sin entrar al Raspberry Pi).
El SuperAdmin ve su estado en `GET /api/admin/jobs` y puede correr una al instante con
`POST /api/admin/jobs/{nombre}/run`.

| Tarea | Cada | Qué hace |
| :--- | :--- | :--- |
| `torneos_programados` | 5 min | Pasa a `ACTIVE` los torneos `SCHEDULED` cuya fecha de inicio llegó |
| `preventas_vencidas` | 15 min | Cierra preventas vencidas: imprenta si llegaron a la meta; si no, reembolso del 100 % |
| `puntajes_torneo` | 10 min | Recalcula el puntaje oficial 40/35/15/10 de los torneos activos (`app/torneo.py`) |

Para agregar una (así está hecha `puntajes_torneo`):

```python
# app/torneo.py
from .jobs import job

@job("puntajes_torneo", every_minutes=10, description="Recalcula final_score 40/35/15/10")
def recalcular_puntajes(session):
    ...                               # usa la sesión que recibe; NO hagas commit (lo hace jobs.py)
    return "12 obras actualizadas"    # resumen corto que se ve en la consola
```

e importa el módulo en `app/main.py`. En las pruebas las tareas no corren solas (`MANGALA_JOBS=off`).

## 6. Contratos que Dev 2 usa de Dev 1

- **Puntaje del torneo (HU-21)**: `40 % votos verificados + 35 % retención + 15 % rating + 10 % evaluación editorial`
  (`app/torneo.py`). Votos: porcentaje del líder de la edición. Retención: promedio bayesiano
  `(n·r + m·C) / (n + m)` con `n` = lectores verificados de la obra, `m` = `min_verified_readers` del torneo (30)
  y `C` = retención media de la edición; así 5 lectores al 100 % no le ganan a cientos. Rating: `rating_avg` / 5.
  Se recalcula con la tarea `puntajes_torneo`, con cada voto que cuenta, al guardar la evaluación editorial y al
  certificar al ganador. Usa `torneo.actualizar_puntajes(session, torneo)` si cambias un componente.
  La evaluación editorial (`tournament_enrollments.editorial_score`, 0–100) y la descalificación
  (`is_disqualified`) las pone el SuperAdmin en SA3 (`PUT /api/admin/tournaments/{id}/enrollments/{work_id}`).
  Las obras descalificadas no salen en el top público ni se pueden certificar como ganadoras.
- **Votos (HU-23)**: el voto debe guardar `tournament_id` (el torneo activo de su liga) y sumar en
  `tournament_enrollments`.
- **Antifraude (HU-23)**: `reader_router.cast_verified_vote` rechaza (409) un segundo voto por la misma obra en el mes
  desde la misma huella de dispositivo con otra cuenta, y pone en cuarentena (`_quarantine_reason`) el 5.º voto a
  la misma obra desde una IP en 10 minutos y los votos de cuentas de menos de 24 horas sin teléfono verificado.
  Las cuentas de la semilla y de la demo se crean con antigüedad; en las pruebas, crea lectores con `created_at`
  en el pasado si esperas que su voto cuente.
- **Cuarentena (HU-23 → HU-36)**: un voto sospechoso se guarda con `is_quarantined = true` y su
  `quarantine_reason`, y **no** suma contadores (`works.verified_votes_count` ni la inscripción). SA3 ya tiene
  la revisión (`GET /api/admin/tournaments/{id}/quarantine`, `POST /api/admin/votes/{id}/quarantine`): aceptar suma
  el voto como uno normal; rechazar lo deja fuera y oculta su reseña. El rating, las reseñas y la insignia
  Cazatalentos ya ignoran los votos en cuarentena.
- **Propinas y desbloqueos**: `finance.spend_tokens(...)` ya reparte 90/10 y 70/30 (ver `reader_router.cast_verified_vote`).
- **Reportes**: la App y la web reportan con `POST /api/reports`; lo que el SuperAdmin oculta queda con
  `is_hidden_by_admin = true` (reseñas, comentarios) o `SUSPENDED` (obras). Respeta esas marcas al listar.
- **Tomos digitales (HU-33)**: la compra ya existe (`POST /api/payments/checkout` con `item_type = DIGITAL_VOLUME`);
  falta registrar las descargas offline (`offline_encrypted_downloads`).

## 7. Pruebas

```python
# tests/prueba_comunidad.py
from tests.apoyo import auth, check, cliente, login, q1, terminar

with cliente() as c:
    M = auth(login(c, "marco_lector"))
    r = c.post("/api/community/lists", headers=M, json={"title": "Joyas de Copán"})
    check(r.status_code == 201, "M7: el lector crea una lista curada")
    check(c.post("/api/community/lists", headers=M, json={"title": "  "}).status_code == 400, "M7: título vacío → 400")
terminar()
```

Correr todo en tu PC (desde `backend/`, con PostgreSQL local):

```bash
pip install -r requirements-dev.txt
PG_ADMIN_URL=postgresql://postgres:postgres@localhost:5432/postgres bash tests/run_all.sh
```

GitHub Actions corre lo mismo en cada Pull Request. Cada suite usa una base nueva con la semilla completa
(cuentas `admin`, `prueba`, `carlos_hn`, `elena_gt`, `sofia_sv`, `marco_lector`, `joven_lector`).
