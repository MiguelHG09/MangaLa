# MangaLa — *«El manga que nace aquí. De la pantalla al papel.»*

> **Plataforma centroamericana de lectura, publicación, torneo mensual con *Proof-of-Read*, monetización por Tokens y pre-orden editorial física para Manga / Cómic, Webtoon Vertical y Novela Ligera.**

[![Frontend Cloudflare Worker](https://img.shields.io/badge/Frontend-mangala.miguelhg09.workers.dev-E05A2B?style=flat-square)](https://mangala.miguelhg09.workers.dev)
[![Stack Frontend](https://img.shields.io/badge/React_19-TypeScript_%2B_Vite-7BD3B2?style=flat-square)](#)
[![Stack Backend](https://img.shields.io/badge/Backend-FastAPI_%2B_PostgreSQL_16-13332A?style=flat-square)](#)
[![Infraestructura](https://img.shields.io/badge/Self--Hosted-Raspberry_Pi_8GB_%2B_Docker-E5A93B?style=flat-square)](#)

---

## 1. Descripción General del Proyecto

**MangaLa** conecta a creadores independientes centroamericanos (**Mangalas**) con lectores a través de dos entornos integrados y libres de publicidad intrusiva:

1. **App Móvil Lector (`M1–M11` — Viewport `390 × 844 px`):**
   * **Onboarding y Seguridad Nativa (`M1`):** Registro e inicio de sesión nativo con correo y contraseña (**cero OAuth2**) y fecha de nacimiento inmutable para control de mayoría de edad (`+16`).
   * **Catálogo Multi-Formato y `#Tags` (`M2`, `M7`):** Exploración de **Manga / Cómic**, **Webtoon Vertical** y **Novela Ligera** mediante etiquetas personalizadas (`#MitologíaMaya`, `#Nahual`, `#CyberpunkCA`), carrusel *Boost 48h* y sección *Joyas Ocultas (`< 300` lecturas)*.
   * **Monetización por `Tokens` y Pasarela de Pago Priorizada (`M4`, `M10`, `M11`):** Capítulos iniciales gratuitos (Cap. 1–3) y desbloqueo de capítulos de estreno por **`15 Tokens`**, permitiendo al lector votar en el Torneo Mensual basándose en su lectura real. Incluye compra de paquetes de Tokens, **MangaLa Pass (`$2.99/mes`)**, **Merch Oficial** y **Pre-orden del Tomo Físico del Ganador (`$12.00` / meta `100 copias` en *Balam Escrow*)** con métodos locales (`Tarjeta Débito/Crédito` y `Tigo Money / Kash HN`).
   * **Lector Inmersivo (`M5A`) y Torneo *Proof-of-Read* (`M3`, `M6`):** Lector sin publicidad con soporte WebP paginado/vertical y modo Novela Ligera (`OLED / Sepia / Papel`), glosario interactivo sin spoilers, generador de *Panel Clip QR* (`9:16`) y candado antifraude ***Proof-of-Read*** ($\ge 75\%$ de recorrido + $\ge 45\text{s}$ de lectura activa) antes de habilitar el voto verificado y propinas (`20 Tokens`).
   * **Pasaporte Lector (`M8`), Perfil Público de Autor (`M9`) y Biblioteca Cifrada Offline (`M11`).**

2. **Mangala Web Studio (`W1–W7` — Viewport `1440 × 900 px`):**
   * **Landing Pública de Conversión (`W1`) y Activación de Perfil Mangala (`W2`)** con verificación SMS (`1 teléfono = 1 cuenta`), cuenta bancaria local y Declaración Jurada de Obra 100% Original.
   * **Creación de Ficha de Obra (`W4`) y Subida de Capítulos sin PDF (`W5A`):** Bloqueo automático de archivos `.pdf`, conversión automática de imágenes a `.webp` optimizado, simulador móvil en vivo y certificado criptográfico **`SHA-256`**.
   * **Analíticas de Retención Página por Página (`W3`), Centro Financiero (`W6`) y Duplas Creativas *Smart Split* (`W7`).**

---

## 2. Arquitectura del Sistema

```text
MangaLa/
├── src/                        # Frontend React 19 + TypeScript (18 vistas M1-M11 y W1-W7)
│   ├── App.tsx                 # Ruteo y vistas interactivas Móvil + Web Studio
│   ├── index.css               # Sistema de diseño "Jade Ancestral Inmersivo"
│   └── api/client.ts           # Cliente HTTP hacia FastAPI (JWT nativo)
├── backend/                    # API RESTful en Python 3.12 + FastAPI + SQLModel
│   ├── app/
│   │   ├── main.py             # Servidor FastAPI, CORS y montaje de imágenes /media
│   │   ├── database.py         # Conexión PostgreSQL 16 y datos semilla iniciales
│   │   ├── models.py           # Esquema relacional (Users, Works, Chapters, Tokens, Escrow)
│   │   ├── auth.py             # Autenticación nativa bcrypt + JWT (Sin OAuth2) y +16
│   │   └── routers/            # Endpoints modulares (auth, payments, works, reader)
│   ├── Dockerfile              # Imagen multi-arquitectura (ARM64 RPi 8GB / AMD64 PC)
│   └── requirements.txt        # Dependencias de Python
├── scripts/
│   ├── setup-rpi.sh            # Instalación única en el Raspberry Pi 8GB
│   └── autodeploy-rpi.sh       # Auto-actualización del contenedor Backend al hacer git push
├── docker-compose.yml          # PostgreSQL 16 + FastAPI Backend + Adminer (Visor BD)
└── wrangler.jsonc              # Despliegue automático en https://mangala.miguelhg09.workers.dev
```

---

## 3. Guía Rápida para el Equipo (Trabajar desde Antigravity IDE / VS Code)

Ningún integrante necesita conectarse a la Raspberry Pi para programar. Todo se desarrolla localmente en **Antigravity IDE** o **VS Code** y se despliega automáticamente al hacer `git push`:

### 3.1 Clonar y levantar el Frontend
```bash
git clone https://github.com/MiguelHG09/MangaLa.git
cd MangaLa
pnpm install
pnpm run dev
```
* Abre `http://localhost:5173` en tu navegador.

### 3.2 Levantar el Backend (`FastAPI`) + Base de Datos (`PostgreSQL`) con Docker
```bash
docker compose up -d --build
```
* **Documentación interactiva de la API (Swagger UI):** `http://localhost:8000/docs`
* **Visor visual de tablas PostgreSQL (Adminer):** `http://localhost:8080`
  * **Sistema:** `PostgreSQL` | **Servidor:** `db` | **Usuario:** `mangala_user` | **Contraseña:** `mangala_secret_2026` | **Base de datos:** `mangala_db`

---

## 4. División de Módulos del Equipo (4 Integrantes)

1. **Integrante 1 — Infraestructura, Catálogo Editorial y Subida WebP (`works_router.py` | `W1, W4, W5A, W7`):** Creación de obras, `#Tags`, conversión a `.webp`, rechazo de `.pdf`, sello `SHA-256`, glosario y *Smart Split*.
2. **Integrante 2 — Autenticación Nativa y Perfiles (`auth_router.py` | `M1, W2, M8, M9`):** Registro/login nativo (`bcrypt` + `JWT`, cero OAuth2), validación inmutable `+16` y perfil público del Mangala.
3. **Integrante 3 — Motor Financiero Priorizado: Tokens, Pre-orden y Merch (`payments_router.py` | `M10, M4, M11, W6`):** Compra de paquetes de Tokens, desbloqueo de capítulos (`15 Tokens`), Pre-orden `100 copias` en *Balam Escrow*, Merch Oficial y retiros bancarios.
4. **Integrante 4 — Lector Inmersivo, Torneo *Proof-of-Read* y Comunidad (`reader_router.py` | `M2, M3, M5A, M6, M7, W3`):** Telemetría de lectura ($\ge 75\%$ y $\ge 45\text{s}$), voto verificado, embudo de retención por página y comunidad con *Spoiler-Blur*.
