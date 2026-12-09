# `AI_CONTEXT.md` — Manual Maestro de Contexto e Ingeniería para Agentes de IA (`MangaLa`)

> **PROPÓSITO DE ESTE DOCUMENTO:**
> Este archivo contiene el **100% del contexto funcional, reglas de negocio inquebrantables, diseño visual, arquitectura de infraestructura, esquema relacional de base de datos en 3FN, contratos de API REST y catálogo de las 38 Historias de Usuario (`HU-01` a `HU-38`)** del proyecto **MangaLa**.
>
> **INSTRUCCIÓN PARA CUALQUIER IA (Antigravity, Claude Code, Cursor, GitHub Copilot, Windsurf, ChatGPT):**
> Cuando un integrante del equipo te pida implementar, corregir o extender cualquier Historia de Usuario (`HU`), vista (`M1–M11`, `W1–W7`, `SA1–SA5`) o endpoint del backend, **sigue estrictamente las especificaciones de este documento sin romper las reglas ni alterar los puertos o credenciales semilla**.

---

## 1. Identidad del Proyecto y Separación de Clientes

- **Nombre Oficial:** **MangaLa**
- **Lema:** *«El manga que nace aquí. De la pantalla al papel.»*
- **Mascota / Sello Fiduciario:** **Balam** (el jaguar mesoamericano de jade y obsidiana).
- **Origen Regional:** **`[HN] Honduras`** con alcance a los 6 países de Centroamérica (`HN`, `GT`, `SV`, `CR`, `NI`, `PA`).
- **Tres Frentes del Ecosistema (Separados Físicamente por Carpeta en el Repositorio) Conectados a una Misma Base de Datos PostgreSQL 16:**
  1. **Frontend Web — Portal Público + Mangala Web Studio (`W1` a `W7` en [`src/web/StudioViews.tsx`](./src/web/StudioViews.tsx)):** Desplegado en Cloudflare Workers (`https://mangala.miguelhg09.workers.dev`). Es una aplicación **100% de escritorio/web a pantalla completa** para aterrizaje comercial (`W1`), login/activación (`W2`), analítica de retención (`W3`), creación de obra (`W4`), subida de capítulos WebP sin PDF (`W5A`), finanzas/retiros (`W6`) y contratos *Smart Split* + glosario (`W7`).
  2. **Frontend Web — Consola Central SuperAdmin (`SA1` a `SA5` en [`src/admin/SuperAdmin.tsx`](./src/admin/SuperAdmin.tsx)):** Vive integrada en el Frontend Web (`src/admin/`) y el Backend FastAPI (`backend/app/routers/admin_router.py`). Al iniciar sesión en `W2` con credenciales de SuperAdmin (usuario `admin`; contraseña en el `.env` del RPi), el sistema redirige **directamente a `SA1` (Dashboard de Ingresos de Plataforma, Comisiones y Balam Escrow)**.
  3. **Frontend Móvil — App Lector en React Native + Expo (`M1` a `M11` en [`mobile/`](./mobile/README.md)):** Vive en su propia carpeta raíz **`/mobile`** (Expo SDK 54 + expo-router: rutas en `mobile/app/`, una pantalla por archivo en `mobile/src/screens/`, cliente en `mobile/src/api/client.ts`, sesión en `mobile/src/session/`). Se ejecuta en dispositivos iOS y Android mediante **Expo Go para SDK 54** (`cd mobile && npm run start:tunel`). *(Adicionalmente, el Web Studio cuenta en [`src/simulator/MobilePreviewSimulator.tsx`](./src/simulator/MobilePreviewSimulator.tsx) con un modal de previsualización para cuando el autor en `W5A` o `W7` pulsa "Ver en App Móvil").*

---

## 2. Reglas de Negocio Inquebrantables (PROHIBIDO VIOLAR)

1. **CERO OAuth2 de Terceros:**
   - **Prohibido** agregar botones o flujos de *"Continuar con Google / Apple / Facebook"*.
   - Toda autenticación es **100% nativa** (usuario/correo + contraseña hasheada con `bcrypt` + token `JWT` HS256) en `POST /api/auth/register` y `POST /api/auth/login`.
2. **CERO Subida de Archivos `.PDF`:**
   - En `W5A` y `POST /api/works/{work_id}/chapters`, cualquier archivo `.pdf` (`application/pdf`) debe ser **rechazado inmediatamente con HTTP 400**.
   - Solo se aceptan imágenes por página (`JPG`, `PNG`, `WebP`) para Manga/Webtoon o texto enriquecido Markdown para Novela Ligera.
   - El backend convierte automáticamente cada imagen a formato **`.webp` optimizado**, calcula dimensiones, detecta composición doble (*spread*) y genera el **sello criptográfico `SHA-256` de autoría original**.
3. **Candado Antifraude *Proof-of-Read* en el Torneo Mensual:**
   - Un lector **NO puede votar** en `M6` (`POST /api/reader/vote`) por mero favoritismo o clic rápido.
   - Para emitir un voto válido se requiere:
     1. Haber **desbloqueado el capítulo con Plumas** (`chapter_unlocks`) si es un capítulo de estreno.
     2. Haber completado la telemetría **`reading_telemetry`** con **`scroll_pct >= 75.0`** (mínimo 75% de páginas recorridas) **Y** **`active_seconds >= 45`** (mínimo 45 segundos de lectura activa).
4. **Economía de Plumas, Comisiones y *Balam Escrow* (`1 USD = L 24.75 HNL`):**
   - **Capítulos 1 al 3:** Siempre gratuitos (`0 Plumas`) para enganchar al lector.
   - **Capítulos de Estreno (Cap. 4+):** Costo configurable en `SA4` (por defecto **`15 Plumas`**). Reparto: **`70%` neto al Mangala / `30%` comisión MangaLa**.
   - **Tomos Digitales Compilados (`M11`):** Costo por defecto **`120 Plumas`** o **`$4.99 USD`**. Reparto: **`70%` Mangala / `30%` Plataforma**.
   - **Propinas Directas en Voto (`M6`):** Costo sugerido **`20 Plumas`**. Reparto: **`90%` Mangala / `10%` Plataforma**.
   - **Preventa Física del Ganador en *Balam Escrow* (`M4` / `M10` / `W6` / `SA1`):** Meta de **`100 copias`** a **`$12.00 USD` (`L 297.00 HNL`)** cada una. El dinero permanece retenido en fideicomiso (*Balam Escrow*) hasta llegar a `100/100`. Si llega a 100, se libera a la imprenta aliada (`90%` imprenta+autor / `10%` plataforma); si no llega al cierre, se reembolsa el 100% al lector.
5. **Moderación Editorial por el SuperAdmin (`SA2`):**
   - Toda obra tiene `moderation_status` (`DRAFT | IN_REVIEW | PUBLISHED | REJECTED | SUSPENDED`).
   - El SuperAdmin en `SA2` puede filtrar obras por autor, **poner cualquier obra en `"En Revisión"` (`IN_REVIEW`)**, modificar su ficha/categoría/clasificación, o **soltarla y publicarla (`PUBLISHED`)**.
   - Solo las obras en estado `PUBLISHED` son visibles para los lectores en la App Móvil (`M2`, `M3`, `M4`).
6. **Candado de Edad (`+16`) y Prohibición de `+18 / NSFW`:**
   - La fecha de nacimiento (`birth_date`) es **inmutable** tras el registro.
   - Si el usuario tiene menos de 16 años (`is_over_16 = False`), se ocultan las obras con clasificación `PLUS_16` (*Seinen*).
   - El contenido `+18 / NSFW` está **estrictamente prohibido** en toda la plataforma.
7. **Salud del Artista y Duplas Creativas (`W7`):**
   - **Contratos *Smart Split*:** Un autor principal y un co-autor pueden dividir automáticamente sus regalías (`50% / 50%` o `60% / 40%`, sumando siempre `100%`).
   - **Modo Pausa Programada (*Hiatus Ético*):** Permite anunciar fecha de regreso congelando la métrica de retención sin penalización algorítmica.

---

