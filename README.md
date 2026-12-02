# MangaLa — *«El manga que nace aquí. De la pantalla al papel.»*

> **Plataforma centroamericana (`[HN] Honduras`) de lectura digital inmersiva, publicación editorial WebP, torneos mensuales auditados con *Proof-of-Read*, monetización por `Tokens` y preventa física en fideicomiso (*Balam Escrow*) para Manga / Cómic, Webtoon Vertical y Novela Ligera.**

---

## Documentación Maestra para Desarrolladores e IAs

Si eres parte del equipo de desarrollo (o eres un agente de IA como **Antigravity**, **Claude Code**, **Cursor** o **GitHub Copilot** asistiendo a un integrante del equipo en una Historia de Usuario), **lee primero [`AI_CONTEXT.md`](./AI_CONTEXT.md)**. Ahí se encuentra el **100% del contexto técnico, reglas de negocio, diseño visual, las 44 tablas en 3FN, todos los endpoints y el desglose de las 38 Historias de Usuario**.

> **¿Quieres probar MangaLa o saber en qué vamos?** Abre **[`docs/ESTADO_DEL_PROYECTO.md`](./docs/ESTADO_DEL_PROYECTO.md)**:
> qué funciona y qué falta HU por HU, cómo probar cada flujo (web, celular y backend local) y los pendientes de cada integrante.
>
> **¿Contraseñas, llaves o cómo entrar?** [`docs/ACCESOS_Y_CREDENCIALES.md`](./docs/ACCESOS_Y_CREDENCIALES.md) (sin valores: explica qué es cada una y cómo verla).
> **¿El pitch?** [`docs/pitch/GUION_DEMO.md`](./docs/pitch/GUION_DEMO.md): el guion ventana por ventana con capturas reales.

---

## 1. Enlaces en Vivo e Infraestructura Desplegada

