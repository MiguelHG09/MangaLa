# Accesos y credenciales de MangaLa

> **En este documento no hay ninguna contraseña ni llave, y nunca debe haberla.** Aquí se explica qué es cada una,
> dónde vive, cómo verla y cómo cambiarla. Los valores reales solo existen en el archivo `.env` del Raspberry Pi
> y se comparten por mensaje privado.

Índice: [1. Lo básico](#1-lo-básico-en-un-minuto) · [2. Cuentas para entrar](#2-cuentas-para-entrar-a-la-app) ·
[3. Ver las contraseñas](#3-ver-las-contraseñas-en-el-raspberry-pi) · [4. Cambiarlas](#4-cambiar-las-contraseñas-de-las-cuentas-de-prueba) ·
[5. Llaves del sistema](#5-llaves-del-sistema-no-sirven-para-iniciar-sesión) · [6. Reglas de oro](#6-reglas-de-oro) ·
[7. Comandos para probar](#7-comandos-para-probar)

---

## 1. Lo básico en un minuto

- **`.env`** es un archivo de texto con las contraseñas y llaves. Vive en el Raspberry Pi en
  `~/proyectos/MangaLa/.env` (y en tu computadora si corres el backend local). **Git lo ignora**: nunca se sube a GitHub.
- **`.env.example`** (en el repositorio) es la plantilla: tiene los nombres de todas las variables, sin valores.
- **Cuentas semilla:** usuarios de prueba que el backend crea solo. Su contraseña no está escrita en el código: la
  toma del `.env` (`SEED_ADMIN_PASSWORD` y `SEED_DEMO_PASSWORD`).
- **Llaves del sistema:** sirven para que las piezas hablen entre sí (backend ↔ base de datos, GitHub ↔ Raspberry Pi,
  Cloudflare ↔ Raspberry Pi). Nadie las usa para iniciar sesión.

---

## 2. Cuentas para entrar a la app

Se entra con el **usuario o el correo** y la contraseña de la columna "Contraseña".

| Usuario | Contraseña | Dónde se usa | Para qué |
| :--- | :--- | :--- | :--- |
| `admin` | `SEED_ADMIN_PASSWORD` | Web → `/studio` | SuperAdmin: consola SA1–SA5 |
| `prueba` | `SEED_DEMO_PASSWORD` | Web y App | Autor (*El Último León de Montaña*) y lector con Pase y Plumas |
| `lili` | `SEED_DEMO_PASSWORD` | Web | Autora de la novela de ejemplo *No llegues tarde* |
| `carlos_hn` | `SEED_DEMO_PASSWORD` | Web | Autor (sus obras de ejemplo anteriores están ocultas) |
| `elena_gt` | `SEED_DEMO_PASSWORD` | Web | Autora (sus obras de ejemplo anteriores están ocultas) |
| `sofia_sv` | `SEED_DEMO_PASSWORD` | Web | Autora con KYC pendiente (para la cola de SA5) |
| `marco_lector` | `SEED_DEMO_PASSWORD` | App | Lector con "Seguir leyendo", votos y estantería |
| `joven_lector` | `SEED_DEMO_PASSWORD` | App | Lector de 15 años: no ve obras `+16` |
| `laura` | `SEED_DEMO_PASSWORD` | Web | **Pitch:** Laura Mejía, autora de *Cenizas de Copán* |
| `rebeca` | `SEED_DEMO_PASSWORD` | App | **Pitch:** Rebeca Ortiz, la lectora que "lo descubrió" |
| `diego` | `SEED_DEMO_PASSWORD` | Web | **Pitch:** Diego Paz, guionista en dupla con Laura |

- `laura`, `rebeca` y `diego` aparecen cuando se corre `python -m app.demo_pitch` (ver
  [`pitch/GUION_DEMO.md`](./pitch/GUION_DEMO.md)). Las demás existen desde el primer arranque.
- Todas viven en la base **de producción** del Raspberry Pi: son cuentas de demostración, no de personas reales.
- ¿Quieres probar desde cero? Crea tu propia cuenta en la web o en la App: no necesitas la contraseña de nadie.
- Bloqueo por seguridad: 5 intentos fallidos bloquean la cuenta 15 minutos.

---

## 3. Ver las contraseñas (en el Raspberry Pi)

Solo quien tiene acceso al Raspberry Pi (hoy, Miguel):

```bash
cd ~/proyectos/MangaLa
grep '^SEED_' .env
```

Eso muestra las dos líneas (`SEED_ADMIN_PASSWORD=…` y `SEED_DEMO_PASSWORD=…`). Pásalas al equipo **por mensaje
privado**, nunca en el grupo, en GitHub, en el *deck* ni en una captura.

---

## 4. Cambiar las contraseñas de las cuentas de prueba

Hazlo si alguien que ya no está en el equipo las conoce, o si se filtraron.

```bash
cd ~/proyectos/MangaLa
nano .env                                   # cambia SEED_DEMO_PASSWORD y/o SEED_ADMIN_PASSWORD (mínimo 10 caracteres)
docker compose up -d backend                # el backend vuelve a leer el .env
docker compose exec backend python -m app.rotar_contrasenas
```

El último comando imprime una línea por cuenta (`@laura: contraseña actualizada`, …). Las cuentas creadas a mano
(en la App, la web o SA5) **no** se tocan.

### Si alguien olvidó su contraseña (cualquier cuenta)

1. En el login (web o App) toca **¿Olvidaste tu contraseña?** y pide el código con tu usuario o correo.
2. El código **nunca** sale en la pantalla. Mientras MangaLa no tenga correo o SMS, queda en el log del Raspberry Pi:
   ```bash
   cd ~/proyectos/MangaLa
   docker compose logs backend | grep "Código para restablecer"
   ```
   Pásale el código a esa persona **por privado** (vence en 15 minutos).
3. Otra opción: en **SA5** toca **Contraseña temporal** en la fila de esa cuenta. Se muestra una sola vez; al entrar,
   la persona tendrá que elegir la suya. Cada cambio de contraseña cierra las sesiones abiertas en otros dispositivos.
4. Cada quien cambia la suya cuando quiera: **Mi perfil Mangala** (web), **Pasaporte → Cambiar contraseña** (App) o
   **SA5** (SuperAdmin).

Para inventar una contraseña o llave segura:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(24))"
```

---

## 5. Llaves del sistema (no sirven para iniciar sesión)

| Variable (en `.env`) | Qué es | Si se filtra o la cambias |
| :--- | :--- | :--- |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | Usuario y contraseña de la base de datos PostgreSQL | La base solo escucha dentro del Raspberry Pi. **Cambiarla en el `.env` no basta**: la base ya se creó con la anterior; hay que cambiarla también dentro de PostgreSQL (`ALTER USER`). Pídele a Miguel |
| `JWT_SECRET` | Firma las sesiones (el "pase" que recibe la App o la web al iniciar sesión) | Cámbiala y reinicia el backend: todos tendrán que volver a iniciar sesión, nada más |
| `SEED_ADMIN_PASSWORD` / `SEED_DEMO_PASSWORD` | Contraseñas de las cuentas de la sección 2 | Sección 4 |
| `GITHUB_WEBHOOK_SECRET` | Prueba que el aviso "hay un cambio en `main`" viene de GitHub y no de un extraño | Cámbiala en el `.env` **y** en GitHub → *Settings* → *Webhooks* → *Secret* (deben ser iguales) |
| `GITHUB_STATUS_TOKEN` | (Opcional) Token de GitHub para marcar cada commit con ✅/❌ "deploy/raspberry-pi" | Revócalo en GitHub → *Settings* → *Developer settings* y crea otro |
| `CLOUDFLARE_TUNNEL_TOKEN` | Conecta el Raspberry Pi con Cloudflare (por ahí llega `/api` desde internet) | Regenera el token del túnel en Cloudflare y reinicia `cloudflared` |
| `CORS_ORIGINS`, `OTP_DELIVERY`, `PASSWORD_RESET_DELIVERY`, `MANGALA_JOBS`, `MANGALA_*_PORT` | Configuración, **no son secretos** | — |
| `VITE_APP_*_URL` | Enlaces a las tiendas para la landing (variables de build en Cloudflare) | No son secretos |

Fuera del `.env`:

- **Cuentas de GitHub y Cloudflare:** las administra Miguel. Para colaborar en el repositorio basta con tu propia cuenta de GitHub invitada al repo.
- **App Móvil:** `mobile/.env` es opcional y no lleva secretos (`EXPO_PUBLIC_API_URL` para usar un backend local,
  `EXPO_PUBLIC_PALETA` para la paleta). Todo lo que empieza con `EXPO_PUBLIC_` o `VITE_` termina visible dentro de la App
  o la web: **nunca pongas un secreto ahí**.
- **Adminer** (visor de la base): solo dentro del Raspberry Pi en `http://127.0.0.1:8091`, con los datos de
  `POSTGRES_*`.

---

## 6. Reglas de oro

1. Ningún valor del `.env` va en el chat del grupo, issues, Pull Requests, documentación, capturas, el *deck* ni en un
   asistente de IA.
2. Si una se filtró: cámbiala con la tabla de la sección 5 y avísale a Miguel.
3. En tu computadora usa **tus propios valores** (`cp .env.example .env` y llénalo): no necesitas los del Raspberry Pi.
4. Antes de un commit, `git status` no debe mostrar ningún `.env` (solo `.env.example`).

---

## 7. Comandos para probar

| Qué | Cómo |
| :--- | :--- |
| Web (nada que instalar) | https://mangala.miguelhg09.workers.dev — Web Studio y SuperAdmin en `/studio` |
| ¿Qué versión está en línea? | https://mangala.miguelhg09.workers.dev/api/health → bloque `deploy` |
| App en el celular | Expo Go (SDK 54) y `cd mobile && npm install && npm run start:tunel`; escanea el QR |
| Cargar la historia del pitch | En el Pi: `docker compose exec backend python -m app.demo_pitch torneo` (o `preventa`) |
| Backend en tu computadora | `cp .env.example .env` → cambia cada `CAMBIAR` de `POSTGRES_PASSWORD`, `JWT_SECRET` (32+ caracteres), `SEED_ADMIN_PASSWORD` y `SEED_DEMO_PASSWORD` (10+ caracteres) por valores tuyos → `docker compose up -d db backend` → http://localhost:8090/docs. Las cuentas de prueba se crean solas con **tus** contraseñas |
| Web contra tu backend local | `npm install` y luego `MANGALA_API_PROXY=http://localhost:8090 npm run dev` → http://localhost:8443 (en PowerShell: `$env:MANGALA_API_PROXY="http://localhost:8090"; npm run dev`) |
| Pruebas del backend | `cd backend && pip install -r requirements-dev.txt && PG_ADMIN_URL=postgresql://USUARIO:CONTRASEÑA@localhost:5439/postgres bash tests/run_all.sh` |

Qué probar en cada pantalla, paso a paso: [`ESTADO_DEL_PROYECTO.md`](./ESTADO_DEL_PROYECTO.md), sección 3.
