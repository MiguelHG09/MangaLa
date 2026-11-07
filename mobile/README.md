# Frontend Móvil (`mobile/`) — App Lector MangaLa en React Native (Expo)

Esta carpeta contiene exclusivamente el **Frontend Móvil Lector (`M1` a `M11`)** en **React Native + Expo**, separado del Frontend Web (`src/web/` y `src/admin/`).

Se conecta directamente al mismo Backend FastAPI + PostgreSQL 16 (`33 Tablas en 3FN`) que corre en el Raspberry Pi (`https://minolta-casinos-could-activated.trycloudflare.com`).

---

## Estructura de `mobile/`

```text
mobile/
├── App.tsx                         # Navegador principal Expo (Bottom Tabs + 11 pantallas M1-M11)
├── app.json                        # Configuración oficial de Expo (iOS / Android)
├── package.json                    # Dependencias de React Native + Expo SDK 52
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
npx expo start
```

1. Instala la app **Expo Go** en tu teléfono iOS o Android.
2. Escanea el código QR que aparece en la terminal.
3. Inicia sesión con la cuenta semilla pre-cargada en PostgreSQL 16:
   - **Usuario:** `prueba` (o `prueba@mangala.lat`)
   - **Contraseña:** `prueba123`
   - **Saldo inicial:** `250 Tokens` + *MangaLa Pass* activo.