## 3. Sistema de Diseño Visual: manual de marca v2.1 (antes `Jade Ancestral Inmersivo`)

- **Logos oficiales:** cara de Balam y logotipo «MangaLa» en `public/brand/` (componentes `<Balam />` y `<Logo />` de `src/components/ui.tsx`; `tone="cream"` sobre fondos oscuros), favicon en `public/`, e íconos de la App en `mobile/assets/`. Se regeneran desde las imágenes originales con `python scripts/generar_marca.py <carpeta_iconos> <repo>`; no van en Git LFS.
- **Sin códigos internos en pantalla:** los códigos de vista (`W1–W7`, `SA1–SA5`, `M1–M11`) y de historia (`HU-xx`) son solo para el código y la documentación; la interfaz usa nombres descriptivos ("Dashboard de Ingresos", "Mis Obras"…).
- **Moneda en pantalla: Lempira (HNL).** El backend guarda y cobra en dólares (`*_usd`), pero la web muestra **todos** los montos en Lempiras (`L 1,234.50`) con la tasa oficial de `SA4` (`EXCHANGE_RATE_HNL`). Usa `lempiras()`, `usdFromLempiras()` y `<LempiraInput />` de [`src/components/money.tsx`](./src/components/money.tsx); el backend expone la tasa como `hnl_rate` (`/api/payments/studio/finance`, `/api/public/presales`) y sus mensajes usan `finance.lempiras()`. Las cuentas de cobro de los Mangalas se liquidan en `HNL`.
- **Regla de Oro de Iconografía:** **PROHIBIDO usar emojis de sistema** (`🔥`, `🏆`, `💰`, etc.) en componentes de interfaz. Usa **exclusivamente** el componente vectorial `<Icon name="..." />` definido en [`src/components/ui.tsx`](./src/components/ui.tsx).
- **Paleta de la web (manual de marca v2.1, tokens en `:root` de [`src/index.css`](./src/index.css)):**
  - `--paper` `#FBF4E8` (Papel, fondo) · `--surface` `#F5E5CB` (Crema, tarjetas) · `--surface-2` `#EEDAB8` (paneles internos).
  - `--ink` `#2C1D16` (Cacao, texto principal) · `--ink-2` `#5B4436` y `--ink-3` `#735A48` (texto secundario, AA sobre papel y crema).
  - `--amber` `#E59E36` (Ámbar): **una sola acción primaria sólida por pantalla**, siempre con texto cacao. `--amber-soft` para fondos suaves y `--accent-ink` `#8A500A` (Tostado oscuro) para texto de acento sobre claro.
  - `--leaf` `#6F9A5A` / `--leaf-ink` `#4A6E3C` (Hoja): éxito, verificado, pagado, publicado.
  - `--achiote` `#C8452B` / `--danger-ink` `#B23A22` (Achiote): errores, caídas de retención y acciones destructivas.
  - `--sand` `#B7A590` (Arena) y `--bark` `#4A3328` (Corteza) para bordes, neutros y detalles.
  - Insignias (`<Badge>`): por defecto ámbar suave; `gold` (ámbar sólido) solo para lo que pide atención; `success`, `danger`, `dark` y `muted` para estados.
  - La App Móvil tiene sus propias paletas en [`mobile/src/theme/palettes.ts`](./mobile/src/theme/palettes.ts).
- **Tipografías:**
  - Títulos y cabeceras: `'RocknRoll One'`
  - Cuerpo de interfaz: `'Zen Maru Gothic'`
  - Lectura de Novela Ligera (`M5A`): `'Literata'` (con selector de tema `OLED | SEPIA | PAPEL` y tamaños `16px | 18px | 21px`)
  - Hashes `SHA-256`, folios `#ML-XXXXX` y bitácoras: `'JetBrains Mono'`

---

## 4. Infraestructura en Vivo, Puertos y Variables de Entorno

### 4.1 Servidor Backend y Base de Datos (Raspberry Pi 8GB)
- **Ruta del repositorio en el Raspberry Pi:** `/home/admin/proyectos/MangaLa`
- **Contenedores Docker activos ([`docker-compose.yml`](./docker-compose.yml)):**
  - `mangala_backend`: **`127.0.0.1:8090`** → contenedor `8000` (`uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`). Monta `./backend/app` en `/app/app` (recarga instantánea) y `./.deploy` en `/deploy` (solicitudes del webhook).
  - `mangala_postgres`: **`127.0.0.1:5439`** → contenedor `5432` (`postgres:16-alpine`). Usuario `mangala_user`, base `mangala_db`; la contraseña vive solo en el `.env` del RPi.
  - `mangala_db_viewer`: **`127.0.0.1:8091`** → contenedor `8080` (`adminer:latest`).
  - `mangala_tunnel` (perfil `rpi`): `cloudflared` conectado a **Workers VPC**; es la única entrada desde Internet.
- **IMPORTANTE:** **Nunca cambies los puertos `8090`, `5439` ni `8091`**, ya que fueron asignados específicamente para no chocar con otros contenedores que corren en el mismo Raspberry Pi.
- **Acceso desde Internet:** solo a través del Worker `https://mangala.miguelhg09.workers.dev/api/...` (Workers VPC → túnel privado → `127.0.0.1:8090`). El RPi no tiene URL pública propia.
- **Secretos:** `JWT_SECRET`, `POSTGRES_PASSWORD`, `SEED_ADMIN_PASSWORD`, `SEED_DEMO_PASSWORD`, `GITHUB_WEBHOOK_SECRET` y `CLOUDFLARE_TUNNEL_TOKEN` viven en `.env` (plantilla: `.env.example`). **Nunca** escribas contraseñas ni secretos en el código, la documentación o los commits.
- **Historia del pitch:** `docker compose exec backend python -m app.demo_pitch torneo|preventa` crea o actualiza `laura`, `rebeca`, `diego` y *Cenizas de Copán* sin tocar otras cuentas (se puede repetir). Guion ventana por ventana: [`docs/pitch/GUION_DEMO.md`](./docs/pitch/GUION_DEMO.md). Qué es cada secreto y cómo verlo o rotarlo: [`docs/ACCESOS_Y_CREDENCIALES.md`](./docs/ACCESOS_Y_CREDENCIALES.md).

### 4.2 Frontend Web (Cloudflare Workers)
- **URL Pública:** `https://mangala.miguelhg09.workers.dev`
- **Configuración:** [`wrangler.jsonc`](./wrangler.jsonc) + [`worker/index.ts`](./worker/index.ts): sirve `./dist` y reenvía `/api/*` y `/media/*` al RPi por el binding `MANGALA_API` (Workers VPC).

---

## 5. Esquema Completo de Base de Datos en 3FN ([`backend/app/models.py`](./backend/app/models.py))

La base de datos PostgreSQL 16 consta de **46 tablas en Tercera Forma Normal (`3FN`) — esquema v4 + `chapter_polls` y `chapter_poll_votes` (migración `0008`)**. Las tablas, triggers y reglas los crean las **migraciones de Alembic** (`backend/app/migrations/versions/`), que el backend aplica solo al arrancar ([`backend/app/database.py`](./backend/app/database.py)). Los datos de ejemplo salen de `database.py` + [`backend/app/seed_v4.py`](./backend/app/seed_v4.py), y las imágenes WebP de ejemplo de [`backend/app/demo_media.py`](./backend/app/demo_media.py):

