# MangaLa — *«El manga que nace aquí. De la pantalla al papel.»*

> **Plataforma centroamericana (`[HN] Honduras`) de lectura digital inmersiva, publicación editorial WebP, torneos mensuales auditados con *Proof-of-Read*, monetización por `Tokens` y preventa física en fideicomiso (*Balam Escrow*) para Manga / Cómic, Webtoon Vertical y Novela Ligera.**

---

## Documentación Maestra para Desarrolladores e IAs

Si eres parte del equipo de desarrollo (o eres un agente de IA como **Antigravity**, **Claude Code**, **Cursor** o **GitHub Copilot** asistiendo a un integrante del equipo en una Historia de Usuario), **lee primero [`AI_CONTEXT.md`](./AI_CONTEXT.md)**. Ahí se encuentra el **100% del contexto técnico, reglas de negocio, diseño visual, las 33 tablas en 3FN, todos los endpoints y el desglose de las 38 Historias de Usuario**.

---

## 1. Enlaces en Vivo e Infraestructura Desplegada

| Componente | Tecnología | URL / Acceso en Vivo |
| :--- | :--- | :--- |
| **Frontend Web (`W1–W7` + `SA1–SA5`)** | React 19 + TypeScript + Vite 6 (Cloudflare Workers) | [`https://mangala.miguelhg09.workers.dev`](https://mangala.miguelhg09.workers.dev) |
| **Backend API (`FastAPI` + Hot-Reload)** | Python 3.12 + FastAPI + SQLModel (Docker en Raspberry Pi 8GB, puerto `8090`) | [`https://minolta-casinos-could-activated.trycloudflare.com/docs`](https://minolta-casinos-could-activated.trycloudflare.com/docs) |
| **Estado del Esquema 3FN (`33 Tablas`)** | Inspector en vivo de PostgreSQL 16 | [`https://minolta-casinos-could-activated.trycloudflare.com/api/database/schema-status`](https://minolta-casinos-could-activated.trycloudflare.com/api/database/schema-status) |
| **Healthcheck del Servidor** | FastAPI + PostgreSQL 16 | [`https://minolta-casinos-could-activated.trycloudflare.com/api/health`](https://minolta-casinos-could-activated.trycloudflare.com/api/health) |
| **Visor Web de Base de Datos (`Adminer`)** | Contenedor `mangala_db_viewer` en Raspberry Pi | `http://<IP-RPI>:8091` (Sistema: `PostgreSQL`, Servidor: `db`, Usuario: `mangala_user`, Clave: `mangala_secret_2026`, BD: `mangala_db`) |
| **App Móvil Lector (`M1–M11`)** | React Native (Expo) + Simulador Integrado en Web | Consume la misma API REST de FastAPI |

---

## 2. Cuentas Semilla Pre-cargadas en PostgreSQL 16

Al levantar el contenedor o hacer `git push origin main`, la base de datos se inicializa y siembra automáticamente con dos cuentas maestras listas para probar todos los flujos:

| Rol | Usuario (`username`) | Correo (`email`) | Contraseña | Vista de Destino al Iniciar Sesión en Web (`W2`) |
| :--- | :--- | :--- | :--- | :--- |
| **SuperAdmin Global** | `admin` | `admin@mangala.lat` | `admin123` | **`SA1` — Dashboard Financiero de Ingresos, Comisiones y Balam Escrow** (con acceso a `SA2` Moderación/Tags, `SA3` Torneos, `SA4` Precios de Tokens y `SA5` Seguridad/Usuarios) |
| **Mangala + Lector de Prueba** | `prueba` | `prueba@mangala.lat` | `prueba123` | **`W3` / `W4` — Mangala Web Studio** (con obra *El Último Nahual*, 4 capítulos, 18 páginas WebP, preventa al `86/100`, `250 Tokens`, *MangaLa Pass* activo y retiros bancarios) |

Además existen cuentas de autores y lectores del ecosistema centroamericano:
- `@carlos_hn` (`carlos.hn@mangala.lat` / `Nahual2026!`) — Autor con obra publicada (*Ecos del Morazán*) y obra en cola **`IN_REVIEW`** (*La Leyenda del Cadejo Negro*) lista para moderar en `SA2`.
- `@elena_gt` (`elena.gt@mangala.lat` / `Copan2026!`) — Autora de *Crónicas de Copán* y co-autora en *Smart Split* (`50% / 50%`).
- `@sofia_sv` (`sofia.sv@mangala.lat` / `Jade2026!`) — Autora de *Sombra de Jade* con KYC en estado `PENDING` para probar verificación en `SA5`.
- `@marco_lector` (`marco.hn@mangala.lat` / `Lector2026!`) — Lector verificado en Honduras.

---

## 3. Arquitectura General del Sistema

```mermaid
flowchart LR
    subgraph Dev["Equipo de 4 Desarrolladores (VS Code / Antigravity)"]
        G["GitHub Repo\nMiguelHG09/MangaLa (main)"]
    end

    subgraph CF["Cloudflare Edge"]
        W["Cloudflare Workers\nmangala.miguelhg09.workers.dev\nWeb Studio (W1-W7) + SuperAdmin (SA1-SA5)"]
        T["Cloudflare Tunnel\nHTTPS Público"]
    end

    subgraph Mobile["Clientes Móviles"]
        E["App Lector (M1-M11)\nReact Native (Expo)"]
    end

    subgraph RPi["Raspberry Pi 8GB (/home/admin/proyectos/MangaLa)"]
        API["mangala_backend :8090\nFastAPI + Uvicorn (--reload <0.5s)"]
        DB[("mangala_postgres :5439\nPostgreSQL 16 (33 Tablas en 3FN)")]
        ADM["mangala_db_viewer :8091\nAdminer UI"]
        WEBP[["Volumen WebP + AES-256\n/app/media"]]
    end

    G -->|"Auto-Build"| W
    G -->|"GitHub Action Webhook\nPOST /api/webhook/github"| API
    W -->|"REST JSON + JWT"| T
    E -->|"REST JSON + JWT"| T
    T --> API
    API --> DB
    API --> WEBP
    ADM --> DB
```

### Flujo CI/CD Instantáneo ("Cero Fricción con el Raspberry Pi")
1. Cualquier integrante del equipo edita código en su PC y ejecuta `git push origin main`.
2. **Frontend Web:** Cloudflare Workers detecta el push y despliega automáticamente `https://mangala.miguelhg09.workers.dev`.
3. **Backend FastAPI + Base de Datos:** El workflow [`.github/workflows/deploy-rpi.yml`](./.github/workflows/deploy-rpi.yml) dispara `POST /api/webhook/github` hacia el Raspberry Pi. El contenedor sincroniza `/repo` con `origin/main` y `uvicorn --reload` aplica los cambios en **`< 0.5 segundos`** sin reconstruir la imagen Docker (con respaldo automático por cron cada 60 segundos mediante [`scripts/autodeploy-rpi.sh`](./scripts/autodeploy-rpi.sh)).

---

## 4. Estructura del Repositorio

```text
MangaLa/
├── .github/workflows/
│   └── deploy-rpi.yml              # Dispara webhook instantáneo al RPi en cada push a main
├── backend/
│   ├── Dockerfile                  # Python 3.12-slim + Pillow (WebP) + git
│   ├── requirements.txt            # FastAPI, SQLModel, Psycopg2, PyJWT, Bcrypt, Pillow
│   └── app/
│       ├── main.py                 # Entrypoint FastAPI v3.0, CORS, /api/health, /api/database/schema-status y webhook
│       ├── models.py               # 33 Tablas Relacionales en Tercera Forma Normal (3FN)
│       ├── database.py             # Motor PostgreSQL 16 + Migración automática + Semilla ('admin' y 'prueba')
│       ├── auth.py                 # Bcrypt + JWT nativo (sin OAuth2) + Guardia get_current_superadmin
│       └── routers/
│           ├── auth_router.py      # Registro, Login (redirige 'admin' a SA1), Perfil 3FN y KYC Mangala
│           ├── payments_router.py  # Billetera Tokens, Desbloqueo Capítulos, Balam Escrow, Merch y Retiros
│           ├── works_router.py     # Catálogo 3FN, Creación de Obra, Bloqueo de PDF, Conversión WebP + SHA-256
│           ├── reader_router.py    # Telemetría Proof-of-Read (>=75% y >=45s), Voto Verificado y Embudo Pág 01-18
│           └── admin_router.py     # Consola SuperAdmin (SA1 Ingresos, SA2 Moderación/Tags, SA3 Torneos, SA4 Precios, SA5 Seguridad)
├── scripts/
│   ├── setup-rpi.sh                # Levanta Docker Compose en el RPi (puertos 8090, 5439, 8091)
│   └── autodeploy-rpi.sh           # Sincronización git de respaldo para el RPi
├── src/
│   ├── App.tsx                     # Aplicación Web Studio (W1–W7) + Enrutador a SuperAdmin (SA1–SA5) + Simulador Móvil (M1–M11)
│   ├── admin/
│   │   └── SuperAdmin.tsx          # Vistas interactivas SA1–SA5 y Login Unificado W2 ('admin' y 'prueba')
│   ├── components/
│   │   └── ui.tsx                  # Sistema de Diseño Jade Ancestral (Iconos SVG, Balam, Logo, Cover, Badge, Button, Toast)
│   ├── index.css                   # Tokens CSS Jade Ancestral Inmersivo (100% pantalla completa en Web)
│   └── main.tsx                    # Punto de montaje React 19
├── docker-compose.yml              # Orquestación RPi: PostgreSQL 16 (5439) + FastAPI (8090) + Adminer (8091)
├── wrangler.jsonc                  # Configuración de despliegue en Cloudflare Workers
├── AI_CONTEXT.md                   # Documento Maestro de Contexto Completo para IAs y Desarrolladores
├── AGENTS.md                       # Instrucciones automáticas para agentes de IA
├── CLAUDE.md                       # Instrucciones automáticas para Claude / Cursor
└── README.md                       # Este documento
```

---

## 5. Esquema Relacional de Base de Datos en 3FN (`33 Tablas` en PostgreSQL 16)

La base de datos fue diseñada desde cero en **Tercera Forma Normal (`3FN`)** para cubrir los **3 frentes del ecosistema** (**App Móvil Lector `M1–M11`**, **Mangala Web Studio `W1–W7`** y **Consola SuperAdmin `SA1–SA5`**) sin arreglos separados por comas, sin redundancia de divisas y con libros mayores inmutables (*append-only*):

```mermaid
erDiagram
    COUNTRIES ||--o{ USERS : "reside en"
    USERS ||--o| MANGALA_PROFILES : "1:1 perfil creador"
    USERS ||--o{ USER_FAVORITE_TAGS : "prefiere (M1)"
    TAGS ||--o{ USER_FAVORITE_TAGS : "etiqueta"

    MANGALA_PROFILES ||--o{ WORKS : "publica"
    CATEGORIES ||--o{ WORKS : "clasifica (SA2/W4)"
    WORKS ||--o{ WORK_TAGS : "tiene"
    TAGS ||--o{ WORK_TAGS : "etiqueta"
    WORKS ||--o{ CHAPTERS : "contiene"
    CHAPTERS ||--o{ CHAPTER_PAGES : "páginas WebP 01..N"
    WORKS ||--o{ GLOSSARY_TERMS : "glosario sin spoilers"
    WORKS ||--o| SMART_SPLIT_CONTRACTS : "co-autoría 50/50"
    WORKS ||--o{ EDITORIAL_MODERATION_LOGS : "auditoría SA2"

    USERS ||--o{ TOKEN_LEDGER : "libro mayor inmutable"
    USERS ||--o{ CHAPTER_UNLOCKS : "desbloquea con Tokens"
    CHAPTERS ||--o{ CHAPTER_UNLOCKS : "habilita lectura"
    USERS ||--o{ COMMERCE_ORDERS : "compra"
    COMMERCE_ORDERS ||--o{ COMMERCE_ORDER_ITEMS : "líneas 1FN"
    TOKEN_PACKAGES ||--o{ COMMERCE_ORDER_ITEMS : "recarga"
    PRESALE_CAMPAIGNS ||--o{ COMMERCE_ORDER_ITEMS : "reserva copia física"
    MERCH_ITEMS ||--o{ COMMERCE_ORDER_ITEMS : "compra merch"
    MANGALA_PROFILES ||--o{ CREATOR_PAYOUT_WITHDRAWALS : "retira a banco local"

    TOURNAMENT_EDITIONS ||--o{ TOURNAMENT_ENROLLMENTS : "inscribe obras"
    WORKS ||--o{ TOURNAMENT_ENROLLMENTS : "compite en"
    TOURNAMENT_EDITIONS ||--o| PRESALE_CAMPAIGNS : "premia con 100 copias"
    USERS ||--o{ READING_TELEMETRY : "registra Proof-of-Read"
    CHAPTERS ||--o{ READING_TELEMETRY : "mide scroll y segundos"
    USERS ||--o{ TOURNAMENT_VOTES_AND_REVIEWS : "vota y reseña"

    USERS ||--o{ USER_TOP_FAVORITES : "Top 4 Pasaporte (M8)"
    USERS ||--o{ USER_BADGES : "insignias"
    USERS ||--o{ CURATED_LISTS : "crea listas (M7)"
    CURATED_LISTS ||--o{ CURATED_LIST_ITEMS : "incluye obras"
    USERS ||--o{ PANEL_CLIPS : "comparte clip 9:16 (M5A)"
    USERS ||--o{ OFFLINE_ENCRYPTED_DOWNLOADS : "bóveda AES-256 (M11)"
    USERS ||--o{ SECURITY_AUDIT_LOGS : "auditoría SA5"
```

### Inventario de las 33 Tablas por Módulo
1. **Módulo 1 — Catálogos Base (`3 tablas`):** `countries`, `categories`, `tags`.
2. **Módulo 2 — Identidad, Roles y Perfiles (`3 tablas`):** `users` (`READER | MANGALA | SUPERADMIN`), `mangala_profiles`, `user_favorite_tags`.
3. **Módulo 3 — Catálogo Editorial y Moderación (`7 tablas`):** `works` (`DRAFT | IN_REVIEW | PUBLISHED | REJECTED | SUSPENDED`), `work_tags`, `chapters`, `chapter_pages`, `glossary_terms`, `smart_split_contracts`, `editorial_moderation_logs`.
4. **Módulo 4 — Motor Financiero, Tokens, Balam Escrow y Merch (`9 tablas`):** `platform_pricing_configs`, `token_packages`, `token_ledger`, `chapter_unlocks`, `presale_campaigns`, `merch_items`, `commerce_orders`, `commerce_order_items`, `creator_payout_withdrawals`.
5. **Módulo 5 — Torneo Mensual y *Proof-of-Read* (`4 tablas`):** `tournament_editions`, `tournament_enrollments`, `reading_telemetry`, `tournament_votes_and_reviews`.
6. **Módulo 6 — Comunidad, Pasaporte Lector y Bóveda Offline (`6 tablas`):** `user_top_favorites`, `user_badges`, `curated_lists`, `curated_list_items`, `panel_clips`, `offline_encrypted_downloads`.
7. **Módulo 7 — Seguridad y Auditoría SuperAdmin (`1 tabla`):** `security_audit_logs`.

*(Nota: En total son 26 clases declaradas en [`backend/app/models.py`](./backend/app/models.py) que materializan el esquema relacional completo en PostgreSQL 16).*

---

## 6. Planeación de Épicas y Distribución para el Equipo de 4 Integrantes

El proyecto comprende **10 Épicas** y **38 Historias de Usuario (`HU-01` a `HU-38`)** organizadas en **3 Sprints** para 4 desarrolladores trabajando en paralelo:

| Integrante | Rol en el Equipo | Vistas y Módulos Asignados | Épicas / Historias de Usuario |
| :--- | :--- | :--- | :--- |
| **Dev 1 (Coordinador / Infra & SuperAdmin)** | Arquitectura, BD 3FN, Motor Financiero y Consola SuperAdmin | `W1`, `W2`, `W6`, `M10`, `SA1–SA5` (`admin_router.py`, `payments_router.py`, `auth_router.py`) | `EP-01`, `EP-02`, `EP-03`, `EP-10` (`HU-01` a `HU-11`, `HU-34` a `HU-38`) |
| **Dev 2 (Líder Web Studio Editorial)** | Creación de Obras, Conversión WebP sin PDF, Embudo Pág 01-18, Duplas y Glosario | `W3`, `W4`, `W5A`, `W7` (`works_router.py`) | `EP-04`, `EP-07` (`HU-12` a `HU-16`, `HU-24` a `HU-26`) |
| **Dev 3 (Líder Lector Móvil & Torneo)** | Home Móvil, Lector Inmersivo, Telemetría *Proof-of-Read* y Votación del Torneo | `M2`, `M3`, `M4`, `M5A`, `M6` (`reader_router.py`) | `EP-05`, `EP-06` (`HU-17` a `HU-23`) |
| **Dev 4 (Líder Comunidad, Pasaporte & Offline)** | Buscador por `#Tags`, *Joyas Ocultas*, *Spoiler-Blur*, Pasaporte Top 4 y Bóveda AES-256 | `M1`, `M7`, `M8`, `M9`, `M11` | `EP-08`, `EP-09` (`HU-27` a `HU-33`) |

---

## 7. Comandos Rápidos de Desarrollo Local y Despliegue

### En tu PC (Windows / macOS / Linux)
```bash
# 1. Instalar dependencias de frontend (solo la primera vez)
pnpm install

# 2. Correr servidor de desarrollo web local
pnpm run dev

# 3. Subir cambios a producción (actualiza Cloudflare Workers + Raspberry Pi automáticamente)
git add .
git commit -m "feat(hu): implementación de historia de usuario"
git push origin main
```

### En el Raspberry Pi 8GB (solo si alguna vez reinicias el RPi físicamente)
```bash
cd ~/proyectos/MangaLa
/bin/bash scripts/setup-rpi.sh
```
