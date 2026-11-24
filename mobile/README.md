# Frontend Móvil (`mobile/`) — App Lector MangaLa en React Native (Expo)

Esta carpeta contiene exclusivamente el **Frontend Móvil Lector (`M1` a `M11`)** en **React Native + Expo**, separado del Frontend Web (`src/web/` y `src/admin/`).

Se conecta al mismo Backend FastAPI + PostgreSQL 16 (`33 Tablas en 3FN`) que corre en el Raspberry Pi, a través del Worker de Cloudflare: `https://mangala.miguelhg09.workers.dev/api` (funciona desde cualquier red).

---

## Estructura de `mobile/`

```text
mobile/
├── App.tsx                         # Navegador principal Expo (Bottom Tabs + 11 pantallas M1-M11)
├── app.json                        # Configuración oficial de Expo (iOS / Android)
├── package.json                    # Dependencias de React Native + Expo SDK 54
├── tsconfig.json                   # Configuración TypeScript para React Native
└── src/
    ├── api/
    │   └── mangalaClient.ts        # Cliente HTTP hacia FastAPI (RPi) para Login, Obras y Proof-of-Read
    ├── screens/
    │   └── ReaderScreens.tsx       # Las 11 pantallas nativas del Lector (M1 a M11)
    └── theme/
        └── jadeAncestral.ts        # Paleta de colores Jade Ancestral Inmersivo + Temas OLED/Sepia/Papel
```

---

## Cómo Ejecutar la App Móvil en tu Celular con Expo Go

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
3. Inicia sesión con la cuenta semilla `prueba` (o `prueba@mangala.lat`); la contraseña te la comparte el equipo en privado (`SEED_DEMO_PASSWORD`).

> `start:tunel` usa ngrok a través de Expo: la primera vez la CLI pedirá instalar `@expo/ngrok`. Para probar contra tu backend local, crea `mobile/.env` con `EXPO_PUBLIC_API_URL=http://<IP-de-tu-laptop>:8090`.