| # | Nombre de Tabla SQL | Modelo Python (`models.py`) | Propósito y Claves Principales |
| :-: | :--- | :--- | :--- |
| 1 | `countries` | `Country` | `code` (PK: `HN`, `GT`, `SV`, `CR`, `NI`, `PA`), `currency_code` (`HNL`), `exchange_rate_usd` (`24.75`). |
| 2 | `categories` | `Category` | Categorías/géneros oficiales creados por el SuperAdmin en `SA2` (`id`, `slug`, `name`, `is_active`). |
| 3 | `tags` | `Tag` | Catálogo global de `#Tags` (`id`, `slug`, `display_name`, `tag_type`: `THEME \| REGION \| MOOD`, `is_active`). |
| 4 | `users` | `User` | Cuenta unificada sin OAuth2 (`id`, `username`, `email`, `password_hash`, `birth_date`, `is_over_16`, `country_code` FK, `role`: `READER \| MANGALA \| SUPERADMIN`, `status`: `ACTIVE \| SUSPENDED \| DELETED`, `token_balance`, `has_mangala_pass`). |
| 5 | `mangala_profiles` | `MangalaProfile` | Perfil 1:1 del autor (`user_id` FK único, `pen_name`, `creator_role`, `phone_sms_verified` único, `bank_name`, `verification_status`: `PENDING \| VERIFIED \| REJECTED`, `available_earnings_usd`, `pending_escrow_usd`). |
| 6 | `user_favorite_tags` | `UserFavoriteTag` | Tabla puente N:M entre `users` y `tags` para onboarding `M1`. |
| 7 | `works` | `Work` | Ficha maestra de obra (`id`, `author_profile_id` FK, `category_id` FK, `title`, `slug`, `format`: `MANGA_COMIC \| WEBTOON_VERTICAL \| NOVELA_LIGERA`, `reading_dir`: `RTL \| LTR`, `age_rating`: `ATP \| PLUS_13 \| PLUS_16`, `moderation_status`: `DRAFT \| IN_REVIEW \| PUBLISHED \| REJECTED \| SUSPENDED`, `is_tournament_winner`, `boost_48h_active`, `hiatus_active`). |
| 8 | `work_tags` | `WorkTag` | Tabla puente N:M entre `works` y `tags`. |
| 9 | `chapters` | `Chapter` | Capítulos de una obra (`id`, `work_id` FK, `chapter_number`, `title`, `requires_tokens`, `token_cost`, `novel_content_md`, `sha256_authorship_seal`, `moderation_status`). |
| 10 | `chapter_pages` | `ChapterPage` | Páginas WebP individuales 1FN (`id`, `chapter_id` FK, `page_number`, `image_webp_url`, `width_px`, `height_px`, `has_double_spread_warning`, `retention_pct`, `drop_alert_note`). |
| 11 | `glossary_terms` | `GlossaryTerm` | Glosario interactivo anti-spoilers (`id`, `work_id` FK, `min_chapter_number`, `term`, `definition`). |
| 12 | `smart_split_contracts` | `SmartSplitContract` | Co-autoría con división automática (`work_id` FK, `primary_author_id` FK, `collaborator_author_id` FK, `primary_share_pct`, `collaborator_share_pct`). |
| 13 | `editorial_moderation_logs` | `EditorialModerationLog` | Bitácora *append-only* de revisiones y publicaciones ejecutadas por el SuperAdmin en `SA2`. |
| 14 | `platform_pricing_configs` | `PlatformPricingConfig` | Parámetros económicos configurables en `SA4` (`CHAPTER_UNLOCK_TOKENS=15`, `DIGITAL_VOLUME_TOKENS=120`, `SUGGESTED_TIP_TOKENS=20`, `PLATFORM_CHAPTER_FEE_PCT=30`, `PLATFORM_TIP_FEE_PCT=10`, `MANGALA_PASS_USD=2.99`, `PRESALE_UNIT_USD=12.00`, `EXCHANGE_RATE_HNL=24.75`). |
| 15 | `token_packages` | `TokenPackage` | Paquetes de recarga en `M10` y `SA4` (`STARTER_60`, `POPULAR_200`, `PRO_500`). |
| 16 | `token_ledger` | `TokenLedger` | Libro mayor contable *append-only* de movimientos de Plumas (`TOPUP_PURCHASE`, `CHAPTER_UNLOCK`, `AUTHOR_TIP`, `PASS_BONUS`). |
| 17 | `chapter_unlocks` | `ChapterUnlock` | Registro de capítulos pagados con Plumas por cada lector (habilita derecho a voto). |
| 18 | `presale_campaigns` | `PresaleCampaign` | Campaña de preventa física en *Balam Escrow* (`work_id` FK, `tournament_id` FK, `unit_price_usd=12.00`, `goal_copies=100`, `reserved_copies=86`, `escrow_status`). |
| 19 | `merch_items` | `MerchItem` | Artículos de Merch Oficial y Tomos Digitales (`APPAREL`, `POSTER`, `DIGITAL_VOLUME`). |
| 20 | `commerce_orders` | `CommerceOrder` | Encabezado de órdenes y recibos `#ML-XXXXX` (`user_id` FK, `order_category`, `payment_method`, `total_usd`, `total_local`, `escrow_status`). |
| 21 | `commerce_order_items` | `CommerceOrderItem` | Líneas de detalle 1FN de cada orden de compra. |
| 22 | `creator_payout_withdrawals` | `CreatorPayoutWithdrawal` | Solicitudes de retiro bancario local (`W6` → aprobadas por SuperAdmin en `SA1`). |
| 23 | `tournament_editions` | `TournamentEdition` | Convocatorias del Torneo Mensual creadas en `SA3` (`name`, `league`, `starts_at`, `ends_at`, `genre_freeze_at`, `proof_min_scroll_pct=75`, `proof_min_seconds=45`, `winner_work_id`). |
| 24 | `tournament_enrollments` | `TournamentEnrollment` | Obras inscritas por edición del torneo con sus votos y posición certificada. |
| 25 | `reading_telemetry` | `ReadingTelemetry` | Telemetría de lectura y certificación `proof_of_read_ok` (`scroll_pct >= 75` y `active_seconds >= 45`). |
| 26 | `tournament_votes_and_reviews` | `TournamentVote` | Votos verificados, calificación `0.5–5.0 ★`, propina en Plumas y reseñas con bandera `has_spoilers`. |
| 27 | `user_top_favorites` | `UserTopFavorite` | Las 4 obras favoritas del Pasaporte Lector (`M8`, slots `1..4`). |
| 28 | `user_badges` | `UserBadge` | Medallas e insignias ganadas (`CAZATALENTOS`, `JUEZ_VERIFICADO`, `MECENAS_FUNDADOR`). |
| 29 | `curated_lists` | `CuratedList` | Listas comunitarias curadas por lectores (`M7` / `M8`). |
| 30 | `curated_list_items` | `CuratedListItem` | Obras dentro de cada lista curada. |
| 31 | `panel_clips` | `PanelClip` | Recortes virales 9:16 con código QR generados desde el lector móvil (`M5A`). |
| 32 | `offline_encrypted_downloads` | `OfflineEncryptedDownload` | Bóveda de capítulos descargados con cifrado `AES-256` (`M11`). |
| 33 | `security_audit_logs` | `SecurityAuditLog` | Bitácora de seguridad *append-only* (`SA5`: inicios de sesión, altas/bajas de usuarios, cambios de precios y moderación). |
| 34 | `phone_verifications` | `PhoneVerification` | `W2` (`HU-04`): código OTP por SMS/WhatsApp para activar el perfil Mangala (`phone_e164`, `code_hash`, `attempts`, `expires_at`, `verified_at`). |
| 35 | `subscriptions` | `Subscription` | `M10` / `W6` (`HU-11`): `plan`: `PASE_LECTOR` ($2.99) \| `MANGALA_PRO` ($4.99); `status`: `ACTIVE \| CANCELLED \| EXPIRED \| PAST_DUE`; `sales_channel`. |
| 36 | `creator_earnings` | `CreatorEarning` | `W6` / `SA1` (`HU-08`, `HU-09`, `HU-34`): ganancias del autor, una fila por ingreso, **solo inserción** (`gross_usd`, `store_fee_usd`, `platform_fee_usd`, `split_pct`, `net_usd`, `available_at`). |
| 37 | `content_reports` | `ContentReport` | `SA2` / `M7` (`HU-28`, `HU-35`): reportes de reseñas, comentarios, obras o listas (`target_type`, `target_id`, `reason`, `status`, `resolution_note`). |
| 38 | `page_comments` | `PageComment` | `M5A` (`HU-20`): comentarios anclados a una página (`chapter_id`, `page_number`, `has_spoilers`, `is_hidden_by_admin`). |
| 39 | `review_likes` | `ReviewLike` | `M7` (`HU-28`): "me gusta" a una reseña, uno por lector. |
| 40 | `curated_list_reactions` | `CuratedListReaction` | `M7` (`HU-29`): "me gusta" o "guardar" en una lista curada. |
| 41 | `reading_shelves` | `ReadingShelf` | `M8` (`HU-31`): estantería del Pasaporte (`READING \| COMPLETED \| TO_READ`). |
| 42 | `author_follows` | `AuthorFollow` | `M9` (`HU-32`): lectores que siguen a un Mangala. |
| 43 | `digital_volumes` | `DigitalVolume` | `M11` / `M4` (`HU-33`): tomo digital compilado (`from_chapter`, `to_chapter`, `includes_extras`, `price_usd`, `token_price`). |
| 44 | `volume_purchases` | `VolumePurchase` | `M11` (`HU-33`): compra de un tomo (permiso de descarga offline permanente). |

