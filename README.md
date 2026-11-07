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

