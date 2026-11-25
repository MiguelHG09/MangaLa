# Frontend Web (`src/`) — Mangala Web Studio (`W1–W7`) & Consola SuperAdmin (`SA1–SA5`)

Esta carpeta contiene el **Frontend Web** desplegado automáticamente en **Cloudflare Workers** ([`https://mangala.miguelhg09.workers.dev`](https://mangala.miguelhg09.workers.dev)).

> **¿Buscas el Frontend Móvil Lector (`M1–M11`)?**
> La aplicación móvil nativa en **React Native + Expo** para iOS y Android vive en la carpeta raíz **[`/mobile`](../mobile/README.md)**.

---

## Organización Modular de `src/`

| Subcarpeta / Archivo | Vistas | Responsabilidad |
| :--- | :---: | :--- |
| **[`src/web/StudioViews.tsx`](./web/StudioViews.tsx)** | `W1`, `W3`, `W4`, `W5A`, `W6`, `W7` | **Mangala Web Studio (Autores):** Landing comercial (`W1`), analítica de retención pág. 01–18 (`W3`), creación de ficha y `#Tags` (`W4`), subida de capítulos WebP sin PDF + sello SHA-256 (`W5A`), finanzas y retiros ACH (`W6`), contratos *Smart Split* y glosario (`W7`). |
| **[`src/admin/SuperAdmin.tsx`](./admin/SuperAdmin.tsx)** | `W2`, `SA1` a `SA5` | **Consola Central SuperAdmin & Login Web:** Login unificado (`W2`), Dashboard de Ingresos y *Balam Escrow* (`SA1`), Moderación de Obras por Autor (`"En Revisión"` / `"Publicar"`), `#Tags` y Categorías (`SA2`), Creador de Concursos/Torneos (`SA3`), Precios de `Tokens` (`SA4`) y Seguridad/Usuarios (`SA5`). |
| **[`src/admin/ReportsQueue.tsx`](./admin/ReportsQueue.tsx)** | `SA2` | **Cola de reportes de la comunidad (`HU-35`):** vista previa del contenido reportado y decisión Ocultar / Mantener con motivo. |
| **[`src/admin/KycQueue.tsx`](./admin/KycQueue.tsx)** | `SA5` | **Cola KYC de Mangalas (`HU-38`):** requisitos de cada perfil (teléfono con código, banco, declaración jurada) y decisión Aprobar / Rechazar con motivo. |
| **[`src/admin/adminApi.ts`](./admin/adminApi.ts)** | `SA1` a `SA5` | Llamadas a `/api/admin/*` y traducción de las respuestas a las filas de cada tabla. |
| **[`src/simulator/MobilePreviewSimulator.tsx`](./simulator/MobilePreviewSimulator.tsx)** | Modal de Previsualización | Simulador embebido que se abre **únicamente** cuando el autor en `W5A` o `W7` pulsa *"Ver en App Móvil"* para revisar cómo lucirá su obra antes de publicar. |
| **[`src/components/ui.tsx`](./components/ui.tsx)** | Compartido Web | Componentes base del sistema de diseño *Jade Ancestral Inmersivo* (`Icon`, `Balam`, `Logo`, `Cover`, `Badge`, `Button`, `Toast`). |
| **[`src/App.tsx`](./App.tsx)** | Enrutador Web | Punto de entrada que conecta `W1–W7`, `SA1–SA5` y el modal del simulador. |
