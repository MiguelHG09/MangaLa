# Instrucciones para Agentes de IA (`AGENTS.md`)

Antes de realizar cualquier cambio en este repositorio, **DEBES leer [`AI_CONTEXT.md`](./AI_CONTEXT.md)**.

## Resumen Ejecutivo de Reglas Obligatorias
1. **Fuente de Verdad Completa:** Consulta [`AI_CONTEXT.md`](./AI_CONTEXT.md) para ver las 44 tablas normalizadas en 3FN (`backend/app/models.py`; los cambios de esquema van siempre con una migración de Alembic), los 5 routers de FastAPI (`backend/app/routers/`), las 23 vistas (`M1–M11`, `W1–W7`, `SA1–SA5`) y las 38 Historias de Usuario (`HU-01` a `HU-38`).
2. **Cuentas Semilla en PostgreSQL 16:**
   - **SuperAdmin:** usuario `admin` (`admin@mangala.lat`) → redirige directamente a **`SA1` (Dashboard de Ingresos)** al iniciar sesión en Web (`W2`).
   - **Mangala / Lector de Prueba:** usuario `prueba` (`prueba@mangala.lat`)
   - Las contraseñas viven solo en el `.env` del RPi. **Nunca** escribas contraseñas ni secretos en el código, la documentación o los commits. → redirige a **`W3` / `W4` (Mangala Web Studio)**.
3. **Restricciones de Dominio:**
   - **CERO OAuth2** (solo login nativo JWT + Bcrypt).
   - **CERO archivos `.PDF`** (rechazar con HTTP 400; convertir imágenes a `.webp` + sello `SHA-256`).
   - **CERO emojis de sistema en UI** (usar siempre `<Icon name="..." />` de `src/components/ui.tsx`).
   - **Puertos fijos en Raspberry Pi (solo 127.0.0.1):** `8090` (FastAPI), `5439` (PostgreSQL 16), `8091` (Adminer). El acceso público es únicamente `https://mangala.miguelhg09.workers.dev/api` (Workers VPC).
