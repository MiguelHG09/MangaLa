# Estado del proyecto MangaLa — qué funciona, qué falta y cómo probarlo

> **Corte:** 25 de noviembre de 2026. Este documento es la foto de dónde vamos.
> **Regla del equipo:** cuando termines o cambies una HU, actualiza su fila en la sección 4 **en el mismo Pull Request**.

Índice: [1. ¿Qué versión está en línea?](#1-qué-versión-está-en-línea) · [2. Equipo](#2-equipo-y-responsabilidades) ·
[3. Cómo probarlo](#3-cómo-probarlo) · [4. HU por HU](#4-qué-funciona-y-qué-falta-hu-por-hu) ·
[5. Pendientes por persona](#5-pendientes-por-persona) · [6. Limitaciones conocidas](#6-limitaciones-conocidas)

---

## 1. ¿Qué versión está en línea?

Abre [`/api/health`](https://mangala.miguelhg09.workers.dev/api/health) y mira el bloque `deploy`:

- `live_commit`: el commit que corre el backend del Raspberry Pi.
- `up_to_date: true`: el Pi ya tiene lo último de `main`.
- `result`: `ok`, o `rolled_back` si la última versión no arrancó y el Pi volvió a la anterior.

La web (Cloudflare) publica `main` sola en 1–3 minutos. **Si algo de esta guía no aparece en la web, revisa que su
Pull Request ya esté fusionado.** Al corte, estas ramas tenían PR abierto (fusionar en este orden):

| Rama | Qué trae |
| :--- | :--- |
| `feat/admin-sa2-sa5` | Cola de reportes (SA2), cola KYC (SA5), protecciones del SuperAdmin, validaciones de SA2/SA3, `POST /api/reports` |
| `feat/base-backend-dev2` | Reglas compartidas del backend, subida segura de imágenes (avatar/banner en W2P), tareas automáticas, evaluación editorial en SA3, funciones nuevas del cliente móvil, este documento |
| `feat/demo-pitch` | Historia del pitch (`laura`, `rebeca`, `diego` y *Cenizas de Copán*), guion ventana por ventana con capturas, SA1 con todas las preventas, Pasaporte M8 con insignias y Top 4, guía de accesos, limpieza del repositorio |
| `feat/movil-paleta-crema` | Paleta crema de la App Móvil (opcional, se elige al arrancar Expo) |

---

## 2. Equipo y responsabilidades

| Integrante | Rol | Qué le toca |
| :--- | :--- | :--- |
| **Miguel (Dev 1)** | Coordinador, infraestructura, base de datos, dinero y SuperAdmin | HU-01 a HU-11 y HU-34 a HU-38 de punta a punta (backend + pantallas `W1`, `W2`, `W6`, `M1`, `M10`, `SA1–SA5`), Raspberry Pi, CI/CD y reglas compartidas del backend |
| **Abraham (Dev 2)** | Backend | Backend de HU-12 a HU-33: obras y capítulos, lector y telemetría, torneo y votos, comunidad, Pasaporte y offline. Guía: [`backend/README.md`](../backend/README.md) |
| **Hugo** | Frontend web | Pantallas `W3`, `W4`, `W5A`, `W7` del Mangala Web Studio |
| **Sofía** | Frontend móvil | Todas las pantallas de la App (`M1–M11`). Miguel ya dejó listas `M1` y `M10`; Sofía es dueña de todas |

---

## 3. Cómo probarlo

### 3.1 Cuentas de prueba

Todas las cuentas existen en la base del Raspberry Pi. **Las contraseñas no están en el repositorio:** pídeselas a
Miguel por privado (`SEED_ADMIN_PASSWORD` para `admin` y `SEED_DEMO_PASSWORD` para las demás). Qué es cada
contraseña y llave, cómo verlas y cómo cambiarlas: [`ACCESOS_Y_CREDENCIALES.md`](./ACCESOS_Y_CREDENCIALES.md).

| Usuario | Para qué sirve |
| :--- | :--- |
| `admin` | SuperAdmin: consola `SA1` a `SA5` |
| `prueba` | Autor Mangala **y** lector: obra *El Último Nahual*, 250 Tokens, Pase MangaLa activo, KYC verificado |
| `carlos_hn` | Autor con una obra publicada y otra **en revisión** (para moderar en `SA2`) |
| `elena_gt` | Autora de una novela ligera y co-autora con *Smart Split* 50/50 |
| `sofia_sv` | Autora con KYC **pendiente** sin teléfono confirmado (en `SA5` solo se puede rechazar) |
| `marco_lector` | Lector con "Seguir leyendo", votos y estantería |
| `joven_lector` | Lector de **15 años**: no ve las obras `+16` |
| `laura` · `rebeca` · `diego` | La historia del pitch: autora de *Cenizas de Copán*, la lectora que "lo descubrió" y el guionista. Se cargan con `python -m app.demo_pitch` (ver 3.5) |

¿Quieres probar desde cero? Crea tu propia cuenta (web o app): no hace falta contraseña de nadie.

### 3.2 En la web (no hay que instalar nada)

Entra a **https://mangala.miguelhg09.workers.dev**.

**A. Como visitante (W1)**
1. Mira el top del torneo por liga con su cuenta regresiva y las preventas abiertas.
2. Toca una obra del top: se abre la vista previa con 3 páginas (o 3 párrafos) y el candado con el QR de descarga.
   Las obras `+16` no muestran contenido.
3. En computadora aparece el QR; en el celular se oculta y se muestra el botón de la tienda.
4. `?descargar=1` al final de la dirección abre directo la ventana de descarga.

**B. Como autor nuevo (flujo completo, el mejor para probar)**
1. En la landing toca **Soy autor · Ir al Mangala Web Studio** (o abre `/studio`) → **Crear cuenta nueva**. Llena el formulario
   (13 años o más y 3 #Tags). Recibes 120 Tokens de bienvenida.
2. **Activa tu Estudio Mangala:** escribe un teléfono de Centroamérica → **Enviar código**. Como aún no hay SMS,
   el código aparece en pantalla (modo demo). Verifícalo, completa pseudónimo, banco (solo últimos 4 dígitos) y
   la declaración jurada.
3. **Mi perfil Mangala (W2P):** sube un avatar y un banner (JPG, PNG o WebP). Se guardan como WebP sin metadatos.
   Tu KYC queda **en revisión**.
4. **W4 — Crear obra:** título, formato, clasificación (no existe `+18`), categoría y #Tags.
5. **W5A — Subir capítulo:** imágenes JPG/PNG/WebP. Un PDF se rechaza. Verás el sello SHA-256 y el simulador móvil.
6. La obra queda **En Revisión**: no la ven los lectores hasta que el SuperAdmin la publique (paso D.2).
7. **W6 — Finanzas:** ganancias, desglose 70/30 y 90/10 y Fast-Pass. El retiro sigue bloqueado hasta que el
   SuperAdmin apruebe tu KYC (paso D.5).

**C. Como autor existente (`prueba`)**
1. **W3:** embudo de retención página por página del último capítulo, con la alerta de caída.
2. **W6:** saldo disponible, ganancias recientes, activar Fast-Pass y pedir un retiro (mínimo $25).
3. **W7:** contrato *Smart Split* (50/50 o 60/40) y pausa ética (*Hiatus*).

**D. Como SuperAdmin (`admin`)**
1. **SA1:** ingresos reales, comisiones, *Balam Escrow* y retiros pendientes (aprobar o rechazar). Un retiro de un
   autor sin KYC verificado no se puede pagar.
2. **SA2:** arriba, la **cola de reportes**: ocultar o mantener, siempre con motivo. Abajo, el catálogo: publica la
   obra que creaste en B (o *La Leyenda del Cadejo Negro* de `carlos_hn`), y crea categorías y #Tags.
3. **SA3:** crea un torneo (las fechas deben ir en orden y durar 7–62 días). En cada torneo ves las obras inscritas:
   pon la **evaluación editorial** (0–100) o **descalifica** una obra (con motivo; sale del top público).
   **Certificar ganador** abre su preventa en 0 copias; si el torneo aún no cierra, pide confirmar el cierre anticipado.
4. **SA4:** precios en Tokens, comisiones, paquetes y tasa de cambio.
5. **SA5:**
   - **Cola KYC:** aprueba al autor que creaste en B (tiene teléfono, banco y declaración). A `sofia_sv` solo se le
     puede rechazar; el motivo le aparece en su perfil y en W6.
   - **Crear usuario:** lector o SuperAdmin, con contraseña escrita o generada con el botón **Generar** y fecha de
     nacimiento real. Los autores no se crean aquí: activan su Estudio en W2.
   - Suspender, reactivar o borrar cuentas, con motivo. Tu cuenta y las de otros SuperAdmin están protegidas.
   - La bitácora muestra todo lo anterior.

### 3.3 En el celular (Expo Go)

La App todavía no está en las tiendas: se abre desde la laptop de quien la quiera probar.

1. Instala **Expo Go para SDK 54**:
   - iPhone: Expo Go desde la App Store.
   - Android: descárgalo de [expo.dev/go](https://expo.dev/go) eligiendo **SDK 54** (la versión de Google Play
     puede ser más nueva y no abrir el proyecto).
2. En la laptop (Node 20 o más nuevo):
   ```bash
   git clone https://github.com/MiguelHG09/MangaLa.git
   cd MangaLa/mobile
   npm install
   npm run start:tunel      # funciona aunque el celular y la laptop estén en redes distintas
   ```
   La primera vez te pedirá instalar `@expo/ngrok`: acepta. Si ambos están en la misma Wi-Fi, `npx expo start` es más rápido.
3. Escanea el QR de la terminal (iPhone: con la cámara; Android: desde Expo Go).
4. Qué probar:
   - **M1:** inicia sesión con `marco_lector`, o crea una cuenta nueva (la edad se valida en el servidor).
   - **M2:** "Seguir leyendo" y obras publicadas.
   - **M3:** ranking del torneo por liga.
   - **M4:** abre una obra: los capítulos 1–3 son gratis y los de estreno (4 en adelante) se desbloquean con Tokens.
     En *El Último Nahual* mira la preventa; en una obra `+16`, la advertencia de contenido.
   - **M10 (pestaña Tokens):** compra un paquete, suscríbete al Pase MangaLa o cancélalo. **El pago es simulado.**
   - Con `joven_lector` comprueba que las obras `+16` no aparecen.
   - **Paleta crema (opcional, cuando se fusione `feat/movil-paleta-crema`):** en PowerShell,
     `$env:EXPO_PUBLIC_PALETA = "crema"` y luego `npx expo start -c` (detalles en [`mobile/README.md`](../mobile/README.md)).

### 3.4 El backend en tu computadora (para Abraham y quien toque `backend/`)

```bash
cp .env.example .env            # llena POSTGRES_PASSWORD, JWT_SECRET (32+ caracteres) y SEED_*_PASSWORD
docker compose up -d db backend
```

- API local: `http://localhost:8090` · Documentación interactiva (Swagger): **`http://localhost:8090/docs`**
- Pruebas (lo mismo que corre GitHub Actions en cada PR):
  ```bash
  cd backend
  pip install -r requirements-dev.txt
  PG_ADMIN_URL=postgresql://USUARIO:CONTRASEÑA@localhost:5439/postgres bash tests/run_all.sh
  ```
  Al corte pasan **12 suites con 494 comprobaciones** (con los PR #9 y #10 de Abraham fusionados).
- Para usar la App Móvil contra tu backend local: el backend local solo escucha en `127.0.0.1` (por seguridad), así que el celular **no** lo ve por Wi-Fi. Con Android por USB: `adb reverse tcp:8090 tcp:8090` y en `mobile/.env` pon `EXPO_PUBLIC_API_URL=http://localhost:8090`. Si no, usa el servidor compartido (lo normal: no hay que configurar nada).

### 3.5 La demo del pitch

El guion completo, ventana por ventana, con capturas y estado de cada pantalla está en
[`pitch/GUION_DEMO.md`](./pitch/GUION_DEMO.md). Para cargar la historia en el Raspberry Pi (o en tu backend local):

```bash
docker compose exec backend python -m app.demo_pitch torneo     # Cenizas de Copán va #1 en la Liga Novatos
docker compose exec backend python -m app.demo_pitch preventa   # Cenizas ganó: preventa en 99/100 para el momento en vivo
```

Se puede repetir en cualquier orden: no duplica nada ni toca otras cuentas.

---

## 4. Qué funciona y qué falta, HU por HU

**Estados:** **Listo** = funciona de punta a punta con datos reales · **Parcial** = una parte funciona (ver "Falta") ·
**Falta** = solo hay diseño, datos de demostración o nada.

### 4.1 Dev 1 — Miguel

| HU | Vista | Estado | Qué funciona | Falta |
| :--- | :--- | :--- | :--- | :--- |
| HU-01 | M1, W2 | **Listo** | Registro nativo en web y app: usuario, correo, contraseña segura, 13+ años, país de Centroamérica, 3 #Tags; bono de 120 Tokens en el libro | — |
| HU-02 | M1 | **Listo** | Candado `+16` calculado desde la fecha de nacimiento (inmutable en la base); las obras `PLUS_16` se ocultan | — |
| HU-03 | W2 | **Listo** | Login único (`admin` → SA1, autores → Studio), JWT de 7 días, bloqueo de 15 min tras 5 intentos fallidos, cuentas suspendidas quedan fuera al instante | Cambiar contraseña y recuperarla si se olvida |
| HU-04 | W2, W2P | **Listo** | Activación Mangala con código por teléfono (1 teléfono = 1 cuenta), banco (últimos 4), declaración jurada; editar perfil; subir avatar y banner | Proveedor real de SMS (hoy el código sale en pantalla, modo demo) |
| HU-05 | M10 | **Listo** | Billetera, paquetes de Tokens, checkout en USD/HNL con tarjeta o Tigo Money (**simulado**), +10 % de Tokens si se compra en la web, recibos con folio | Pasarela de pago real |
| HU-06 | M4 | **Listo** | Capítulos 1–3 gratis, desbloqueo con 15 Tokens (precio de SA4), Fast-Pass que libera el capítulo a los 7 días | — |
| HU-07 | M4, M10 | **Listo** | Preventa del tomo físico en *Balam Escrow*; al vencer se cierra sola: imprenta si llegó a la meta, reembolso del 100 % si no. El SuperAdmin también puede cerrarla en SA1 al llegar a la meta | — |
| HU-08 | W6 | **Listo** | Centro financiero: 70/30 capítulos, 90/10 propinas y preventas, comisión de tienda 15 % / web 3.5 %, Fast-Pass | Desglose del puntaje del torneo del autor (espera el puntaje oficial de Abraham) |
| HU-09 | W6 | **Listo** | Retiro a banco local: KYC verificado, mínimo $25, no más que el saldo | — |
| HU-10 | W1 | **Listo** | Landing con top del torneo en vivo, preventas, vista previa con candado, QR real, detección de celular | Enlaces reales a las tiendas (hoy dice "beta cerrada") |
| HU-11 | M10 | **Listo** | Pase MangaLa (lector) y Mangala Pro (autor): suscribir, cancelar (sigue hasta fin de periodo), vencimiento | Cobro recurrente real |
| HU-34 | SA1 | **Listo** | Ingresos reales, comisiones, retiros con transiciones válidas y **todas** las preventas con su avance y su botón de cierre (imprenta o reembolso) | — |
| HU-35 | SA2 | **Listo** | Cola de reportes (ocultar/mantener con motivo), moderación de obras, categorías y #Tags validados | — |
| HU-36 | SA3 | **Parcial** | Crear torneos validados, iniciar solos en su fecha, evaluación editorial, descalificar, certificar ganador, abrir preventa y, al certificar, Top 3 con posición final e insignias Cazatalentos | Revisar votos en cuarentena (cuando exista la detección de ráfagas) |
| HU-37 | SA4 | **Listo** | Precios, comisiones, paquetes y tasa de cambio validados y auditados | — |
| HU-38 | SA5 | **Listo** | Cola KYC (aprobar con requisitos, rechazar con motivo), alta de lectores/SuperAdmins sin contraseña por defecto, suspender/reactivar/borrar con auto-protección, bitácora | — |

### 4.2 Obras y Web Studio — backend Abraham · pantallas Hugo

| HU | Vista | Estado | Qué funciona | Falta |
| :--- | :--- | :--- | :--- | :--- |
| HU-12 / HU-13 | W4 | **Parcial** | Crear obra con formato, clasificación (sin `+18`), categoría y #Tags; entra **En Revisión** | Subir la portada: hoy solo se ve en el navegador y no se guarda (backend: endpoint con `media.py` tipo `cover`; web: enviarla) |
| HU-14 / HU-15 / HU-16 | W5A | **Listo** | Subida de páginas, PDF rechazado, conversión a WebP, sello SHA-256, simulador móvil | Backend: pasar la subida a `media.py` para tener límites de tamaño. Editor de novela ligera (W5B), si entra en el alcance |
| HU-24 / HU-25 | W3 | **Parcial** | Embudo de retención página por página del último capítulo con alerta de caída; solo lo ven el autor, el co-autor y el SuperAdmin | Los porcentajes vienen de la semilla: calcularlos con la telemetría real de la App |
| HU-26 | W7 | **Parcial** | *Smart Split* 50/50 o 60/40 y pausa ética (*Hiatus*) | Crear y editar términos del glosario (hoy solo se leen) |

### 4.3 App del lector — backend Abraham · pantallas Sofía

| HU | Vista | Estado | Qué funciona | Falta |
| :--- | :--- | :--- | :--- | :--- |
| HU-17 | M2 | **Listo** | "Seguir leyendo" desde la telemetría y obras publicadas | — |
| HU-18 | M2 | **Parcial** | Insignia *Boost 48h* en las tarjetas | Carrusel de nuevos talentos y top del torneo en el inicio |
| HU-19 | M4 | **Parcial** | Ficha con capítulos, desbloqueo, rating con histograma, preventa y advertencia `+16` | Tienda de merch en la ficha (la compra `MERCH` ya existe en el backend) |
| HU-20 | M5A | **Falta** | Backend: contenido del capítulo y telemetría listos (con upsert, validaciones estrictas y candado +16) | Pantalla del lector con datos reales (hoy es demo) y comentarios por página (sin endpoint aún) |
| HU-21 | M3 | **Parcial** | Backend: ranking por liga y fase, inscripción de obras (`POST /api/works/{id}/enroll`) con formato, congelación y reglas de liga (Novatos: primera obra o primeros 3 meses; una obra ganadora no vuelve a inscribirse), cupo mensual en `GET /api/reader/tournament` | Puntaje ponderado oficial 40/35/15/10 como tarea en `jobs.py`; botón de inscripción en W4 (Hugo); cupo restante en la pantalla M3 (Sofía) |
| HU-22 | M5A/M5B | **Parcial** | Backend: tema, letra, tipografía e interlineado se guardan con `updateMe`; glosario sin spoilers en el capítulo | Pantalla de ajustes y aplicar las preferencias en el lector |
| HU-23 | M6 | **Parcial** | Backend: voto con *Proof-of-Read* (75 % y 45 s), cupo mensual (`VOTES_PER_MONTH` + `PASS_EXTRA_VOTES` de SA4), vinculación a la edición activa (1 voto por obra por edición), registro de IP real y huella del dispositivo, lecturas verificadas al votar, insignia "Cazatalentos Oficial de [Obra]" al cierre para el Top 3, propina 90/10 y contador atómico | Antifraude: 1 voto por dispositivo al mes, cuarentena de ráfagas desde una misma IP (`is_quarantined`) y exigir teléfono verificado o antigüedad; pantalla de voto real en la App (hoy demo) |
| HU-27 | M7 | **Parcial** | Backend: búsqueda por #Tag y formato (`listWorks`) | Pantalla del buscador |
| HU-28 | M7 | **Parcial** | Backend: reseñas visibles con marca de spoiler; reportar (`reportContent`) | "Me gusta" a reseñas (backend) y la pantalla con spoiler-blur |
| HU-29 | M7 | **Parcial** | Joyas ocultas (< 300 lecturas) en pantalla real | Listas curadas: crear, editar, reaccionar (backend y pantalla) |
| HU-30 | M5A | **Falta** | — | *Panel Clip* 9:16 con QR (backend con `media.py` tipo `panel_clip` y pantalla) |
| HU-31 | M8 | **Parcial** | Cuenta real, cerrar sesión, **insignias** (p. ej. Cazatalentos) y **Top 4** leídos de `GET /api/auth/me`; backend para avatar (`uploadMyImage`) | Elegir el Top 4 desde la ficha de la obra (backend de escritura), estanterías, histograma y avatar en pantalla |
| HU-32 | M9 | **Falta** | — | Perfil público del autor con obras y merch, botón seguir (backend y pantalla; usar `public_profile()`) |
| HU-33 | M11 | **Parcial** | Backend: compra de tomo digital (`checkout` con `DIGITAL_VOLUME`) | Registro de descargas offline, cifrado AES-256 y bloqueo de capturas; pantalla real (hoy demo) |

---

## 5. Pendientes por persona

### Miguel (Dev 1)
1. Fusionar los PR abiertos (sección 1).
2. **Respaldos** diarios de PostgreSQL y del volumen de imágenes en el Raspberry Pi. Es el riesgo más grande hoy.
3. Cambiar contraseña con sesión iniciada y recuperarla si se olvida.
4. Desglose del puntaje del torneo en W6 y revisión de votos en cuarentena en SA3, cuando exista el puntaje de Abraham.
5. Antes de un lanzamiento real: proveedor de SMS, pasarela de pago y enlaces a las tiendas.
6. Infraestructura: borrar el token viejo de GitHub, retirar el túnel viejo y activar la protección de `main` con GitHub Pro.

### Abraham (Dev 2, backend) — orden sugerido
1. **Torneo (HU-21, HU-23):** inscripción de obras con las reglas de liga, voto vinculado al torneo, antifraude y
   puntaje oficial como tarea automática (`jobs.py`). Es lo que más pantallas desbloquea.
2. **Lector (HU-20, HU-30):** comentarios por página y *Panel Clip*.
3. **Comunidad (HU-28, HU-29, HU-31, HU-32):** crear `routers/community_router.py` con likes, listas, Top 4,
   estanterías, seguir autores y el perfil público del autor.
4. **Offline (HU-33)** y **glosario editable (HU-26)**.
5. **Imágenes:** portada de obra y subida de capítulos con `media.py`.
6. **W3:** calcular la retención con la telemetría real.

Todas las tablas ya existen. Reglas, plantilla y pruebas: [`backend/README.md`](../backend/README.md).

### Hugo (frontend web)
1. Enviar la portada en W4 cuando exista el endpoint.
2. Formulario del glosario en W7 cuando exista el endpoint.
3. Botón para reportar comentarios de lectores en W5 (usa `POST /api/reports`, ya existe).

### Sofía (frontend móvil)
- **Se puede conectar ya** (el backend y las funciones de `mobile/src/api/client.ts` existen):
  `M5A` (capítulo, telemetría, ajustes con `updateMe`), `M6` (voto y propina), `M7` (buscador, joyas ocultas,
  reseñas, reportar con `reportContent`), `M8` (avatar con `uploadMyImage`; insignias y Top 4 ya se muestran).
- **Para el pitch:** `M5`, `M6` y `M11` salen hoy como demo (ver [`pitch/GUION_DEMO.md`](./pitch/GUION_DEMO.md), sección 7).
- **Espera a Abraham:** comentarios por página, *Panel Clip*, likes, listas, Top 4, `M9` y `M11`.
- Revisar el PR de la paleta crema.

---

## 6. Limitaciones conocidas

- **Pagos simulados:** ninguna compra cobra dinero real; todo lo demás (libros contables, comisiones, repartos) sí es real.
- **Código del teléfono en modo demo:** aparece en pantalla. En producción se cambia `OTP_DELIVERY` y se conecta un proveedor.
- **Sin respaldos automáticos** de la base de datos ni de las imágenes todavía.
- **`sofia_sv` no se puede aprobar en SA5** porque en la semilla nunca confirmó su teléfono. Es a propósito: para
  probar la aprobación, activa un Estudio nuevo (3.2 B).
- **El ranking de M3 y el de la landing difieren:** M3 ordena por votos y la landing por puntaje oficial, hasta que
  exista el cálculo del puntaje.
- **Swagger (`/docs`) no es público:** solo en tu computadora (3.4) o dentro del Raspberry Pi.
- **Tareas automáticas:** corren dentro del backend cada pocos minutos (`MANGALA_JOBS=on`). Su estado está en
  `GET /api/admin/jobs` (con sesión de SuperAdmin).
- **La App Móvil no está publicada en las tiendas:** se prueba con Expo Go (3.3).
- **La calificación de M4 cuenta solo reseñas escritas:** una obra puede tener muchos votos en el torneo y pocas
  reseñas (en la historia del pitch, *Cenizas* muestra "5.0 ★ (1 lector)").
- **Diferencias entre el guion del pitch y la app** (Plumas vs. Tokens, comisión de preventa, Pase y votos…): ver
  [`pitch/GUION_DEMO.md`](./pitch/GUION_DEMO.md), sección 6.