**Columnas agregadas en v4 a tablas existentes:**
- `users`: `reader_font_family`, `reader_line_height`, `avatar_url`, `banner_url`, `bio`.
- `mangala_profiles`: `collab_status` (insignia "Abierto a Dupla Creativa"), `avatar_url`, `banner_url`, `social_links` (JSON), `phone_verified_at`.
- `works`: formato `ONE_SHOT`, `publication_status` (`ONGOING \| COMPLETED \| HIATUS`), `content_warnings` (lista JSON).
- `chapters`: `fast_pass_until` — el estreno pasa a ser gratis en esa fecha (Fast-Pass).
- `glossary_terms`: `image_url`. `offline_encrypted_downloads`: `volume_id`.
- `commerce_orders`: `sales_channel`, `store_fee_usd` (15 % tiendas de apps / 3.5 % pasarela web), `refunded_at`.
- `tournament_enrollments`: `retention_rate`, `rating_avg`, `editorial_score`, `final_score` (puntaje 40/35/15/10).
- `tournament_votes_and_reviews`: `device_fingerprint`, `ip_address`, `views_at_vote`, `is_quarantined`, `quarantine_reason` (antifraude, migración `0005`).
- `platform_pricing_configs` (filas nuevas): `TOKEN_VALUE_USD=0.025`, `APP_STORE_FEE_PCT=15`, `WEB_GATEWAY_FEE_PCT=3.5`, `WEB_TOPUP_BONUS_PCT=10`, `MIN_PAYOUT_USD=25`, `VOTES_PER_MONTH=10`, `PASS_EXTRA_VOTES=3`, `FAST_PASS_DAYS=7`, `MANGALA_PRO_USD=4.99`.

### 5.1 Reglas que impone PostgreSQL (no solo el código)
- `users.birth_date` es **inmutable** y `is_over_16` se calcula solo (trigger `trg_users_guard`).
- `token_ledger`, `creator_earnings` y `security_audit_logs` son **solo de inserción** (triggers `trg_<tabla>_append_only`): para corregir, inserta un movimiento que compense.
- `CHECK` en rol y estado de la cuenta, estado KYC, tamaño de letra (14–24), clasificación de edad, formato, estado de publicación, estado editorial (`DRAFT | IN_REVIEW | PUBLISHED | REJECTED | SUSPENDED`), estrellas (0.5–5.0), plan/estado de suscripción, estantería, reportes (tipo, motivo, estado), torneos (liga, formato, estado), pedidos, retiros y *Smart Split* = 100 %.
- `UNIQUE`: un voto por lector + obra + torneo; un "me gusta" por reseña; una reacción por lista; una estantería por obra; seguir una vez; comprar un tomo una vez.

Para cambiar el esquema sigue la guía **"Cambiar la base de datos (migraciones)"** del [`README.md`](./README.md).

---

## 6. Catálogo Completo de Endpoints REST (FastAPI)

### 6.00 Público para la landing W1 — sin sesión ([`backend/app/routers/public_router.py`](./backend/app/routers/public_router.py))
- `GET /api/public/tournament/top?limit=5` — HU-01.2: Top por liga de las ediciones activas, ordenado por el puntaje oficial (40 % votos · 35 % retención · 15 % estrellas · 10 % editorial). Trae `server_time` y `ends_at` para la cuenta regresiva. Excluye obras no publicadas y descalificadas.
- `GET /api/public/presales` — Preventas abiertas (y las que ya van a imprenta) con copias en vivo y `progress_pct`.
- `GET /api/public/works/{id}/preview` — HU-01.2 DoD-3: primeras 3 páginas (o 3 párrafos de novela) del capítulo 1, con `app_deep_link` y `download_url`. Las obras `PLUS_16` responden `age_gate: true` sin contenido.
- `GET /api/public/mangalas/{id}` — `M9` (HU-02.2 / HU-32): perfil público del autor (sin teléfono, banco ni saldos), cifras que no puede editar (lecturas verificadas, calificación, torneos ganados), obras publicadas (con el candado `+16` si hay sesión) y su merch activo. Autor suspendido o inexistente → 404.
- Todas con `Cache-Control` público corto y sin datos privados del autor.
- Web: [`src/web/Landing.tsx`](./src/web/Landing.tsx) (W1). Los enlaces de tiendas se configuran con `VITE_APP_ANDROID_URL`, `VITE_APP_IOS_URL` y `VITE_APP_APK_URL` (variables de build en Cloudflare); sin ellas la landing dice que la App está en beta. `/studio/login` abre el acceso al Web Studio y `/?descargar=1` abre el modal de descarga (es lo que abre el QR).

### 6.0 Salud, Estado 3FN y Auto-Deploy ([`backend/app/main.py`](./backend/app/main.py))
- `GET /api/health` — Verifica el estado del servidor (sin credenciales ni datos de usuarios).
- `GET /api/database/schema-status` — Devuelve el conteo en vivo de filas en todas las tablas normalizadas de PostgreSQL 16.
- `POST /api/webhook/github` — Webhook de GitHub con firma HMAC obligatoria (`GITHUB_WEBHOOK_SECRET`); deja `.deploy/solicitud` para que el host haga el `git pull`.

### 6.1 Autenticación y Perfiles ([`backend/app/routers/auth_router.py`](./backend/app/routers/auth_router.py))
**Reglas de identidad (HU-01 a HU-04):**
- Registro: usuario de 3–30 caracteres (letras, números, `_`), correo válido, contraseña de 8+ con letras y números, edad mínima 13 años, país de Centroamérica y de 3 a 10 `#Tags` **del catálogo** (no se crean tags nuevos). Bono de bienvenida de 120 Plumas asentado en `token_ledger`.
- `birth_date` es inmutable (trigger) y define `is_over_16`: los menores de 16 no ven obras `PLUS_16`.
- Login: tras 5 intentos fallidos en 15 minutos la cuenta se bloquea temporalmente (`429`).
- Perfil Mangala: exige un teléfono verificado por OTP (1 teléfono = 1 cuenta), Declaración Jurada y solo guarda los últimos 4 dígitos de la cuenta. Nace con KYC `PENDING`; cambiar la cuenta de cobro de un perfil `VERIFIED` lo devuelve a `PENDING`.
- KYC (`SA5`, `HU-38`): el SuperAdmin solo puede aprobar (`VERIFIED`) si hay teléfono verificado con código, cuenta bancaria y Declaración Jurada. Al rechazar (`REJECTED`) escribe un motivo (`mangala_profiles.kyc_review_note`) que el autor ve en `W2P` y `W6`; si corrige su banco o su teléfono, vuelve a `PENDING`. Sin KYC `VERIFIED` no hay retiros y `SA1` no paga solicitudes.
- Auto-protección de `SA5`: nadie se suspende, se borra ni se cambia el rol a sí mismo, y las cuentas `SUPERADMIN` no se modifican desde la consola. Las cuentas se crean como `READER` o `SUPERADMIN` con contraseña escrita o generada (no hay contraseña por defecto) y fecha de nacimiento real; las Plumas de regalo (0–1000) quedan en `token_ledger` como `ADMIN_GRANT`. Las cuentas Mangala solo nacen por la activación de `W2`.
- OTP sin proveedor de SMS: `OTP_DELIVERY=demo` (por defecto) devuelve el código en `demo_code` para poder probar; `OTP_DELIVERY=log` solo lo escribe en el log del backend. En producción hay que conectar un proveedor de SMS / WhatsApp.