| Componente | Tecnología | URL / Acceso en Vivo |
| :--- | :--- | :--- |
| **Frontend Web (`W1–W7` + `SA1–SA5`)** | React 19 + TypeScript + Vite (Cloudflare Workers) | [`https://mangala.miguelhg09.workers.dev`](https://mangala.miguelhg09.workers.dev) |
| **Backend API (`FastAPI` + Hot-Reload)** | Python 3.12 + FastAPI + SQLModel (Docker en Raspberry Pi 8GB). Público solo a través del Worker (Workers VPC) | [`https://mangala.miguelhg09.workers.dev/api/health`](https://mangala.miguelhg09.workers.dev/api/health) |
| **Estado del Esquema 3FN (`44 Tablas`)** | Inspector en vivo de PostgreSQL 16 | [`https://mangala.miguelhg09.workers.dev/api/database/schema-status`](https://mangala.miguelhg09.workers.dev/api/database/schema-status) |
| **Swagger UI (`/docs`)** | Documentación interactiva de FastAPI | Solo dentro del RPi: `http://127.0.0.1:8090/docs` (o con `ssh -L 8090:127.0.0.1:8090 usuario@ip-del-rpi`) |
| **Visor Web de Base de Datos (`Adminer`)** | Contenedor `mangala_db_viewer` en Raspberry Pi | Solo dentro del RPi: `http://127.0.0.1:8091` (credenciales en el `.env` del RPi) |
| **App Móvil Lector (`M1–M11`)** | React Native + Expo SDK 54 (Expo Go) | Consume `https://mangala.miguelhg09.workers.dev/api` desde cualquier red |

---

## 2. Cuentas Semilla Pre-cargadas en PostgreSQL 16

Al levantar el contenedor por primera vez, la base de datos se inicializa y siembra automáticamente con estas cuentas. **Las contraseñas NO están en el repositorio:** salen de `SEED_ADMIN_PASSWORD` y `SEED_DEMO_PASSWORD` en el `.env` del Raspberry Pi y se comparten por un canal privado del equipo.

| Rol | Usuario (`username`) | Correo (`email`) | Contraseña | Vista de Destino al Iniciar Sesión en Web (`W2`) |
| :--- | :--- | :--- | :--- | :--- |
| **SuperAdmin Global** | `admin` | `admin@mangala.lat` | `SEED_ADMIN_PASSWORD` | **`SA1` — Dashboard Financiero de Ingresos, Comisiones y Balam Escrow** (con acceso a `SA2` Moderación/Tags, `SA3` Torneos, `SA4` Precios de Tokens y `SA5` Seguridad/Usuarios) |
| **Mangala + Lector de Prueba** | `prueba` | `prueba@mangala.lat` | `SEED_DEMO_PASSWORD` | **`W3` / `W4` — Mangala Web Studio** (con la obra de ejemplo *El Último León de Montaña*, 4 capítulos —el 4 con Fast-Pass—, 36 páginas de ejemplo, `250 Tokens`, *MangaLa Pass* activo y retiros bancarios) |

**Obras de ejemplo** (las que se ven en la App, la web y la landing; ver [`backend/app/ejemplos.py`](./backend/app/ejemplos.py)):
*Cenizas de Copán* (`@laura_dibuja` y `@diego_guion`, Liga Novatos), *No llegues tarde* (`@lili`, novela ligera, Liga
Serializados) y *El Último León de Montaña* (`@prueba_hn`, manga, Liga Serializados), con sus portadas reales.
Las obras de ejemplo anteriores (*El Último Nahual*, *Crónicas de Copán*, *Sombra de Jade*, *Ecos del Morazán*,
*La Leyenda del Cadejo Negro* y *Luz de Lempira*) quedan ocultas; las pruebas del backend las siguen usando como datos de prueba.

Además existen cuentas de autores y lectores del ecosistema centroamericano (todas con `SEED_DEMO_PASSWORD`):
- `@lili` (`lili@mangala.lat`) — Autora de *No llegues tarde* (KYC verificado).
- `@carlos_hn` (`carlos.hn@mangala.lat`) — Autor (sus obras de ejemplo anteriores están ocultas).
- `@elena_gt` (`elena.gt@mangala.lat`) — Autora (sus obras de ejemplo anteriores están ocultas).
- `@sofia_sv` (`sofia.sv@mangala.lat`) — Autora con KYC `PENDING` en la cola KYC de `SA5`. Aún no confirma su teléfono con el código, así que solo se puede rechazar; para probar la aprobación, activa un Estudio nuevo desde `W2` (teléfono con código + banco).
- `@marco_lector` (`marco.hn@mangala.lat`) — Lector verificado en Honduras (tiene "Continuar leyendo", votos y estantería).
- `@joven_lector` (`joven.hn@mangala.lat`) — Lector de **15 años**: sirve para probar el candado `+16` (no ve las obras `PLUS_16`).

**Historia del pitch** (se crean con `docker compose exec backend python -m app.demo_pitch torneo`, también con `SEED_DEMO_PASSWORD`):
- `@laura` (`laura@mangala.lat`) — Laura Mejía, 19 años, autora de *Cenizas de Copán* (Liga Novatos).
- `@rebeca` (`rebeca@mangala.lat`) — Rebeca Ortiz, 18 años, la lectora que la descubrió (App Móvil).
- `@diego` (`diego@mangala.lat`) — Diego Paz, guionista en dupla con Laura (*Smart Split* 60/40).

Las imágenes de ejemplo (portadas, páginas, avatares, banners y glosario) las genera el backend al arrancar en `media/` si faltan; nunca sobrescribe archivos subidos de verdad.

---

## 3. Arquitectura General del Sistema

```mermaid
flowchart LR
    subgraph Dev["Equipo de 4 Desarrolladores (VS Code / Antigravity)"]
        G["GitHub Repo\nMiguelHG09/MangaLa (main)"]
    end

    subgraph CF["Cloudflare Edge"]
        W["Cloudflare Worker\nmangala.miguelhg09.workers.dev\nWeb Studio + SuperAdmin + puerta /api"]
        T["Workers VPC + Cloudflare Tunnel\n(privado, sin URL pública)"]
    end

    subgraph Mobile["Clientes Móviles"]
        E["App Lector (M1-M11)\nReact Native (Expo)"]
    end

    subgraph RPi["Raspberry Pi 8GB (/home/admin/proyectos/MangaLa)"]
        CFD["mangala_tunnel\ncloudflared"]
        API["mangala_backend 127.0.0.1:8090\nFastAPI + Uvicorn (--reload)"]
        DB[("mangala_postgres :5439\nPostgreSQL 16 (44 Tablas en 3FN)")]
        ADM["mangala_db_viewer :8091\nAdminer UI"]
        WEBP[["Volumen WebP + AES-256\n/app/media"]]
    end

    G -->|"Auto-Build"| W
    G -->|"Webhook firmado (HMAC)\nPOST /api/webhook/github"| W
    E -->|"REST JSON + JWT\n/api y /media"| W
    W -->|"/api y /media"| T
    T --> CFD
    CFD --> API
    API --> DB
    API --> WEBP
    ADM --> DB
```

### Flujo CI/CD Instantáneo ("Cero Fricción con el Raspberry Pi")
1. Cualquier integrante trabaja en una rama y abre un Pull Request hacia `main`. **GitHub Actions** ([`.github/workflows/pruebas.yml`](./.github/workflows/pruebas.yml)) corre las pruebas del backend (PostgreSQL 16), de la web y del móvil. Solo se fusiona con todo en verde ✅.
2. **Frontend Web:** Cloudflare Workers detecta el push y despliega automáticamente `https://mangala.miguelhg09.workers.dev`.
3. **Backend FastAPI + Base de Datos:** GitHub envía un webhook **firmado** (`X-Hub-Signature-256`) a `https://mangala.miguelhg09.workers.dev/api/webhook/github`; el Worker lo pasa al RPi, FastAPI valida la firma y deja `.deploy/solicitud`. La unidad systemd `mangala-autodeploy.path` ejecuta [`scripts/autodeploy-rpi.sh`](./scripts/autodeploy-rpi.sh) en el host (`git reset --hard origin/main`) y `uvicorn --reload` aplica los cambios en segundos (con respaldo por cron cada 5 minutos). El contenedor ya no ejecuta git ni guarda credenciales de GitHub.
4. **Verificación y vuelta atrás automática:** después de publicar, el script comprueba que el backend arrancó con la versión nueva. Si no arrancó, vuelve solo a la versión anterior, marca ese commit como rechazado (no lo reintenta) y espera el siguiente commit de `main`.
5. **Resultado visible sin entrar al Pi:** junto a cada commit de `main` en GitHub aparece `deploy/raspberry-pi` ✅ / ❌ (con el motivo si falló), y [`/api/health`](https://mangala.miguelhg09.workers.dev/api/health) muestra en `deploy` qué commit está en línea y si está al día con `main`.

### Cómo publicar un cambio (sin acceso al Raspberry Pi)
1. Actualiza tu copia: `git checkout main` y `git pull origin main`.
2. Crea tu rama: `git checkout -b feat/hu-xx-descripcion`.
3. Programa y prueba en tu PC. Si cambiaste `backend/app/models.py`, crea su migración (ver "Cambiar la base de datos").
4. Sube la rama: `git push -u origin feat/hu-xx-descripcion` y abre el Pull Request hacia `main`.
5. Espera las pruebas del PR (pestaña **Checks**). Si algo sale ❌, abre el detalle, corrige y vuelve a hacer push a la misma rama.
6. Con todo ✅, fusiona el PR. En 1–3 minutos:
   - **Web:** Cloudflare publica `main` (Workers & Pages → mangala → Deployments).
   - **Backend:** el commit de `main` muestra `deploy/raspberry-pi` ✅. Si muestra ❌, el Pi sigue con la versión anterior: lee el motivo, arréglalo en un PR nuevo y fusiónalo.
7. **Móvil:** la App se abre desde tu laptop con `npm run start:tunel` (carpeta `mobile/`) y usa el backend del Pi a través del Worker.

**Correr las pruebas del backend en tu PC** (necesitas un PostgreSQL local, por ejemplo el de `docker compose up -d db`):
```bash
cd backend
pip install -r requirements-dev.txt
PG_ADMIN_URL=postgresql://USUARIO:CONTRASEÑA@localhost:5439/postgres bash tests/run_all.sh
```

---

## 4. Diferenciación Clara del Repositorio: Frontend Web (`src/`) vs. Frontend Móvil (`mobile/`) vs. Backend (`backend/`)

Para que los 4 integrantes del equipo trabajen en paralelo sin pisarse archivos, el repositorio está dividido en **3 carpetas principales independientes** que consumen la misma base de datos PostgreSQL 16:

| Carpeta Raíz | Frente del Proyecto | Vistas Incluidas | Cómo se ejecuta / despliega |
| :--- | :--- | :---: | :--- |
| **[`src/`](./src/README.md)**<br>*(con `src/web/` y `src/admin/`)* | **1. Frontend Web**<br>*(Mangala Web Studio + Consola SuperAdmin)* | **`W1` a `W7`** + **`SA1` a `SA5`** | Se despliega automáticamente en **Cloudflare Workers** ([`https://mangala.miguelhg09.workers.dev`](https://mangala.miguelhg09.workers.dev)) en cada `git push origin main`. Local: `pnpm run dev`. |
| **[`mobile/`](./mobile/README.md)**<br>*(con `mobile/src/screens/`)* | **2. Frontend Móvil Lector**<br>*(App Nativa iOS/Android en React Native + Expo)* | **`M1` a `M11`** | Se ejecuta en la app **Expo Go** (SDK 54) del celular: `cd mobile && npm install && npm run start:tunel`. Consume el API del RPi a través del Worker desde cualquier red. |
| **[`backend/`](./backend/)** | **3. Backend API + Base de Datos 3FN**<br>*(FastAPI + PostgreSQL 16 + Adminer en Raspberry Pi)* | **5 Routers REST** + **44 Tablas en 3FN** | Se actualiza en segundos en el **Raspberry Pi 8GB** (`127.0.0.1:8090` / `5439`) mediante el webhook firmado de GitHub en cada push a `main`. |

### Árbol de archivos: qué es cada carpeta y archivo

```text
MangaLa/
├── worker/
│   └── index.ts                        # Worker de Cloudflare: sirve el Web Studio y reenvía /api y /media al RPi (Workers VPC)
│
├── backend/                            # [BACKEND] FastAPI + PostgreSQL 16 (3FN) en Raspberry Pi
│   ├── README.md                       # Guía del backend: dueños, plantilla de endpoint, reglas de la casa y pruebas
│   ├── Dockerfile                      # Python 3.12-slim + Pillow (WebP)
│   ├── requirements.txt                # FastAPI, SQLModel, Alembic, Psycopg2, PyJWT, Bcrypt, Pillow
│   ├── alembic.ini                     # Configuración de las migraciones (ver "Cambiar la base de datos")
│   └── app/
│       ├── main.py                     # Entrypoint FastAPI v3.0, CORS, /api/health, /api/database/schema-status y webhook
│       ├── models.py                   # 44 Tablas Relacionales en Tercera Forma Normal (3FN) — esquema v4
│       ├── database.py                 # Motor PostgreSQL 16 + aplica migraciones al arrancar + Semilla base
│       ├── migrations/versions/        # Migraciones Alembic (0001_esquema_v4 crea tablas, triggers y reglas)
│       ├── seed_v4.py                  # Semilla completa del producto (torneo, comunidad, dinero, tomos…)
│       ├── demo_pitch.py               # Historia del pitch: laura, rebeca, diego y Cenizas de Copán (torneo | preventa)
│       ├── demo_media.py               # Genera las imágenes WebP de ejemplo que falten en media/
│       ├── auth.py                     # Bcrypt + JWT nativo (sin OAuth2) + Guardia get_current_superadmin
│       ├── rotar_contrasenas.py        # Rota las contraseñas de las cuentas semilla desde el .env
│       ├── visibility.py               # Reglas de visibilidad: perfil público del autor, candado +16, caps. gratis
│       ├── validation.py               # Reglas compartidas: errores en español, validación, bitácora, anti-spam
│       ├── media.py                    # Subida segura de imágenes (límites, sin EXIF, WebP con nombre aleatorio)
│       ├── jobs.py                     # Tareas automáticas: torneos que inician, preventas vencidas (y las de Dev 2)
│       ├── torneo.py                   # Cierre del torneo: Top 3 e insignias "Cazatalentos Oficial de [Obra]"
│       └── routers/
│           ├── auth_router.py          # Registro, Login (redirige 'admin' a SA1), Perfil 3FN y KYC Mangala
│           ├── reports_router.py       # Reportes de la comunidad (M7 / W5) → cola de moderación de SA2
│           ├── payments_router.py      # Billetera Tokens, Desbloqueo Capítulos, Balam Escrow, Merch y Retiros
│           ├── works_router.py         # Catálogo 3FN, Creación de Obra, Bloqueo de PDF, Conversión WebP + SHA-256
│           ├── reader_router.py        # Telemetría Proof-of-Read (>=75% y >=45s), Voto Verificado y Embudo Pág 01-18
│           └── admin_router.py         # Consola SuperAdmin (SA1 Ingresos, SA2 Moderación/Tags, SA3 Torneos, SA4 Precios, SA5 Seguridad)
│
├── mobile/                             # [FRONTEND MÓVIL] App Lector en React Native + Expo (M1–M11)
│   ├── README.md                       # Guía para correr la App Móvil en Expo Go
│   ├── package.json                    # React Native + Expo SDK 54 + expo-router
│   ├── app.json                        # Manifiesto Expo iOS / Android
│   ├── app/                            # Rutas expo-router (pestañas, obra, lector, voto…)
│   └── src/
│       ├── screens/                    # Una pantalla por archivo: M1LoginScreen.tsx … M11OfflineVaultScreen.tsx
│       ├── api/client.ts               # Cliente HTTP (JWT + todas las rutas) y api/types.ts
│       ├── session/SessionProvider.tsx # Sesión segura en el teléfono (expo-secure-store)
│       └── theme/palettes.ts           # Paletas "jade" (actual) y "crema" (propuesta) + estilos compartidos
│
├── src/                                # [FRONTEND WEB] Mangala Web Studio (W1–W7) + SuperAdmin (SA1–SA5)
│   ├── README.md                       # Documentación de la arquitectura modular del Frontend Web
│   ├── App.tsx                         # Enrutador principal Web (conecta Studio, SuperAdmin y Modal Simulador)
│   ├── web/
│   │   └── StudioViews.tsx             # Vistas exclusivas del Mangala Web Studio (W1, W3, W4, W5A, W6, W7)
│   ├── admin/
│   │   ├── SuperAdmin.tsx              # Consola SuperAdmin (SA1–SA5) y Login Unificado Web (W2)
│   │   ├── PresaleCampaigns.tsx        # SA1: todas las preventas en Balam Escrow y su cierre (imprenta o reembolso)
│   │   ├── QuarantineReview.tsx        # SA3: votos en cuarentena (aceptar o rechazar con motivo)
│   │   └── adminApi.ts                 # Llamadas del SuperAdmin al backend
│   ├── simulator/
│   │   └── MobilePreviewSimulator.tsx  # Modal simulador para que el autor en W5A/W7 previsualice su capítulo
│   ├── components/
│   │   └── ui.tsx                      # Componentes compartidos Web (Icon, Balam, Logo, Cover, Badge, Button, Toast)
│   ├── index.css                       # Estilos Jade Ancestral Inmersivo (100% pantalla completa en Web)
│   └── main.tsx                        # Punto de montaje React 19 (Cloudflare Workers)
│
├── docs/                               # Documentación para el equipo (no se publica en la web)
│   ├── ESTADO_DEL_PROYECTO.md          # Qué funciona y qué falta HU por HU, cómo probarlo y pendientes por persona
│   ├── ACCESOS_Y_CREDENCIALES.md       # Cuentas, contraseñas y llaves: qué es cada una y cómo verla o cambiarla (sin valores)
│   └── pitch/
│       ├── GUION_DEMO.md               # Guion del pitch ventana por ventana, preparación y plan B
│       └── capturas/                   # Capturas reales de cada ventana del pitch (sirven para el deck)
│
├── scripts/
│   ├── setup-rpi.sh                    # Instalación en el RPi: Docker Compose + túnel + auto-despliegue (systemd y cron)
│   └── autodeploy-rpi.sh               # git pull de main + recarga del backend (lo dispara el webhook o el cron)
├── public/favicon.png                  # Ícono de la web (con su propio .gitattributes para que NO pase por Git LFS)
├── index.html                          # Página base de la web: título, descripción e ícono
├── vite.config.ts                      # Configuración de Vite (puerto 8443 y reenvío de /api y /media al backend)
├── tsconfig.json                       # Reglas de TypeScript de la web
├── package.json                        # Dependencias y comandos de la web (dev, build, deploy:cloudflare)
├── package-lock.json · pnpm-lock.yaml  # Versiones exactas de las dependencias (una por gestor: npm y pnpm)
├── .mise.toml                          # Fija Node 22 y pnpm 10 para el build (no borrar)
├── docker-compose.yml                  # PostgreSQL 16 + FastAPI + Adminer (solo 127.0.0.1) + cloudflared (perfil "rpi")
├── .env.example                        # Plantilla de variables y secretos (copiar como .env; .env nunca se sube)
├── .deploy/                            # Buzón del webhook en el RPi (vacío en Git; solo guarda .gitkeep)
├── .github/                            # Pruebas automáticas de cada PR (workflows/pruebas.yml) y plantilla de PR
├── .gitattributes · .gitignore         # Qué archivos van por Git LFS (imágenes) y cuáles nunca se suben (.env, node_modules…)
├── wrangler.jsonc                      # Worker de Cloudflare: assets del Web Studio + binding Workers VPC (MANGALA_API)
├── AI_CONTEXT.md                       # Documento Maestro de Contexto Completo para IAs y Desarrolladores
├── AGENTS.md                           # Instrucciones automáticas para agentes de IA
├── CLAUDE.md                           # Instrucciones automáticas para Claude / Cursor
└── README.md                           # Este documento
```

---

## 5. Esquema Relacional de Base de Datos en 3FN (`44 Tablas` en PostgreSQL 16)

La base de datos fue diseñada desde cero en **Tercera Forma Normal (`3FN`)** para cubrir los **3 frentes del ecosistema** (**App Móvil Lector `M1–M11`**, **Mangala Web Studio `W1–W7`** y **Consola SuperAdmin `SA1–SA5`**) sin arreglos separados por comas, sin redundancia de divisas y con libros mayores inmutables (*append-only*, protegidos por triggers de PostgreSQL):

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

    USERS ||--o{ PHONE_VERIFICATIONS : "OTP del teléfono (W2)"
    USERS ||--o{ SUBSCRIPTIONS : "Pase Lector o Mangala Pro"
    MANGALA_PROFILES ||--o{ CREATOR_EARNINGS : "ganancias inmutables (W6, SA1)"
    USERS ||--o{ CONTENT_REPORTS : "reporta contenido (SA2)"
    CHAPTERS ||--o{ PAGE_COMMENTS : "comentarios por página (M5A)"
    TOURNAMENT_VOTES_AND_REVIEWS ||--o{ REVIEW_LIKES : "me gusta a la reseña (M7)"
    CURATED_LISTS ||--o{ CURATED_LIST_REACTIONS : "me gusta o guardar (M7)"
    USERS ||--o{ READING_SHELVES : "estantería (M8)"
    MANGALA_PROFILES ||--o{ AUTHOR_FOLLOWS : "seguidores (M9)"
    WORKS ||--o{ DIGITAL_VOLUMES : "tomos digitales"
    DIGITAL_VOLUMES ||--o{ VOLUME_PURCHASES : "compras (M11)"
```

### Inventario de las 44 Tablas por Módulo
1. **Módulo 1 — Catálogos Base (`3 tablas`):** `countries`, `categories`, `tags`.
2. **Módulo 2 — Identidad, Roles y Perfiles (`4 tablas`):** `users` (`READER | MANGALA | SUPERADMIN`), `mangala_profiles`, `user_favorite_tags`, `phone_verifications`.
3. **Módulo 3 — Catálogo Editorial y Moderación (`8 tablas`):** `works` (`DRAFT | IN_REVIEW | PUBLISHED | REJECTED | SUSPENDED`; formato `MANGA_COMIC | WEBTOON_VERTICAL | NOVELA_LIGERA | ONE_SHOT`), `work_tags`, `chapters` (con `fast_pass_until`), `chapter_pages`, `glossary_terms`, `smart_split_contracts`, `editorial_moderation_logs`, `content_reports`.
4. **Módulo 4 — Motor Financiero, Tokens, Balam Escrow y Merch (`13 tablas`):** `platform_pricing_configs`, `token_packages`, `token_ledger`, `chapter_unlocks`, `presale_campaigns`, `merch_items`, `commerce_orders`, `commerce_order_items`, `creator_payout_withdrawals`, `creator_earnings`, `subscriptions`, `digital_volumes`, `volume_purchases`.
5. **Módulo 5 — Torneo Mensual y *Proof-of-Read* (`4 tablas`):** `tournament_editions`, `tournament_enrollments` (puntaje 40/35/15/10), `reading_telemetry`, `tournament_votes_and_reviews` (un voto por obra y torneo, campos antifraude).
6. **Módulo 6 — Comunidad, Pasaporte Lector y Bóveda Offline (`11 tablas`):** `user_top_favorites`, `user_badges`, `curated_lists`, `curated_list_items`, `curated_list_reactions`, `review_likes`, `page_comments`, `reading_shelves`, `author_follows`, `panel_clips`, `offline_encrypted_downloads`.
7. **Módulo 7 — Seguridad y Auditoría SuperAdmin (`1 tabla`):** `security_audit_logs`.

*(Nota: son 44 clases declaradas en [`backend/app/models.py`](./backend/app/models.py); PostgreSQL además tiene la tabla interna `alembic_version`, que guarda qué migraciones ya se aplicaron).*

### Reglas que impone la propia base de datos
Estas reglas viven en PostgreSQL (migraciones `0001_esquema_v4`, `0002_motor_financiero` y `0003_moderacion_y_seguridad`), así que se cumplen aunque un router tenga un error:
- **Fecha de nacimiento inmutable (HU-01):** el trigger `trg_users_guard` rechaza cualquier cambio de `users.birth_date` y recalcula `is_over_16` solo, a partir de la fecha.
- **Libros solo de inserción:** `token_ledger`, `creator_earnings` y `security_audit_logs` no aceptan `UPDATE` ni `DELETE` (triggers `trg_<tabla>_append_only`). Para corregir un movimiento se inserta otro que lo compense.
- **Valores válidos (`CHECK`):** rol y estado de la cuenta, estado KYC, tamaño de letra del lector (14–24), clasificación de edad, formato, estado de publicación y estado editorial de la obra, estrellas del voto (0.5–5.0), plan y estado de la suscripción, estantería, reportes de contenido (tipo, motivo y estado), torneos (liga, formato y estado), pedidos y retiros, y que el *Smart Split* sume 100 %.
- **Unicidad (`UNIQUE`):** un voto por lector, obra y torneo; un "me gusta" por reseña; una reacción por lista; una estantería por obra; seguir a un autor una sola vez; un tomo comprado una sola vez.

### Cambiar la base de datos (migraciones)
El esquema **ya no se crea con `create_all`**: lo crean las migraciones de Alembic en `backend/app/migrations/versions/`. El backend las aplica solo al arrancar, así que el Raspberry Pi se actualiza con cada merge a `main` sin borrar datos.

**Regla de oro:** nunca edites una migración que ya está en `main`. Si algo cambió, crea otra migración nueva.

Pasos para agregar o cambiar una tabla o columna:
1. Cambia el modelo en `backend/app/models.py`.
2. Levanta tu entorno local (`docker compose up -d db backend`) y genera la migración comparando el modelo con la base:
   ```bash
   docker compose exec backend alembic revision --autogenerate --rev-id 0004 -m "agrega x"
   ```
   El archivo aparece en `backend/app/migrations/versions/0004_agrega_x.py` (la carpeta `app` está montada en el contenedor). Usa el siguiente número libre en `--rev-id` (la última es `0003_moderacion_y_seguridad`) para que el orden se entienda a simple vista.
3. **Revisa el archivo generado.** Alembic no detecta triggers, renombres de columnas ni datos que haya que mover; eso se escribe a mano con `op.execute("...")`. Si agregas una columna obligatoria a una tabla con datos, dale un `server_default`.
4. Aplica y prueba en local: `docker compose exec backend alembic upgrade head` (o reinicia el backend). Para confirmar que el modelo y la base coinciden: `docker compose exec backend alembic check`.
5. Haz commit de **los dos archivos** (`models.py` y la migración) en tu rama y abre el Pull Request. Al fusionarlo, el Pi se actualiza solo.

Si dos personas crean migraciones en paralelo, Alembic avisará de "multiple heads". Se arregla en la rama que entra segunda: cambia su `down_revision` para que apunte a la migración que ya está en `main`.

---

## 6. Planeación de Épicas y Distribución para el Equipo de 4 Integrantes

El proyecto comprende **10 Épicas** y **38 Historias de Usuario (`HU-01` a `HU-38`)** organizadas en **3 Sprints** para 4 integrantes trabajando en paralelo, divididos por capa:

| Integrante | Rol en el Equipo | Qué le toca | Historias de Usuario |
| :--- | :--- | :--- | :--- |
| **Miguel — Dev 1 (Coordinador / Infra & SuperAdmin)** | Arquitectura, BD 3FN, Raspberry Pi y CI/CD, Motor Financiero, Consola SuperAdmin y reglas compartidas del backend | Backend y pantallas de sus HU: `W1`, `W2`, `W6`, `M1`, `M10`, `SA1–SA5` (`auth_router.py`, `payments_router.py`, `admin_router.py`, `public_router.py`, `reports_router.py`, `finance.py`, `validation.py`, `media.py`, `jobs.py`) | `HU-01` a `HU-11`, `HU-34` a `HU-38` |
| **Abraham — Dev 2 (Backend)** | Obras y capítulos, lector y telemetría, torneo y votos, comunidad, Pasaporte y offline | `works_router.py`, `reader_router.py` y el futuro `community_router.py` ([guía del backend](./backend/README.md)) | Backend de `HU-12` a `HU-33` |
| **Hugo (Frontend Web)** | Mangala Web Studio editorial | `W3`, `W4`, `W5A`, `W7` (`src/web/StudioViews.tsx`) | Pantallas de `HU-12` a `HU-16` y `HU-24` a `HU-26` |
| **Sofía (Frontend Móvil)** | App del lector en React Native + Expo | Todas las pantallas `M1–M11` (`mobile/`) | Pantallas de `HU-17` a `HU-33` (y mantenimiento de `M1` y `M10`) |

El avance real de cada HU está en [`docs/ESTADO_DEL_PROYECTO.md`](./docs/ESTADO_DEL_PROYECTO.md).

---

## 7. Comandos Rápidos de Desarrollo Local y Despliegue

### En tu PC (Windows / macOS / Linux)
Guía completa, paso a paso (Docker, `.env`, web, App Móvil y pruebas): [`docs/LEVANTAR_LA_PLATAFORMA.md`](./docs/LEVANTAR_LA_PLATAFORMA.md).

```bash
# 1. Instalar dependencias de frontend (solo la primera vez)
pnpm install

# 2. Correr servidor de desarrollo web local
pnpm run dev

# 3. Subir cambios: trabaja en una rama y abre un Pull Request hacia main.
#    Al fusionar en main se actualizan Cloudflare Workers y el Raspberry Pi automáticamente.
git checkout -b feat/hu-xx-descripcion
git add .
git commit -m "feat(hu-xx): implementación de historia de usuario"
git push origin feat/hu-xx-descripcion
```

En `npm run dev`, Vite reenvía `/api` y `/media` al Worker público (que llega al RPi). Para usar tu propio backend de Docker, define `MANGALA_API_PROXY=http://localhost:8090` en `.env`.

### En el Raspberry Pi 8GB
```bash
cd ~/proyectos/MangaLa
cp .env.example .env      # solo la primera vez: reemplaza todos los CAMBIAR
bash scripts/setup-rpi.sh
```

---

## 8. Puesta en Marcha: Raspberry Pi + Cloudflare Workers VPC (una sola vez)

1. **Túnel privado:** en el panel de Cloudflare ve a *Workers VPC → Tunnels → Create*, ponle `mangala-rpi` y copia el **token** del comando de instalación en `CLOUDFLARE_TUNNEL_TOKEN` del `.env` del RPi. (No hace falta comprar dominio: el túnel no publica ninguna URL.)
2. **Servicio VPC:** en tu PC, con `npx wrangler login` hecho:
   ```bash
   npx wrangler vpc service create mangala-api --type http --tunnel-id <ID_DEL_TUNEL> --ipv4 127.0.0.1 --http-port 8090
   ```
   Copia el `service_id` que devuelve en [`wrangler.jsonc`](./wrangler.jsonc) (`vpc_services[0].service_id`).
3. **RPi:** completa el resto del `.env` (genera cada secreto con `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`) y ejecuta `bash scripts/setup-rpi.sh`.
4. **Rotar contraseñas antiguas** (estuvieron publicadas en el repo): `docker compose exec backend python -m app.rotar_contrasenas`. Si la base de datos ya existía, cambia también la de PostgreSQL: `docker compose exec db psql -U mangala_user -d mangala_db -c "ALTER USER mangala_user WITH PASSWORD 'NUEVA'"` y pon la misma en `POSTGRES_PASSWORD`.
5. **Webhook de GitHub:** *Settings → Webhooks → Add webhook* con URL `https://mangala.miguelhg09.workers.dev/api/webhook/github`, *Content type* `application/json`, *Secret* = `GITHUB_WEBHOOK_SECRET` y solo el evento *push*.
6. **Verifica:** `https://mangala.miguelhg09.workers.dev/api/health` debe responder `{"status": "ok", ...}`.
