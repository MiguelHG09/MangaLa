# Instrucciones para Agentes de IA (`AGENTS.md`)

Antes de realizar cualquier cambio en este repositorio, **DEBES leer [`AI_CONTEXT.md`](./AI_CONTEXT.md)**.
El avance de cada HU (qué funciona, qué falta y cómo probarlo) está en [`docs/ESTADO_DEL_PROYECTO.md`](./docs/ESTADO_DEL_PROYECTO.md): actualiza la fila de la HU que termines o cambies. Las reglas del backend están en [`backend/README.md`](./backend/README.md).

## Resumen Ejecutivo de Reglas Obligatorias
1. **Fuente de Verdad Completa:** Consulta [`AI_CONTEXT.md`](./AI_CONTEXT.md) para ver las 46 tablas normalizadas en 3FN (`backend/app/models.py`; los cambios de esquema van siempre con una migración de Alembic), los 5 routers de FastAPI (`backend/app/routers/`), las 23 vistas (`M1–M11`, `W1–W7`, `SA1–SA5`) y las 38 Historias de Usuario (`HU-01` a `HU-38`).
2. **Cuentas Semilla en PostgreSQL 16:**
   - **SuperAdmin:** usuario `admin` (`admin@mangala.lat`) → redirige directamente a **`SA1` (Dashboard de Ingresos)** al iniciar sesión en Web (`W2`).
   - **Mangala / Lector de Prueba:** usuario `prueba` (`prueba@mangala.lat`)
   - Las contraseñas viven solo en el `.env` del RPi. **Nunca** escribas contraseñas ni secretos en el código, la documentación o los commits. → redirige a **`W3` / `W4` (Mangala Web Studio)**.
3. **Restricciones de Dominio:**
   - **CERO OAuth2** (solo login nativo JWT + Bcrypt).
   - **CERO archivos `.PDF`** (rechazar con HTTP 400; convertir imágenes a `.webp` + sello `SHA-256`).
   - **CERO emojis de sistema en UI** (usar siempre `<Icon name="..." />` de `src/components/ui.tsx`).
   - **Puertos fijos en Raspberry Pi (solo 127.0.0.1):** `8090` (FastAPI), `5439` (PostgreSQL 16), `8091` (Adminer). El acceso público es únicamente `https://mangala.miguelhg09.workers.dev/api` (Workers VPC).
4. **Publicar sin acceso al Raspberry Pi:** trabaja en una rama y abre un Pull Request. GitHub Actions (`.github/workflows/pruebas.yml`) debe quedar en verde: pruebas del backend en PostgreSQL 16 (`backend/tests/run_all.sh`), `tsc` + build de la web y `tsc` del móvil. Si cambias `backend/app/models.py`, incluye su migración de Alembic. Si agregas reglas o rutas al backend, agrega sus comprobaciones en `backend/tests/`.