- `GET /api/auth/options` — Público: países (con prefijo telefónico), `#Tags` activos, categorías activas (`categories`, para `W4`), roles, estados de dupla y reglas de los formularios.
- `POST /api/auth/register` — Registro nativo con las validaciones de arriba. Devuelve JWT e `is_over_16`.
- `POST /api/auth/login` — Login nativo. Devuelve `landing_view: "SA1"` si es `SUPERADMIN` o `"W3"` si es `MANGALA` con perfil. Todos los endpoints con `get_current_user` exigen JWT (sin token → `401`); los de `/api/admin` exigen rol `SUPERADMIN` (`403`).
- `POST /api/auth/me/password` — `HU-03`: cambia la contraseña con sesión (`{current_password, new_password}`). Cierra las demás sesiones (los JWT llevan `iat` y se rechazan si son anteriores a `users.password_changed_at`) y devuelve un token nuevo. 5 intentos fallidos → `429`.
- `POST /api/auth/password/forgot` y `POST /api/auth/password/reset` — `HU-03`: código de 6 dígitos firmado con `JWT_SECRET` (no se guarda; deja de servir al cambiar la contraseña y vence en 15–30 min). La respuesta de *forgot* es la misma exista o no la cuenta y **nunca** trae el código: `PASSWORD_RESET_DELIVERY=log` lo escribe en el log del backend hasta que haya correo/SMS. Límites: 3 pedidos por hora; 5 códigos fallidos en 15 min o 10 en un día → `429`.
- Contraseña temporal (`SA5`): `users.must_change_password = true` → el login devuelve `must_change_password` y el resto de la API responde `403` (salvo `GET /api/auth/me` y `POST /api/auth/me/password`) hasta que la cambie.
- `GET /api/auth/me` — Devuelve el perfil normalizado completo (usuario, país, perfil Mangala, `#Tags`, Top 4 Pasaporte, medallas, bóveda AES-256 e historial de Plumas).
- `PATCH /api/auth/me` — Edita nombre, avatar, banner, bio y preferencias del lector (tema, letra, interlineado). Cualquier otro campo (`birth_date`, correo, saldo…) → `400`. Avatar y banner solo aceptan imágenes ya subidas a MangaLa (`/media/...`), no enlaces externos.
- `POST /api/auth/me/media` — Sube avatar o banner (`multipart`: `file`, `kind = avatar | banner`, `target = account | mangala`). JPG, PNG o WebP (5 MB / 8 MB); el servidor la limpia (sin EXIF), la reescala, la guarda como WebP con nombre aleatorio y borra la anterior.
- `POST /api/auth/phone/request-otp` — Envía un código de 6 dígitos (vence en 10 min; máximo 3 cada 10 min y 1 por minuto). El código se guarda como HMAC, nunca en claro.
- `POST /api/auth/phone/verify` — Confirma el código (5 intentos por código).
- `POST /api/auth/activate-mangala` — Crea el perfil Mangala (`409` si ya existe). Exige OTP verificado en las últimas 24 h y Declaración Jurada.
- `PATCH /api/auth/mangala-profile` — Edita solo campos editables (pseudónimo, nombre, rol, dupla, bio, avatar, banner, redes, cuenta de cobro y teléfono con OTP nuevo). Verificación, saldos y estadísticas → `400`.

### 6.2 Motor Financiero: Plumas, Suscripciones, Preventa, Merch y Retiros ([`backend/app/routers/payments_router.py`](./backend/app/routers/payments_router.py) + reglas en [`backend/app/finance.py`](./backend/app/finance.py))
**Reglas de dinero (no se rompen):**
- **El precio lo pone SIEMPRE el servidor.** El cliente solo dice QUÉ compra (`item_type` + id); nunca envía montos ni Plumas.
- **Comisiones en orden:** primero la tienda (15 % `APP_STORE`/`PLAY_STORE`) o la pasarela web (3.5 %), después el reparto sobre ese neto: capítulos y tomos 70/30, propinas y preventa 90/10, merch = regalía del autor (30 %). Con *Smart Split* el neto del autor se divide entre la dupla.
- **Recarga web:** +10 % de Plumas de bono (`WEB_TOPUP_BONUS_PCT`). En la app no hay bono.
- **Saldo del autor = `creator_earnings` (liberadas) − retiros (`PENDING_REVIEW`, `APPROVED`, `PAID`).** Nunca se escribe a mano; `mangala_profiles.available_earnings_usd` es solo una copia.
- **Pagos simulados:** no hay pasarela real; los pedidos se aprueban al instante (`simulated_payments: true`). Al conectar una pasarela, solo cambia `finance.py`.

**Endpoints:**
- `GET /api/payments/catalog` — Público: paquetes activos, planes, preventas abiertas y merch activo.
- `GET /api/payments/wallet` — `M10`: saldo, paquetes (Plumas en app y en web), planes, preventas abiertas (con descuento del Pase), movimientos y recibos.
- `POST /api/payments/checkout` — Compra de `TOKEN_PACK`, `SUBSCRIPTION` (`PASE_LECTOR` / `MANGALA_PRO`), `PRESALE` (queda en `HELD_ESCROW`), `MERCH` (descuenta inventario) o `DIGITAL_VOLUME`. Recibo `#ML-XXXXXX`.
- `GET /api/payments/orders/{order_id}` — Recibo digital (solo el dueño o un SuperAdmin).
- `POST /api/payments/subscriptions/{id}/cancel` — Cancela la renovación; los beneficios siguen hasta el fin del periodo.
- `POST /api/payments/chapters/{chapter_id}/unlock` — Desbloquea un estreno con Plumas (70 % al autor). Gratis: caps. 1–3, Fast-Pass vencido y el propio autor. Respeta el candado +16.
- `GET /api/payments/studio/finance` — `W6`: saldo real, pendiente por liberar, desglose por fuente, preventas, retiros y capítulos con Fast-Pass.
- `GET /api/payments/studio/tournament` — `W6` (`HU-08`): desglose del puntaje del torneo de cada obra del autor o de su dupla (votos frente al líder de su edición, retención, rating y evaluación editorial con sus pesos 40/35/15/10), puntaje oficial, posición en la liga y si llega al mínimo de lectores verificados.
- `POST /api/payments/studio/withdraw` — `W6`: retiro a la cuenta del perfil. Exige KYC `VERIFIED`, mínimo `MIN_PAYOUT_USD` ($25) y saldo suficiente.
- `PUT /api/payments/studio/chapters/{chapter_id}/fast-pass` — `W6`: activa el Fast-Pass en uno de los últimos 3 capítulos (obra en curso, publicado hace menos de `FAST_PASS_DAYS`) o lo libera antes de tiempo.

