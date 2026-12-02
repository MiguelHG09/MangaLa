# Instrucciones para Claude / Cursor (`CLAUDE.md`)

Lee siempre [`AI_CONTEXT.md`](./AI_CONTEXT.md) antes de modificar cualquier archivo del proyecto **MangaLa**.
Para saber qué ya funciona y qué falta en cada HU, lee [`docs/ESTADO_DEL_PROYECTO.md`](./docs/ESTADO_DEL_PROYECTO.md); si terminas o cambias una HU, actualiza su fila ahí. Si tocas el backend, sigue [`backend/README.md`](./backend/README.md).

- **Documento Maestro de Contexto:** [`AI_CONTEXT.md`](./AI_CONTEXT.md) contiene el 100% de las reglas de negocio, el esquema relacional en Tercera Forma Normal (`3FN` con 44 tablas en PostgreSQL 16, creadas por migraciones de Alembic), los endpoints de FastAPI, el sistema de diseño `Jade Ancestral Inmersivo` y el mapa de las 38 Historias de Usuario (`HU-01` a `HU-38`).
- **Cuentas de Prueba en Base de Datos:**
  - SuperAdmin (`SA1–SA5`): usuario `admin`
  - Mangala & Lector (`W1–W7`, `M1–M11`): usuario `prueba`
  - Las contraseñas viven solo en el `.env` del Raspberry Pi (`SEED_ADMIN_PASSWORD` / `SEED_DEMO_PASSWORD`). **Nunca** escribas contraseñas, tokens ni secretos en el código, la documentación o los commits.
- **Pruebas antes de fusionar:** cada Pull Request corre GitHub Actions (backend en PostgreSQL 16, web y móvil). No fusiones con ❌. Al fusionar en `main`, el Raspberry Pi se actualiza solo y, si el backend nuevo no arranca, vuelve a la versión anterior y marca el commit con ❌ `deploy/raspberry-pi`.
