# Frontend Móvil (`mobile/`) — App Lector MangaLa en React Native (Expo SDK 54)

App Lector (`M1` a `M11`) en **React Native + Expo SDK 54 + expo-router**, separada del Frontend Web (`src/web/` y `src/admin/`).
Se conecta al backend FastAPI + PostgreSQL 16 del Raspberry Pi a través del Worker de Cloudflare:
`https://mangala.miguelhg09.workers.dev/api` (funciona desde cualquier red).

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

> `start:tunel` usa ngrok a través de Expo: la primera vez la CLI pedirá instalar `@expo/ngrok`. Para probar contra tu backend local, crea `mobile/.env` con `EXPO_PUBLIC_API_URL=http://<IP-de-tu-laptop>:8090`.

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
├── app.config.js                     # Lee app.json y pasa a modo claro si EXPO_PUBLIC_PALETA=crema
├── src/
│   ├── screens/M1LoginScreen.tsx … M11OfflineVaultScreen.tsx   # Una pantalla por archivo (aquí se programa cada HU)
│   ├── api/client.ts                 # Cliente HTTP (JWT, errores en español, todas las rutas del backend)
│   ├── api/types.ts                  # Tipos de las respuestas del backend
│   ├── session/SessionProvider.tsx   # Sesión segura (expo-secure-store) y useSession()
│   ├── theme/palettes.ts             # Paletas "jade" (actual) y "crema" (propuesta) — se elige con EXPO_PUBLIC_PALETA
│   ├── theme/styles.ts               # Estilos compartidos (ui.card, ui.h1, ui.btnPrimary…)
│   └── components/                   # BrandLogo, TokenPill, LoadingView/ErrorView, useAsync
└── assets/brand/                     # Logo de Balam en crema (paleta "crema")
```

## Estado de las pantallas

| Pantalla | Estado |
| :--- | :--- |
| **M1** Login y registro | Real: JWT guardado en el teléfono; registro con edad mínima y 3 #Tags (`/register`). |
| **M2** Inicio | Real: "Seguir leyendo" (`/api/reader/continue`) y obras publicadas. |
| **M3** Torneo | Real: ranking por liga (`/api/reader/tournament`). |
| **M4** Ficha de obra | Real: capítulos, desbloqueo con Tokens, calificaciones y preventa (`/api/works/{id}`). |
| **M7** Comunidad | Joyas ocultas reales; #Tags, reseñas y listas: pendiente. |
| **M8** Pasaporte | Cuenta real y cerrar sesión; Top 4 y medallas: pendiente. |
| **M10** Tokens | Real: saldo, paquetes, suscripciones y compras simuladas (`/api/payments/wallet` y `/checkout`). |
| **M5, M6, M9, M11** | Contenido de demostración del prototipo; se conectan en la siguiente fase (ver comentarios `FASE` en cada archivo). |

## Probar la paleta crema

Toda la app toma sus colores de `src/theme/palettes.ts`. Hay dos paletas:

- **jade** (predeterminada): Jade Ancestral, fondo oscuro, la del manual de marca y los mockups.
- **crema** (propuesta de Sofía): fondo crema, café espresso y ámbar, con el logo de Balam.

Se elige **sin tocar código**, con la variable `EXPO_PUBLIC_PALETA` al arrancar Expo:

```powershell
# Windows (PowerShell), dentro de mobile/
$env:EXPO_PUBLIC_PALETA = "crema"
npx expo start -c          # -c borra la caché para que tome la paleta nueva
```

```bash
# macOS / Linux
EXPO_PUBLIC_PALETA=crema npx expo start -c
```

Para volver a jade: cierra esa terminal (o `Remove-Item Env:EXPO_PUBLIC_PALETA` en PowerShell) y arranca de nuevo con `npx expo start -c`.

Si prefieres dejarla fija en tu computadora, crea `mobile/.env.local` con la línea `EXPO_PUBLIC_PALETA=crema` (Git lo ignora, no se sube). `app.config.js` lee la misma variable y pone la barra de estado, el fondo y las alertas en modo claro.

Mientras no se apruebe el cambio de manual de marca, `main` sigue en **jade**: nadie ve crema si no la pide.