### 6.3 Catálogo Editorial y Subida WebP ([`backend/app/routers/works_router.py`](./backend/app/routers/works_router.py))
- `GET /api/works` — Lista obras filtradas por formato, `#Tag`, `moderation_status` (`PUBLISHED` por defecto) o *Joyas Ocultas* (`<300` lectores).
- `POST /api/works` — Crea nueva obra en 3FN (entra en `IN_REVIEW` para moderación en `SA2`). Formatos `MANGA`, `WEBTOON`, `NOVELA_LIGERA` y `ONE_SHOT`; la categoría sale de `GET /api/auth/options` (`categories`).
- `POST /api/works/{work_id}/chapters` — `W5A`/`W5B` (`HU-14/15/16`, matriz `HU-03.2`/`HU-03.3`): de 1 a 60 páginas por `media.py` (15 MB cada una, solo JPG/PNG/WebP, `.PDF` → `400`), WebP en 360, 720 y 1080 px (`chapter_pages.image_variants`), sello `SHA-256` y páginas en `chapter_pages`. `publish_mode` = `NOW` | `SCHEDULED` (`scheduled_at`, de 5 min a 90 días; queda con `published_at` futuro) | `DRAFT` (`moderation_status='DRAFT'`). `poll_question` + `poll_options` (2 a 4) crean la mini-encuesta (`chapter_polls`). Los lectores solo ven capítulos con `published_at <= ahora` (`released_chapters_clause`). Webtoon: tipo `strip` (máx. 1600 px de ancho, alto libre hasta 16383 px). Novela ligera: texto obligatorio. Número repetido → `409`; si una página falla no quedan archivos sueltos.
- `PUT /api/works/{work_id}/chapters/{chapter_id}/publication` — `{mode, scheduled_at}`: el autor publica ya, reprograma o vuelve a borrador un capítulo no publicado (uno publicado → `409`). `DELETE /api/works/{work_id}/chapters/{chapter_id}` borra un borrador o programado con sus páginas (en todos los tamaños) y su encuesta.
- `POST /api/works/{work_id}/chapters/{chapter_id}/poll/vote` — `{option_index}`: un voto por lector (`409` al repetir); los resultados (`counts`) se ven después de responder; el autor siempre los ve.
- Novela ligera: un capítulo necesita 800 palabras (`novel_word_count`, sin ilustraciones) para contar en el torneo: se exige al inscribir la obra y al votar.
- `POST /api/works/{work_id}/cover` — `W4` (`HU-12/13`): portada por `media.py` (tipo `cover`, 8 MB, 1200 px); borra la anterior y queda en la bitácora.
- `POST /api/works/{work_id}/illustrations` — `W5B` (`HU-16`): ilustración para una novela ligera; devuelve `url` y `markdown` para pegar en `novel_content_md`.
- `GET /api/works/{work_id}/comments` — `W5` (`HU-20`): comentarios recientes de los lectores en la obra (autor, co-autor o SuperAdmin) para reportarlos.
- `PUT /api/works/{work_id}/collab` — `W7` (`HU-26`): Modo Pausa Ética (*Hiatus*, con nota de regreso obligatoria) y contrato *Smart Split*. Con `partner_pen_name` (con o sin `@`, sin distinguir mayúsculas) crea el contrato o lo actualiza; solo `50/50` o `60/40`, el co-autor debe ser otro Mangala. `end_contract: true` lo termina. Las ganancias ya registradas no cambian.
- `POST /api/works/{work_id}/glossary`, `PUT` y `DELETE /api/works/{work_id}/glossary/{term_id}` — `W7` (`HU-26`): glosario sin spoilers (`term` ≤ 80, `definition` ≤ 600, `min_chapter_number` ≥ 1, sin términos repetidos → `409`, máx. 200 por obra). Solo autor o dupla.
- `PUT /api/works/{work_id}/reviews/{review_id}/feature` — `W3` (`HU-24`): `{featured}`; el autor o su dupla destacan hasta 3 reseñas visibles (`tournament_votes.featured_by_author_at`, migración `0006_resena_destacada`). M4 y M7 las muestran primero.
- `GET /api/works/{work_id}/tournaments` — `W4` (`HU-21`): torneos abiertos (antes de la congelación) con `enrolled`, `is_disqualified`, `can_enroll` y `reason` (por qué no se puede inscribir).

### 6.3b Lectura para la App Móvil ([`backend/app/routers/works_router.py`](./backend/app/routers/works_router.py) + reglas en [`backend/app/visibility.py`](./backend/app/visibility.py))
- `GET /api/works/{work_id}` — Ficha (M4): capítulos con `is_free` / `is_unlocked` / `token_cost`, preventa, merch, glosario sin spoilers, histograma de calificaciones y progreso del lector.
- `GET /api/works/{work_id}/chapters/{chapter_id}` — Contenido (M5A/M5B): páginas WebP o texto de novela. Caps. 1–3 gratis; estreno sin sesión → `401`, sin desbloquear → `402`.
- `GET /api/works/{work_id}/reviews` — Reseñas visibles con `has_spoilers` + histograma.
- `GET /api/works/{work_id}/chapters/{chapter_id}/comments?page_number=` — `M5A` (`HU-20`): comentarios visibles (sin los ocultos por SA2) y `counts_by_page`. Mismos candados que leer el capítulo (+16, `401`/`402` en estrenos).
- `POST /api/works/{work_id}/chapters/{chapter_id}/comments` — `{page_number, text, has_spoilers}`: 1–500 caracteres, página que existe en el capítulo (en novela, pantalla o párrafo 1–500), 20 comentarios cada 10 min (`429`). `DELETE .../comments/{id}`: el propio (el SuperAdmin cualquiera, con bitácora). Se reportan con `POST /api/reports` (`PAGE_COMMENT`).
- Candado +16 en catálogo, ficha, torneo y "seguir leyendo"; el autor siempre se devuelve con su **perfil público** (sin teléfono, banco ni saldos).

### 6.4 Lector Inmersivo, Telemetría y Torneo ([`backend/app/routers/reader_router.py`](./backend/app/routers/reader_router.py))
- `GET /api/reader/continue` — "Seguir leyendo" (M2): última obra/capítulo/página por obra (requiere JWT).
- `GET /api/reader/tournament?league=&format=` — Arena del torneo (M3): ediciones activas, fase del mes y ranking por puntaje oficial (`final_score`, 40/35/15/10; empates por votos). Con sesión incluye `user_vote_status` (cupo mensual: límite, usados, restantes).
- `POST /api/reader/telemetry` — Una fila por lector y capítulo: guarda progreso y certifica `proof_of_read_ok` (`>=75%` y `>=45s`). El primer capítulo certificado de un lector en una obra suma 1 a `works.verified_readers_count` (lecturas verificadas).
- `POST /api/reader/vote` — Registra voto verificado, reseña (con o sin *Spoiler-Blur*) y propina en Plumas. Cupo mensual (`VOTES_PER_MONTH` + `PASS_EXTRA_VOTES` en SA4), 1 voto por obra por edición activa, sin autovoto, guarda IP real (`X-Real-IP` que escribe el Worker), huella (`device_fingerprint`, máx. 200) y `views_at_vote` (lecturas verificadas). La insignia Cazatalentos se entrega al cierre (`app/torneo.py`). Antifraude (`HU-23`): 1 voto por obra al mes por dispositivo (otra cuenta en el mismo teléfono → `409`); quedan en cuarentena (`status: vote_quarantined`, con `quarantine_reason`, no suman hasta que SA3 los acepte) el 5.º voto a la misma obra desde una IP en 10 min y los de cuentas de menos de 24 h sin teléfono verificado. Cada voto que cuenta actualiza votos, lectores, rating promedio y puntaje de la inscripción.
- `GET /api/reader/retention/{work_id}` — `W3` (`HU-25`): embudo de retención página por página del último capítulo. Con 10 lectores o más se calcula con `reading_telemetry.max_page_reached` y marca caídas de 10 puntos (`source: telemetry`); con menos devuelve lo guardado en `chapter_pages` (`source: stored`), junto con `readers_count` y `min_readers_for_telemetry`. Solo autor, co-autor y SuperAdmin (a los demás, `404`).
- `POST /api/works/{work_id}/enroll` — `W4` (`HU-21`): el autor inscribe su obra publicada en un torneo `ACTIVE`/`SCHEDULED` antes de la congelación. Reglas de liga: Novatos = primera obra del autor o sus primeros 3 meses; Serializados = 2+ capítulos; una obra ganadora no vuelve a inscribirse.

