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
│   ├── (tabs)/_layout.tsx            # Pestañas: Inicio, Torneo, Comunidad, Tokens, Pasaporte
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
| **M2** Inicio | Real: "Seguir leyendo" (`/api/reader/continue`) y obras publicadas. |
| **M3** Torneo | Real: ranking por liga (`/api/reader/tournament`). |
| **M4** Ficha de obra | Real: capítulos, desbloqueo con Tokens, calificaciones y preventa (`/api/works/{id}`). |
| **M7** Comunidad | Joyas ocultas reales; #Tags, reseñas y listas: pendiente. |
| **M8** Pasaporte | Real: cuenta, cerrar sesión, cambiar contraseña, insignias y Top 4 (`/api/auth/me`). Elegir el Top 4, estanterías y avatar: pendiente. |
| **M10** Billetera | Real: paquetes de Tokens, Pase MangaLa, preventas y recibos (pago simulado). |
| **M5, M6, M9, M11** | Contenido de demostración del prototipo; se conectan en la siguiente fase (ver comentarios `FASE` en cada archivo). |

## Cambiar la paleta de colores

Toda la app toma sus colores de `src/theme/palettes.ts`. Para probar la propuesta **crema** (fondo crema, café espresso y ámbar, con el logo de Balam):

```ts
export const ACTIVE_PALETTE: PaletteName = "crema";
```

Y en `app.json` cambia `"userInterfaceStyle": "light"` y `"backgroundColor": "#F7EBDB"`.
