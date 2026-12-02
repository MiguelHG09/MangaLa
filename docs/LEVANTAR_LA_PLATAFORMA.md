# Cómo levantar MangaLa en tu computadora

Guía paso a paso para correr **toda la plataforma** en local: base de datos, backend, web (portal, Web Studio
y Consola SuperAdmin) y la App Móvil. Los comandos están escritos para **PowerShell en Windows**; en macOS o
Linux son los mismos salvo donde se indica.

> No necesitas el Raspberry Pi para nada de esto. Todo corre en tu máquina y no toca la base compartida.

---

## 0. Qué hay que instalar (una sola vez)

| Programa | Para qué | Cómo comprobarlo |
| :--- | :--- | :--- |
| **Git** (con **Git LFS**) | Clonar el repo y bajar las capturas del pitch | `git --version` y `git lfs version` |
| **Docker Desktop** | Base de datos PostgreSQL 16 + backend FastAPI | `docker --version` (Docker Desktop debe estar **abierto**) |
| **Node.js 20 o más nuevo** | Web (Vite) y App Móvil (Expo) | `node -v` |
| **Expo Go para SDK 54** (en el celular) | Abrir la App Móvil | iPhone: App Store · Android: [expo.dev/go](https://expo.dev/go) (elige SDK 54) |

Python **no** hace falta: el backend corre dentro de Docker.

---

## 1. Clonar el repositorio

```powershell
git clone https://github.com/MiguelHG09/MangaLa.git
cd MangaLa
git lfs pull
```

Si ya lo tienes clonado, ponte al día con `git pull`.

---

## 2. Crear tu archivo `.env` (variables)

El archivo `.env` guarda las contraseñas y llaves **de tu máquina**. Nunca se sube a GitHub.

```powershell
Copy-Item .env.example .env
```

Abre `.env` y cambia cada `CAMBIAR`. Las que necesitas para trabajar en local:

| Variable | Qué poner |
| :--- | :--- |
| `POSTGRES_PASSWORD` | Una contraseña cualquiera para tu base local. |
| `JWT_SECRET` | 32 caracteres aleatorios o más (ver el comando de abajo). |
| `SEED_ADMIN_PASSWORD` | La contraseña que tendrá la cuenta `admin` **en tu base local** (mínimo 10 caracteres). |
| `SEED_DEMO_PASSWORD` | La contraseña de `prueba`, `carlos_hn`, `elena_gt`, `sofia_sv`, `marco_lector`… en tu base local. |
| `MANGALA_API_PROXY` | **Quítale el `#`** para que quede `MANGALA_API_PROXY=http://localhost:8090`. Así la web usa tu backend local y no el del Raspberry Pi. |

Para generar un valor aleatorio:

```powershell
node -e "console.log(require('crypto').randomBytes(32).toString('base64url'))"
```

Deja como están `GITHUB_WEBHOOK_SECRET` y `CLOUDFLARE_TUNNEL_TOKEN` (solo se usan en el Raspberry Pi), los
puertos (`8090`, `5439`, `8091`) y `OTP_DELIVERY=demo` (así el código del teléfono aparece en pantalla al activar
un Estudio).

> Las contraseñas semilla solo se aplican **la primera vez** que se crea tu base. Si las cambias después,
> borra la base local (paso 7) para que se vuelvan a sembrar.

---

## 3. Levantar la base de datos y el backend (Docker)

Con Docker Desktop abierto, desde la carpeta del repo:

```powershell
docker compose up -d --build
```

Esto crea tres contenedores:

| Contenedor | Dirección | Qué es |
| :--- | :--- | :--- |
| `mangala_postgres` | `127.0.0.1:5439` | PostgreSQL 16 con las 44 tablas |
| `mangala_backend` | `http://127.0.0.1:8090` | API FastAPI |
| `mangala_db_viewer` | `http://127.0.0.1:8091` | Adminer, para mirar la base desde el navegador |

La primera vez tarda unos minutos. Al arrancar, el backend aplica solo las migraciones de Alembic, crea las
cuentas semilla y genera las imágenes de ejemplo.

Comprueba que todo está bien:

- `http://127.0.0.1:8090/api/health` debe responder con `"status": "ok"`.
- `http://127.0.0.1:8090/docs` abre la documentación interactiva de la API (Swagger).
- En Adminer (`http://127.0.0.1:8091`): sistema **PostgreSQL**, servidor `db`, usuario `mangala_user`, base
  `mangala_db` y la `POSTGRES_PASSWORD` de tu `.env`.

Comandos útiles:

```powershell
docker compose logs -f backend
```

Muestra el log del backend en vivo. Ahí salen los códigos para recuperar contraseña
(`PASSWORD_RESET_DELIVERY=log`). Sal con `Ctrl + C`.

```powershell
docker compose up -d --build backend
```

Vuelve a construir el backend después de cambiar algo en `backend/` (si Windows no detecta el cambio solo).

```powershell
docker compose exec backend python -m app.demo_pitch torneo
```

Opcional: crea la historia del pitch (`laura`, `rebeca`, `diego` y *Cenizas de Copán*).

---

## 4. Levantar la web (portal, Web Studio y Consola SuperAdmin)

En otra terminal, desde la carpeta del repo:

```powershell
npm install
```

(solo la primera vez o cuando cambie `package.json`)

```powershell
npm run dev
```

Abre **`http://localhost:8443`**:

| Página | Cómo llegar |
| :--- | :--- |
| Página principal | `http://localhost:8443` |
| Acceso al Web Studio | Botón **Mangala Studio** o `http://localhost:8443/studio/login` |
| Web Studio del autor | Inicia sesión con `prueba` y tu `SEED_DEMO_PASSWORD` |
| Consola SuperAdmin | Inicia sesión con `admin` y tu `SEED_ADMIN_PASSWORD` |

Vite reenvía `/api` y `/media` al backend de tu `.env` (`MANGALA_API_PROXY`). Si dejas esa línea comentada, la
web usa el servidor compartido del equipo (`https://mangala.miguelhg09.workers.dev`) y entonces las cuentas
y contraseñas son las del Raspberry Pi, no las tuyas.

Antes de subir cambios, comprueba que compila igual que en Cloudflare:

```powershell
npx tsc --noEmit
```

```powershell
npm run build
```

---

## 5. Levantar la App Móvil (Expo)

En otra terminal:

```powershell
cd mobile
```

```powershell
npm install
```

```powershell
npx expo start
```

Escanea el QR con **Expo Go (SDK 54)**. Si la laptop y el celular no están en la misma Wi-Fi (por ejemplo en
la universidad), usa `npm run start:tunel` en lugar de `npx expo start`; la primera vez te pedirá instalar
`@expo/ngrok`.

**¿Contra qué servidor se conecta la App?** Por defecto, contra el servidor compartido del equipo
(`https://mangala.miguelhg09.workers.dev`), así que no hay que configurar nada. Para usar **tu** backend local
hace falta un Android conectado por USB, porque el backend local solo escucha en `127.0.0.1`:

```powershell
adb reverse tcp:8090 tcp:8090
```

y crea `mobile/.env` con `EXPO_PUBLIC_API_URL=http://localhost:8090`. Después reinicia `npx expo start`.

---

## 6. Correr las pruebas del backend (como en GitHub Actions)

Cada Pull Request corre estas pruebas; puedes correrlas antes en tu máquina con una base de pruebas
desechable (no toca tu base local):

```powershell
docker network create mangala_test_net
```

```powershell
docker run -d --name mangala_test_pg --network mangala_test_net -e POSTGRES_PASSWORD=postgres postgres:16-alpine
```

```powershell
docker run --rm --network mangala_test_net -v "${PWD}/backend:/work" -w /work -e PG_ADMIN_URL=postgresql://postgres:postgres@mangala_test_pg:5432/postgres python:3.12-slim bash -c "pip install -q -r requirements-dev.txt && bash tests/run_all.sh"
```

Al final debe decir `Total: N comprobaciones correctas.` La próxima vez solo hace falta
`docker start mangala_test_pg` y el último comando.

---

## 7. Apagar, reiniciar o empezar de cero

```powershell
docker compose stop
```

Apaga los contenedores y conserva los datos. Para volver: `docker compose up -d`.

```powershell
docker compose down -v
```

**Borra tu base local y las imágenes subidas** (no afecta al Raspberry Pi). Úsalo para empezar de cero o
después de cambiar las contraseñas semilla; luego vuelve al paso 3.

---

## 8. Si algo falla

| Síntoma | Solución |
| :--- | :--- |
| `failed to connect to the docker API` | Abre Docker Desktop y espera a que diga *Engine running*. |
| `Define POSTGRES_PASSWORD en .env` | Falta el `.env` o tiene `CAMBIAR` (paso 2). |
| `Port 8443 is already in use` | Ya tienes otro `npm run dev` abierto; ciérralo o usa esa ventana. |
| La web carga pero no inicia sesión | Revisa `http://127.0.0.1:8090/api/health` y que `MANGALA_API_PROXY` esté sin `#`. Reinicia `npm run dev` tras editar `.env`. |
| Usuario o contraseña incorrectos en local | Las contraseñas son las de **tu** `.env`. Si las cambiaste después de crear la base, haz `docker compose down -v` y vuelve a levantar. |
| La App no abre en Expo Go | Usa Expo Go de **SDK 54** y, fuera de la misma Wi-Fi, `npm run start:tunel`. |
| Cambié el backend y no se nota | `docker compose up -d --build backend`. |

---

## 9. Cómo se publica (no necesitas el Raspberry Pi)

1. Trabaja en una rama y abre un Pull Request hacia `main` de `MiguelHG09/MangaLa`.
2. GitHub Actions corre las pruebas del backend, `tsc` + build de la web y `tsc` del móvil. No se fusiona con ❌.
3. Al fusionar en `main`, Cloudflare publica la web y el Raspberry Pi se actualiza solo. Si el backend nuevo no
   arranca, el Pi vuelve a la versión anterior y marca el commit con ❌ `deploy/raspberry-pi`.

Qué es cada secreto y quién lo tiene: [`ACCESOS_Y_CREDENCIALES.md`](./ACCESOS_Y_CREDENCIALES.md).