### 6.5 Consola SuperAdmin ([`backend/app/routers/admin_router.py`](./backend/app/routers/admin_router.py))
- `GET /api/admin/dashboard` — `SA1`: cifras reales desde `commerce_orders` y `creator_earnings` (GMV, comisiones de tienda, ingreso neto de plataforma, *Balam Escrow*, Plumas en circulación y retiros pendientes primero).
- `POST /api/admin/payouts/{withdrawal_id}/review` — `SA1`: `PENDING_REVIEW` → `APPROVED` / `PAID` / `REJECTED`; `APPROVED` → `PAID` / `REJECTED`. `PAID` y `REJECTED` son finales; rechazar devuelve el monto al saldo del autor.
- `POST /api/admin/presales/{campaign_id}/settle` — Cierra una preventa: meta alcanzada → `IN_PRINTING`; sin meta al vencer el plazo → `REFUNDED` (reembolso del 100 % y ganancias compensadas). La tarea automática `preventas_vencidas` hace lo mismo sola cuando vence el plazo.
- `GET /api/admin/catalog` — Catálogo maestro por autor, categorías, `#Tags` y bitácora editorial para `SA2`.
- `PUT /api/admin/works/{work_id}/moderation` — Pone una obra en `"En Revisión"` (`IN_REVIEW`), la libera/publica (`PUBLISHED`) o edita su ficha en `SA2`. Valida estado, clasificación (sin `+18`), categoría activa y motivo obligatorio.
- `GET /api/admin/reports?status=OPEN|RESOLVED|ALL` — `SA2` (`HU-35`): cola de reportes con vista previa del contenido, quién reporta y cuántos reportes abiertos tiene.
- `POST /api/admin/reports/{id}/resolve` — `{decision: HIDE | KEEP, note}`. `HIDE` oculta la reseña o el comentario (`is_hidden_by_admin`), suspende la obra (con bitácora editorial) o vuelve privada la lista. Cierra todos los reportes abiertos del mismo contenido.
- `POST /api/admin/categories`, `POST /api/admin/tags`, `DELETE /api/admin/tags/{tag_id}` — Gestión de categorías y `#Tags` en `SA2`.
- `PUT /api/admin/tournaments/{id}/enrollments/{work_id}` — `SA3`: `{editorial_score (0–100), disqualified, reason}`. La evaluación editorial es el 10 % del puntaje oficial (40/35/15/10, `app/torneo.py`; se recalcula al guardar); una obra descalificada sale del top público y no puede ganar. No se permite con el torneo cerrado.
- `GET /api/admin/jobs`, `POST /api/admin/jobs/{nombre}/run` — Estado de las tareas automáticas (`backend/app/jobs.py`: `torneos_programados`, `preventas_vencidas`; `app/torneo.py`: `puntajes_torneo`) y ejecución manual.
- `GET /api/admin/tournaments`, `POST /api/admin/tournaments`, `POST /api/admin/tournaments/{id}/declare-winner` — Gestión de torneos y certificación de ganador en `SA3` (al certificar: Top 3 con `final_rank` e insignias "Cazatalentos Oficial de [Obra]", `app/torneo.py`). Crear valida fechas en orden (inicio < congelación < cierre, 7–62 días), liga, formato y umbrales *Proof-of-Read*; nace `SCHEDULED` o `ACTIVE`. Certificar exige obra inscrita, publicada, sin descalificar y con el mínimo de lectores verificados; antes de la fecha de cierre pide `force_early_close: true`. La preventa abre con 0 copias, el precio de `SA4` (`PRESALE_UNIT_USD`) y cierre a 30 días.
- `GET /api/admin/pricing`, `PUT /api/admin/pricing`, `PUT /api/admin/token-packages/{id}` — Configuración de precios por Plumas y comisiones en `SA4`. Valida: nada negativo, porcentajes 0–100, Plumas enteros ≥ 1, paquetes con precio > 0. Cambiar `EXCHANGE_RATE_HNL` actualiza también `countries` (HN).
- `GET /api/admin/users`, `POST /api/admin/users`, `PUT /api/admin/users/{id}/status` (`ACTIVE | SUSPENDED` + motivo), `DELETE /api/admin/users/{id}` — Gestión de usuarios y bitácora `security_audit_logs` en `SA5`, con auto-protección (ver las reglas de 6.1).
- `POST /api/admin/users/{id}/reset-password` — `SA5` (`HU-03`/`HU-38`): contraseña temporal que se muestra una sola vez; cierra las sesiones de la cuenta y la obliga a elegir la suya. Las cuentas `SUPERADMIN` y la propia están protegidas.
- `GET /api/admin/tournaments/{id}/quarantine` y `POST /api/admin/votes/{id}/quarantine` (`{decision: ACCEPT | REJECT, reason}`) — `SA3` (`HU-36`): votos en cuarentena con su motivo (`reason`) y contexto (IP, votos desde esa IP, huella, antigüedad de la cuenta). Aceptar suma el voto a la obra y a la inscripción; rechazar lo deja fuera y oculta su reseña. Con el torneo cerrado → `409`. Los votos en cuarentena no cuentan en el rating ni se ven en las reseñas.
- `GET /api/admin/kyc?status=PENDING|VERIFIED|REJECTED|ALL`, `POST /api/admin/users/{id}/kyc` (`{decision: VERIFIED | REJECTED, note}`) — Cola KYC de `SA5` (`HU-38`) con la lista de requisitos de cada perfil.

### 6.6 Reportes de la comunidad ([`backend/app/routers/reports_router.py`](./backend/app/routers/reports_router.py))
- `GET /api/reports/reasons` — Público: motivos (`SPOILER_SIN_MARCAR | ACOSO | PLAGIO | CONTENIDO_PROHIBIDO | OTRO`) y tipos de contenido.
- `POST /api/reports` — Cualquier cuenta activa (`M7`, `W5`): `{target_type: REVIEW | PAGE_COMMENT | WORK | CURATED_LIST, target_id, reason, details}`. No se reporta lo propio ni se repite un reporte abierto (`409`); máximo 20 por día (`429`); `OTRO` exige explicar.

---

## 7. Mapa de las 23 Vistas (`M1–M11`, `W1–W7`, `SA1–SA5`) y las 38 Historias de Usuario (`HU-01` a `HU-38`)

### A. Consola SuperAdmin Web (`SA1` a `SA5` — [`src/admin/SuperAdmin.tsx`](./src/admin/SuperAdmin.tsx))
- **`SA1` (`HU-34`):** Dashboard Financiero de Ingresos de Plataforma, Comisiones (`30%`/`10%`), Fideicomiso *Balam Escrow* con **todas** las preventas y su botón de cierre (imprenta o reembolso, [`src/admin/PresaleCampaigns.tsx`](./src/admin/PresaleCampaigns.tsx)) y Aprobación de Retiros Bancarios ACH. *(Vista inicial obligatoria al iniciar sesión como SuperAdmin).*
- **`SA2` (`HU-35`):** Cola de Reportes de la comunidad (ocultar o mantener, con motivo), Registro de Obras por Autor, Moderación Editorial (poner en `"En Revisión"` `IN_REVIEW` o `"Soltar y Publicar"` `PUBLISHED`), y Gestor de Categorías Oficiales y `#Tags`.
- **`SA3` (`HU-36`):** Creador de Concursos / Torneos Mensuales con Fechas de Inicio/Cierre, Congelación de Género (`-7 días`), Reglas *Proof-of-Read* y Certificación de Ganador para abrir Preventa Física.
- **`SA4` (`HU-37`):** Configuración en Vivo de Precios por Plumas (Capítulo `15 Plumas`, Tomo Digital `120 Plumas`, Propina `20 Plumas`), Paquetes de Recarga y Tasa de Cambio (`L 24.75 HNL`).
- **`SA5` (`HU-38`):** Cola KYC de Mangalas (aprobar con requisitos completos o rechazar con motivo), Seguridad de Usuarios (Crear lectores o SuperAdmins, Suspender, Reactivar o Borrar, con auto-protección) y Bitácora Inmutable `security_audit_logs`.

