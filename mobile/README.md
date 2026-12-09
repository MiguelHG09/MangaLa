# Frontend Móvil (`mobile/`) — App Lector MangaLa en React Native (Expo SDK 54)

App Lector (`M1` a `M11`) en **React Native + Expo SDK 54 + expo-router**, separada del Frontend Web (`src/web/` y `src/admin/`).
Se conecta al backend FastAPI + PostgreSQL 16 del Raspberry Pi a través del Worker de Cloudflare:
`https://mangala.miguelhg09.workers.dev/api` (funciona desde cualquier red).

> Qué pantallas ya funcionan, qué falta y qué endpoints existen para conectar cada una: [`docs/ESTADO_DEL_PROYECTO.md`](../docs/ESTADO_DEL_PROYECTO.md) (secciones 3.3 y 4.3).

---

## Cómo ejecutarla en tu celular con Expo Go

```bash
cd mobile
npm install
npm run start:tunel     # funciona aunque tu laptop y tu celular estén en redes distintas (universidad)
# o: npx expo start     # más rápido si laptop y celular están en la misma Wi-Fi
```

1. Instala **Expo Go para SDK 54**:
   - **iPhone:** Expo Go desde la App Store (la versión de la tienda es la de SDK 54).
   - **Android:** descarga Expo Go **SDK 54** desde [expo.dev/go](https://expo.dev/go) (la de Google Play puede ser de un SDK más nuevo y no abrir el proyecto).
2. Escanea el código QR que aparece en la terminal.
3. Inicia sesión con una cuenta del equipo (por ejemplo `prueba`); la contraseña te la comparten en privado (`SEED_DEMO_PASSWORD`).

> `start:tunel` usa ngrok a través de Expo: la primera vez la CLI pedirá instalar `@expo/ngrok`. Para probar contra tu backend local: el backend local solo escucha en `127.0.0.1` (por seguridad), así que el celular **no** lo ve por Wi-Fi. Con Android por USB: `adb reverse tcp:8090 tcp:8090` y en `mobile/.env` pon `EXPO_PUBLIC_API_URL=http://localhost:8090`. Si no, usa el servidor compartido (lo normal: no hay que configurar nada).

---

## Estructura

```text
mobile/
├── app/                              # Rutas (expo-router): cada archivo es una pantalla
│   ├── _layout.tsx                   # Sesión + Stack; sin sesión solo existe /login
│   ├── login.tsx                     # M1
│   ├── (tabs)/_layout.tsx            # Pestañas: Inicio, Torneo, Comunidad, Plumas, Pasaporte
│   ├── (tabs)/index.tsx              # M2
│   ├── (tabs)/tournament.tsx         # M3
│   ├── (tabs)/community.tsx          # M7
│   ├── (tabs)/wallet.tsx             # M10
│   ├── (tabs)/passport.tsx           # M8
│   ├── work/[id].tsx                 # M4
│   ├── reader/[workId]/[chapterId].tsx  # M5A / M5B
│   ├── vote.tsx                      # M6
│   ├── author/[id].tsx               # M9
│   └── vault.tsx                     # M11
├── src/
│   ├── screens/M1LoginScreen.tsx … M11OfflineVaultScreen.tsx   # Una pantalla por archivo (aquí se programa cada HU)
│   ├── api/client.ts                 # Cliente HTTP (JWT, errores en español, todas las rutas del backend)
│   ├── api/types.ts                  # Tipos de las respuestas del backend
│   ├── api/device.ts                 # Huella del teléfono para el antifraude del voto (HU-23)
│   ├── session/SessionProvider.tsx   # Sesión segura (expo-secure-store) y useSession()
│   ├── theme/palettes.ts             # Paletas "jade" (actual) y "crema" (propuesta) — cambiar ACTIVE_PALETTE
│   ├── theme/styles.ts               # Estilos compartidos (ui.card, ui.h1, ui.btnPrimary…)
│   └── components/                   # BrandLogo, TokenPill, LoadingView/ErrorView, useAsync
├── assets/icon.png, adaptive-icon.png  # Ícono de la App (cara de Balam)
└── assets/brand/balam-mark.png      # Logo junto al nombre (scripts/generar_marca.py)
```

## Estado de las pantallas

| Pantalla | Estado |
| :--- | :--- |
| **M1** Login y registro | Real: JWT guardado en el teléfono; registro con fecha de nacimiento (+16), país y 3 #Tags (HU-01/02); "¿Olvidaste tu contraseña?" con código y cambio obligatorio si entra con una contraseña temporal (HU-03). |
| **M2** Inicio | Real: buscador y etiquetas, "Seguir leyendo" (`/api/reader/continue`), "Nuevos talentos · 48 h", top del torneo y obras publicadas (HU-17/18). |
| **M3** Torneo | Real: ranking por liga y votos que te quedan este mes (`/api/reader/tournament`, HU-21). |
| **M4** Ficha de obra | Real: capítulos, desbloqueo con Plumas, calificaciones, preventa y tienda oficial con compra simulada (`/api/works/{id}`, HU-19). |
| **M5** Lector | Real: capítulo real; manga en Vertical o Página a página (oriental u occidental), zoom de pellizco y doble toque, precarga de las 2 páginas siguientes y página guardada en el teléfono; novela con ilustraciones a pantalla completa y glosario al tocar un término; lectura verificada (75 % y 45 s), comentarios por página, encuesta del autor al final del capítulo (HU-03.2) y ajustes guardados en la cuenta (HU-06.1/06.2, HU-20/22). Las páginas llegan en 360, 720 o 1080 px según la pantalla. |
| **M6** Voto | Real: estrellas con medias, reseña con spoiler, propina y avisos del servidor, incluido el voto en revisión (`castVerifiedVote`, HU-23). |
| **M7** Comunidad | Joyas ocultas y reseñas reales con spoiler tapado; buscador por #Tags y listas: pendiente. |
| **M8** Pasaporte | Real: cuenta, cerrar sesión, cambiar contraseña, insignias y Top 4 (`/api/auth/me`). Elegir el Top 4, estanterías y avatar: pendiente. |
| **M10** Billetera | Real: paquetes de Plumas, Pase MangaLa, preventas y recibos (pago simulado). |
| **M9** Perfil del autor | Real: biografía, redes, cifras, obras y tienda (`GET /api/public/mangalas/{id}`, HU-02.2/HU-32). Botón seguir: pendiente. |
| **M11** | Contenido de demostración del prototipo; se conecta en la siguiente fase (ver comentarios `FASE` en el archivo). |

## Cambiar la paleta de colores

Toda la app toma sus colores de `src/theme/palettes.ts`. La activa es **crema**, con los valores del manual de marca
v2.1 (Papel `#FBF4E8`, Crema `#F5E5CB`, Cacao `#2C1D16` y Ámbar `#E59E36` para una sola acción principal por pantalla).
Las fuentes del manual (RocknRoll One para títulos y Zen Maru Gothic para el resto) están en `assets/fonts` y se
cargan en `app/_layout.tsx`. Para volver a la paleta verde:

```ts
export const ACTIVE_PALETTE: PaletteName = "jade";
```

Y en `app.json` cambia `"userInterfaceStyle": "dark"` y el `"backgroundColor"` al fondo de jade.