### B. Portal Web y Mangala Web Studio (`W1` a `W7` — [`src/web/StudioViews.tsx`](./src/web/StudioViews.tsx))
- **`W1` (`HU-10`):** Landing pública ([`src/web/Landing.tsx`](./src/web/Landing.tsx)): Top 5 por liga del Torneo en vivo con cuenta regresiva, preventas en Balam Escrow, vista previa de 3 páginas con candado y QR real de descarga de la App (oculto en celulares, donde se prioriza la tienda del sistema).
- **`W2` (`HU-03`, `HU-04`):** Login Unificado Web (`admin` → `SA1`, `prueba` → `W3` en [`src/admin/SuperAdmin.tsx`](./src/admin/SuperAdmin.tsx)) + Activación KYC de Creador Mangala y Declaración Jurada.
- **`W3` (`HU-24`, `HU-25`):** Analítica editorial: embudo de retención del último capítulo (telemetría real desde 10 lectores) con alerta de caída, y reseñas reales con promedio, *spoiler-blur*, reportar y hasta 3 destacadas ([`src/web/studio/ReviewsPanel.tsx`](./src/web/studio/ReviewsPanel.tsx)).
- **`W4` (`HU-12`, `HU-13`, `HU-21`):** "Mis obras" ([`src/web/studio/MyWorks.tsx`](./src/web/studio/MyWorks.tsx)): portada, nuevo capítulo e inscripción a torneos de las obras publicadas. Nueva ficha: formato (incluye one-shot), clasificación de edad (`+18` prohibido), categoría y `#Tags` reales, y portada que se sube al crear la obra.
- **`W5A`/`W5B` (`HU-14`, `HU-15`, `HU-16`, `HU-20`):** Subida de capítulo con bloqueo estricto de `.PDF`, conversión automática a `.webp`, sello `SHA-256` y simulador móvil; editor de novela ligera con formato e ilustraciones ([`src/web/studio/NovelEditor.tsx`](./src/web/studio/NovelEditor.tsx)); comentarios de los lectores con botón para reportarlos ([`src/web/studio/ReaderComments.tsx`](./src/web/studio/ReaderComments.tsx)).
- **`W6` (`HU-08`, `HU-09`):** Centro Financiero del Mangala (`70%` Plumas, `90%` Propinas/Preventa) y Solicitud de Retiro a Banco Local.
- **`W7` (`HU-26`):** Contratos *Smart Split* de dupla creativa (`50/50` o `60/40`, crear y terminar), glosario sin spoilers editable ([`src/web/studio/GlossaryEditor.tsx`](./src/web/studio/GlossaryEditor.tsx)) y Modo Pausa Ética (*Hiatus*).

### C. App Móvil Lector (`M1` a `M11` — React Native Expo + expo-router: una pantalla por archivo en [`mobile/src/screens/`](./mobile/src/screens/), rutas en [`mobile/app/`](./mobile/app/), colores en [`mobile/src/theme/palettes.ts`](./mobile/src/theme/palettes.ts) + Simulador Web en [`src/simulator/MobilePreviewSimulator.tsx`](./src/simulator/MobilePreviewSimulator.tsx))
- **`M1` (`HU-01`, `HU-02`):** Onboarding y Registro/Login Nativo con Candado de Edad (`+16`) y selección de `#Tags`.
- **`M2` (`HU-17`, `HU-18`):** Home Lector con Hero *Continúa Leyendo* (sincronizado con `reading_telemetry`), Carrusel *Boost 48h* y Top Torneo.
- **`M3` (`HU-21`):** Hub del Torneo Mensual con filtro por Liga (`Novatos` / `Serializados`) y barra de progreso *Proof-of-Read*.
- **`M4` (`HU-06`, `HU-07`, `HU-19`):** Ficha de Obra, Desbloqueo de Capítulo con `15 Plumas`, Reserva de Tomo Físico en *Balam Escrow* (`86/100`) y Tienda de Merch Oficial.
- **`M5A` (`HU-20`, `HU-22`, `HU-30`):** Lector Inmersivo Adaptativo (Manga RTL / Webtoon Vertical / Novela Ligera con temas OLED/Sepia/Papel), Glosario Emergente sin Spoilers y Recorte Viral *Panel Clip* 9:16 con QR.
- **`M6` (`HU-23`):** Modal de Votación Verificada (*Proof-of-Read*), Calificación `0.5–5.0 ★`, Reseña con *Spoiler-Blur* y Propina en Plumas.
- **`M7` (`HU-27`, `HU-28`, `HU-29`):** Comunidad, Buscador por `#Tags`, Filtro de *Joyas Ocultas* (`<300` lecturas), Velo Anti-Spoilers y Listas Curadas.
- **`M8` (`HU-31`):** Pasaporte Lector (Póster de 4 Obras Favoritas estilo *Letterboxd*, Histograma de Calificaciones y Medallas). Hoy lee insignias y Top 4 de `GET /api/auth/me`.
- **`M9` (`HU-32`):** Perfil Público del Mangala, Insignia *"Abierto a Dupla Creativa"* y Catálogo + Merch del Autor.
- **`M10` (`HU-05`, `HU-11`):** Billetera de Plumas, Checkout Regional en `USD / HNL` (Tarjeta o Tigo Money / Kash), Suscripción *MangaLa Pass* y Recibo Digital `#ML-84920`.
- **`M11` (`HU-33`):** Biblioteca Offline Cifrada (`AES-256` + `FLAG_SECURE`) y Compra de Tomos Digitales Compilados (`120 Plumas`).

---

## 8. Guía Paso a Paso para Cuando un Compañero Trabaje una HU con IA

0. **Revisa el avance:** [`docs/ESTADO_DEL_PROYECTO.md`](./docs/ESTADO_DEL_PROYECTO.md) dice qué ya funciona y qué falta en tu HU, y cómo probarla. Al terminar, actualiza su fila en el mismo Pull Request.
1. **Antes de codificar:** Pídele a tu IA: *"Lee `AI_CONTEXT.md` y desarrolla la `HU-XX` respetando el esquema 3FN en `backend/app/models.py` y la paleta del manual de marca en `src/index.css`"*.
2. **Si trabajas en Backend (`backend/app/routers/*.py`):**
   - Lee primero [`backend/README.md`](./backend/README.md): dueños de cada archivo, plantilla de endpoint y reglas de la casa (errores con `validation.py`, imágenes con `media.py`, tareas periódicas con `jobs.py`, dinero solo con `finance.py`, pruebas con `tests/apoyo.py`).
   - Usa siempre `Session = Depends(get_session)` de SQLModel.
   - Si agregas o cambias una tabla o columna en `backend/app/models.py`, genera una **migración de Alembic** (`docker compose exec backend alembic revision --autogenerate --rev-id 000N -m "..."`), revísala y haz commit de los dos archivos. El Raspberry Pi la aplica solo al arrancar tras el merge. Guía completa: README → "Cambiar la base de datos (migraciones)". **Nunca** edites una migración que ya está en `main`.
3. **Si trabajas en Frontend Web (`src/App.tsx` o `src/admin/SuperAdmin.tsx`) o App Móvil (Expo):**
   - Web: llama a rutas relativas `/api/...` con `apiRequest` de `src/api/client.ts` (mismo dominio del Worker). Móvil: usa las funciones de `mobile/src/api/client.ts`, que apuntan a `https://mangala.miguelhg09.workers.dev` (o a `EXPO_PUBLIC_API_URL`).
   - Usa únicamente los componentes compartidos de `src/components/ui.tsx` (`Icon`, `Balam`, `Logo`, `Cover`, `Badge`, `Button`, `Toast`).
4. **Al terminar tu HU:**
   - Trabaja en una rama (`feat/hu-XX-...`), haz commit y abre un Pull Request hacia `main`.
   - **Pruebas obligatorias:** GitHub Actions corre `backend/tests/run_all.sh` (PostgreSQL 16 + `alembic check`), `tsc` + build de la web y `tsc` del móvil. No fusiones con ❌. Si agregas una regla o ruta nueva en el backend, agrega sus comprobaciones en `backend/tests/` (una suite `prueba_*.py` por tema, con `check(condición, "mensaje en español")`).
   - Al fusionar en `main`, Cloudflare Workers actualizará la web y el Raspberry Pi publicará el backend solo. Si el backend nuevo no arranca, el Pi vuelve a la versión anterior y marca el commit con ❌ `deploy/raspberry-pi` en GitHub. `/api/health` → `deploy` muestra qué commit está en línea.
   - Nadie del equipo necesita entrar al Raspberry Pi para publicar.
