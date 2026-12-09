# Estado del proyecto MangaLa — qué funciona, qué falta y cómo probarlo

> **Corte:** 2 de diciembre de 2026. Este documento es la foto de dónde vamos.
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
Pull Request ya esté fusionado.** Al corte, estas ramas tenían PR abierto:

| Rama | Qué trae |
| :--- | :--- |
| `feat/studio-must-w5a-w5b` | Los dos últimos **Must** de la matriz MoSCoW, en el Web Studio: **publicar ya, programar el estreno o guardar como borrador** (con una lista para publicar, reprogramar o borrar lo que aún no ven los lectores), **mini-encuesta** al final del capítulo (los lectores la responden en la App), páginas guardadas en **360, 720 y 1080 px** (la App baja la que necesita), y en la novela el **mínimo de 800 palabras** para el torneo con los temas Noche / Sepia / Papel en el simulador. La novela de ejemplo crece a más de 800 palabras por capítulo |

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
| `prueba` | Autor Mangala **y** lector: obra *El Último León de Montaña*, 250 Plumas, Pase MangaLa activo, KYC verificado |
| `lili` | Autora de la novela ligera *No llegues tarde* (KYC verificado) |
| `carlos_hn` · `elena_gt` | Autores sin obras visibles: sus obras de ejemplo anteriores están ocultas (ver 3.6) |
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
   (13 años o más y 3 #Tags). Recibes 120 Plumas de bienvenida.
2. **Activa tu Estudio Mangala:** escribe un teléfono de Centroamérica → **Enviar código**. Como aún no hay SMS,
   el código aparece en pantalla (modo demo). Verifícalo, completa pseudónimo, banco (solo últimos 4 dígitos) y
   la declaración jurada.
3. **Mi perfil Mangala (W2P):** sube un avatar y un banner (JPG, PNG o WebP). Se guardan como WebP sin metadatos.
   Tu KYC queda **en revisión**.
4. **W4 — Crear obra:** título, formato, clasificación (no existe `+18`), categoría y #Tags.
5. **W5A — Subir capítulo:** imágenes JPG/PNG/WebP. Un PDF se rechaza. Verás el sello SHA-256 y el simulador móvil
   (pasa de página con "Siguiente"). Abajo elige **Publicar ahora**, **Programar estreno** (fecha y hora) o
   **Guardar borrador**, y si quieres agrega una **mini-encuesta** de 2 a 4 opciones. Lo programado y los borradores
   aparecen en "Borradores y estrenos programados", donde se publican, se reprograman o se borran.
   En una novela (con `lili`), el editor avisa si el capítulo no llega a las **800 palabras** que pide el torneo y el
   simulador cambia entre Noche, Sepia y Papel.
6. La obra queda **En Revisión**: no la ven los lectores hasta que el SuperAdmin la publique (paso D.2).
7. **W6 — Finanzas:** ganancias, desglose 70/30 y 90/10 y Fast-Pass. El retiro sigue bloqueado hasta que el
   SuperAdmin apruebe tu KYC (paso D.5).

**C. Como autor existente (`prueba`)**
1. **W3:** embudo de retención página por página del último capítulo, con la alerta de caída.
2. **W6:** saldo disponible, ganancias recientes, activar Fast-Pass y pedir un retiro (mínimo $25).
3. **W7:** contrato *Smart Split* (50/50 o 60/40) y pausa ética (*Hiatus*).
4. **W6 — Tu puntaje en el Torneo:** el desglose 40/35/15/10 de *El Último León de Montaña* y su posición en la liga.
5. **Mi perfil Mangala (W2P) → Cambiar contraseña:** pide la actual; al cambiarla se cierran tus otras sesiones.

**D. Como SuperAdmin (`admin`)**
1. **SA1:** ingresos reales, comisiones, *Balam Escrow* y retiros pendientes (aprobar o rechazar). Un retiro de un
   autor sin KYC verificado no se puede pagar.
2. **SA2:** arriba, la **cola de reportes**: ocultar o mantener, siempre con motivo. Abajo, el catálogo: publica la
   obra que creaste en B, y crea categorías y #Tags.
3. **SA3:** crea un torneo (las fechas deben ir en orden y durar 7–62 días). En cada torneo ves las obras inscritas:
   pon la **evaluación editorial** (0–100) o **descalifica** una obra (con motivo; sale del top público).
   **Certificar ganador** abre su preventa en 0 copias; si el torneo aún no cierra, pide confirmar el cierre anticipado.
   Al certificar se marca el Top 3 y se entregan las insignias "Cazatalentos Oficial de [Obra]".
   **Votos en cuarentena → Revisar:** acepta (cuenta) o rechaza (no cuenta y su reseña se oculta), con motivo.
4. **SA4:** precios en Plumas, comisiones, paquetes y tasa de cambio.
5. **SA5:**
   - **Cola KYC:** aprueba al autor que creaste en B (tiene teléfono, banco y declaración). A `sofia_sv` solo se le
     puede rechazar; el motivo le aparece en su perfil y en W6.
   - **Crear usuario:** lector o SuperAdmin, con contraseña escrita o generada con el botón **Generar** y fecha de
     nacimiento real. Los autores no se crean aquí: activan su Estudio en W2.
   - Suspender, reactivar o borrar cuentas, con motivo. Tu cuenta y las de otros SuperAdmin están protegidas.
   - **Contraseña temporal:** para quien no puede entrar. Se muestra una sola vez; entrégala en privado. Al entrar,
     la cuenta tiene que elegir su propia contraseña (web y App).
   - **Cambiar contraseña** (la tuya) en la misma pantalla.
   - La bitácora muestra todo lo anterior.

**E. ¿Olvidaste tu contraseña? (web y App)**
1. En el login toca **¿Olvidaste tu contraseña?**, escribe tu usuario o correo y pide el código.
2. El código de 6 dígitos **nunca** aparece en la pantalla ni en la respuesta del servidor. Mientras no haya correo
   o SMS, queda en el log del backend: en el Raspberry Pi,
   `docker compose logs backend | grep "Código para restablecer"` (o el equipo te da una contraseña temporal en SA5).
3. Escribe el código y tu contraseña nueva. Se cierran todas tus sesiones y entras con la nueva.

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
   - **M2:** buscador, etiquetas, "Seguir leyendo" con el botón ámbar "Continuar cap. N", el carrusel "Nuevos
     talentos · 48 h" y el top del torneo.
   - **M3:** ranking del torneo por liga y cuántos votos te quedan este mes.
   - **M4:** abre una obra: portada, capítulos 1–3 gratis y los de estreno (4 en adelante) se desbloquean con Plumas.
     Abajo está la **tienda oficial** (camiseta, póster, peluche…) con compra simulada. *Cenizas de Copán* muestra
     la preventa cuando la historia del pitch está en la fase `preventa` (3.5).
   - **Lector (M5):** las páginas del manga (*El Último León de Montaña*, *Cenizas de Copán*) o el texto de la novela
     (*No llegues tarde*). Lee hasta el final durante 45 segundos y aparece "Lectura verificada". En "Ajustes de
     lectura" cambia el tema (Noche, Sepia, Papel) y, en la novela, la letra y el interlineado: se guardan en tu
     cuenta. Cada página tiene sus comentarios (con spoiler tapado, borrar el tuyo y reportar) y un interruptor para
     ocultarlos.
     - Manga: en "Ajustes de lectura" elige **Vertical**, **Páginas ← (oriental)** o **Páginas → (occidental)** (se
       recuerda por obra). Toca dos veces una página para ampliarla (en Vertical se abre a pantalla completa) o
       pellízcala. Sal y vuelve a entrar: el lector abre en la misma página.
     - Novela (*No llegues tarde*, cap. 1): toca la ilustración para verla completa y toca "Valeria", "Mateo" o
       "El bus de las 6:42" para abrir su ficha del glosario.
     - Al final del capítulo 1 de *No llegues tarde* y de *El Último León de Montaña* está la **encuesta del autor**:
       responde y verás los resultados.
   - **Perfil del autor (M9):** en la ficha de una obra toca "Ver perfil del Mangala": biografía, redes, cifras que
     el autor no puede editar (lecturas verificadas, calificación, torneos ganados), sus obras y su tienda.
   - **Voto (M6):** "Terminar capítulo · Votar": estrellas con medias, reseña con marca de spoiler y propina. Con
     `marco_lector` vota *Cenizas de Copán* (en las otras dos ya votó y verás el aviso).
   - **M10 (pestaña Plumas):** compra un paquete, suscríbete al Pase MangaLa o cancélalo. **El pago es simulado.**
   - Con `joven_lector` comprueba que las obras `+16` no aparecen.
   - La App ya abre en **crema** (la paleta de Sofía) con las fuentes del manual de marca. La paleta verde
     ("jade") sigue en `mobile/src/theme/palettes.ts` por si se quiere volver (una línea: `ACTIVE_PALETTE`).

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
  Al corte pasan **19 suites con 754 comprobaciones**. Las pruebas usan las obras de ejemplo anteriores como
  datos de prueba (`MANGALA_SEED_FIXTURES=1`, ya lo pone `run_all.sh`).
- Para usar la App Móvil contra tu backend local: el backend local solo escucha en `127.0.0.1` (por seguridad), así que el celular **no** lo ve por Wi-Fi. Con Android por USB: `adb reverse tcp:8090 tcp:8090` y en `mobile/.env` pon `EXPO_PUBLIC_API_URL=http://localhost:8090`. Si no, usa el servidor compartido (lo normal: no hay que configurar nada).

### 3.5 La demo del pitch

El guion completo, ventana por ventana, con capturas y estado de cada pantalla está en
[`pitch/GUION_DEMO.md`](./pitch/GUION_DEMO.md). Para cargar la historia en el Raspberry Pi (o en tu backend local):

```bash
docker compose exec backend python -m app.demo_pitch torneo     # Cenizas de Copán va #1 en la Liga Novatos
docker compose exec backend python -m app.demo_pitch preventa   # Cenizas ganó: preventa en 99/100 para el momento en vivo
```

Se puede repetir en cualquier orden: no duplica nada ni toca otras cuentas.

### 3.6 Las obras de ejemplo

Una base nueva arranca con el catálogo de ejemplo: *Cenizas de Copán*, *No llegues tarde* (`lili`) y
*El Último León de Montaña* (`prueba`), con sus portadas reales, capítulos, torneo y reseñas. En una base que ya
existía (el Raspberry Pi) se aplica una vez a mano:

```bash
docker compose exec backend python -m app.ejemplos aplicar     # crea o pone al día las 3 y oculta las anteriores
docker compose exec backend python -m app.ejemplos restaurar   # vuelve a publicar las anteriores
```

Las obras de ejemplo anteriores **no se borran** (tienen ventas, votos y ganancias en libros de solo inserción):
quedan `SUSPENDED` con su registro en la bitácora editorial, fuera del catálogo, del torneo y de la landing.
Se puede repetir sin duplicar nada.

---

## 4. Qué funciona y qué falta, HU por HU

**Estados:** **Listo** = funciona de punta a punta con datos reales · **Parcial** = una parte funciona (ver "Falta") ·
**Falta** = solo hay diseño, datos de demostración o nada.

### 4.1 Dev 1 — Miguel

| HU | Vista | Estado | Qué funciona | Falta |
| :--- | :--- | :--- | :--- | :--- |
| HU-01 | M1, W2 | **Listo** | Registro nativo en web y app: usuario, correo, contraseña segura, 13+ años, país de Centroamérica, 3 #Tags; bono de 120 Plumas en el libro | — |
| HU-02 | M1 | **Listo** | Candado `+16` calculado desde la fecha de nacimiento (inmutable en la base); las obras `PLUS_16` se ocultan | — |
| HU-03 | W2, W2P, M1, M8 | **Listo** | Login único (`admin` → SA1, autores → Studio), JWT de 7 días, bloqueo de 15 min tras 5 intentos fallidos, cuentas suspendidas quedan fuera al instante. Cambiar la contraseña con sesión (cierra las demás sesiones), recuperarla con código de 6 dígitos y contraseña temporal desde SA5 que obliga a cambiarla | Enviar el código por correo o SMS (hoy queda en el log del servidor; ver 3.2 E) |
| HU-04 | W2, W2P | **Listo** | Activación Mangala con código por teléfono (1 teléfono = 1 cuenta), banco (últimos 4), declaración jurada; editar perfil; subir avatar y banner | Proveedor real de SMS (hoy el código sale en pantalla, modo demo) |
| HU-05 | M10 | **Listo** | Billetera, paquetes de Plumas, checkout en USD/HNL con tarjeta o Tigo Money (**simulado**), +10 % de Plumas si se compra en la web, recibos con folio | Pasarela de pago real |
| HU-06 | M4 | **Listo** | Capítulos 1–3 gratis, desbloqueo con 15 Plumas (precio de SA4), Fast-Pass que libera el capítulo a los 7 días | — |
| HU-07 | M4, M10 | **Listo** | Preventa del tomo físico en *Balam Escrow*; al vencer se cierra sola: imprenta si llegó a la meta, reembolso del 100 % si no. El SuperAdmin también puede cerrarla en SA1 al llegar a la meta | — |
| HU-08 | W6 | **Listo** | Centro financiero: 70/30 capítulos, 90/10 propinas y preventas, comisión de tienda 15 % / web 3.5 %, Fast-Pass y desglose del puntaje del torneo (40/35/15/10, posición en la liga, mínimo de lectores); la retención que se muestra es la ajustada que entra al puntaje | — |
| HU-09 | W6 | **Listo** | Retiro a banco local: KYC verificado, mínimo $25, no más que el saldo | — |
| HU-10 | W1 | **Listo** | Landing con top del torneo en vivo, preventas, vista previa con candado, QR real, detección de celular | Enlaces reales a las tiendas (hoy dice "beta cerrada") |
| HU-11 | M10 | **Listo** | Pase MangaLa (lector) y Mangala Pro (autor): suscribir, cancelar (sigue hasta fin de periodo), vencimiento | Cobro recurrente real |
| HU-34 | SA1 | **Listo** | Ingresos reales, comisiones, retiros con transiciones válidas y **todas** las preventas con su avance y su botón de cierre (imprenta o reembolso) | — |
| HU-35 | SA2 | **Listo** | Cola de reportes (ocultar/mantener con motivo), moderación de obras, categorías y #Tags validados | — |
| HU-36 | SA3 | **Listo** | Crear torneos validados, iniciar solos en su fecha, evaluación editorial, descalificar, certificar ganador, abrir preventa, Top 3 con insignias Cazatalentos y revisión de votos en cuarentena con su motivo (aceptar o rechazar con motivo) | — |
| HU-37 | SA4 | **Listo** | Precios, comisiones, paquetes y tasa de cambio validados y auditados | — |
| HU-38 | SA5 | **Listo** | Cola KYC (aprobar con requisitos, rechazar con motivo), alta de lectores/SuperAdmins sin contraseña por defecto, suspender/reactivar/borrar con auto-protección, bitácora | — |

### 4.2 Obras y Web Studio — backend Abraham · pantallas Hugo

| HU | Vista | Estado | Qué funciona | Falta |
| :--- | :--- | :--- | :--- | :--- |
| HU-12 / HU-13 | W4 | **Listo** | Crear obra con formato (manga, webtoon, novela ligera o one-shot), clasificación (sin `+18`), categoría y #Tags que salen de `GET /api/auth/options`; entra **En Revisión**. La portada se sube con `uploadWorkCover` al crear la obra (8 MB, WebP de 1200 px) y se puede cambiar después desde "Mis obras" | — |
| HU-14 / HU-15 / HU-16 | W5A, W5B | **Listo** | Subida de 1 a 60 páginas por `media.py` (15 MB por página, solo JPG/PNG/WebP, sin metadatos, PDF rechazado), WebP, sello SHA-256, aviso de doble página, simulador móvil. Las páginas de webtoon se limitan por ancho (1600 px). Si una página falla no quedan archivos sueltos; número de capítulo repetido → 409. Editor de novela ligera (W5B) con subtítulos, negrita, cursiva, citas, separadores e ilustraciones (`uploadNovelIllustration` pega su Markdown donde está el cursor) y vista previa segura. Publicar ya, programar el estreno (5 min a 90 días) o guardar como borrador; los lectores no ven ni pueden usar lo que no se publicó (`PUT …/publication` y `DELETE` para lo no publicado). Mini-encuesta de 2 a 4 opciones con un voto por lector. Cada página también en 360, 720 y 1080 px (`image_variants`). Novela: palabras, tiempo de lectura y mínimo de 800 palabras para el torneo | — |
| HU-24 / HU-25 | W3 | **Listo** | Embudo de retención del último capítulo calculado con la telemetría real (`reading_telemetry`) cuando hay 10 lectores o más, con alerta de caída de 10 puntos; con menos lectores muestra lo guardado y lo dice (`source`). Reseñas reales con promedio, *spoiler-blur*, reportar y hasta 3 destacadas por el autor (`PUT /api/works/{id}/reviews/{review_id}/feature`). Solo lo ven el autor, el co-autor y el SuperAdmin | — |
| HU-26 | W7 | **Listo** | *Smart Split* 50/50 o 60/40 con cualquier autor activo (con o sin `@`), terminar el contrato, pausa ética (*Hiatus*) y glosario editable: crear, editar y borrar términos con el capítulo desde el que el lector los ve (`POST/PUT/DELETE /api/works/{id}/glossary`) | — |

### 4.3 App del lector — backend Abraham · pantallas Sofía

| HU | Vista | Estado | Qué funciona | Falta |
| :--- | :--- | :--- | :--- | :--- |
| HU-17 | M2 | **Listo** | "Seguir leyendo" desde la telemetría y obras publicadas | — |
| HU-18 | M2 | **Listo** | Carrusel "Nuevos talentos · 48 h" (*Boost 48h*), top 3 del torneo por liga, buscador y etiquetas en el inicio | — |
| HU-19 | M4 | **Listo** | Ficha con capítulos, desbloqueo, rating con histograma, preventa con los estados de dinero del manual, advertencia `+16` y tienda oficial con compra `MERCH` (ciudad y medio de pago) | — |
| HU-20 | M5A | **Listo** | Lector con el capítulo real, lectura verificada (mide el recorrido y los segundos de lectura activa, los manda cada 8 s y al salir; 75 % y 45 s) y comentarios por página: contador, hoja con spoiler tapado, publicar con marca de spoiler, borrar el propio, reportar e interruptor para ocultarlos. En W5 el autor ve y reporta los comentarios | — |
| HU-21 | M3 | **Listo** | Backend: ranking por liga y fase, inscripción de obras (`POST /api/works/{id}/enroll`) con formato, congelación y reglas de liga (Novatos: primera obra o primeros 3 meses; una obra ganadora no vuelve a inscribirse), cupo mensual en `GET /api/reader/tournament`. Puntaje oficial 40/35/15/10 con retención bayesiana (umbral de 30 lectores): tarea `puntajes_torneo` cada 10 min y al instante con cada voto, evaluación editorial y cierre; M3 ordena por puntaje y lo muestra ; M3 muestra los votos que te quedan este mes. En W4, "Mis obras" ya inscribe las obras publicadas con los torneos abiertos que admiten su formato y explica por qué no se puede cuando aplica (`GET /api/works/{id}/tournaments`) | — |
| HU-22 | M5A/M5B | **Listo** | Ajustes en el lector: tema Noche / Sepia / Papel, tamaño de letra, interlineado y tipo de letra de la novela; se guardan con `updateMe` y se aplican al abrir cualquier capítulo. Glosario sin spoilers | — |
| HU-23 | M6 | **Listo** | Backend: voto con *Proof-of-Read* (75 % y 45 s), cupo mensual (`VOTES_PER_MONTH` + `PASS_EXTRA_VOTES` de SA4), vinculación a la edición activa (1 voto por obra por edición), registro de IP real y huella del dispositivo, lecturas verificadas al votar, insignia "Cazatalentos Oficial de [Obra]" al cierre para el Top 3, propina 90/10 y contador atómico. Antifraude: 1 voto por obra al mes por dispositivo (409), cuarentena con motivo para ráfagas (5.º voto a la misma obra desde una IP en 10 min) y para cuentas de menos de 24 h sin teléfono verificado; en cuarentena no suma hasta que SA3 lo acepte. `castVerifiedVote` manda la huella del teléfono. Pantalla de voto real: estrellas con medias, reseña con spoiler, propina, votos que quedan y los avisos del servidor (incluido el voto en revisión) | — |
| HU-27 | M7 | **Parcial** | Backend: búsqueda por #Tag y formato (`listWorks`) | Pantalla del buscador |
| HU-28 | M7 | **Parcial** | Reseñas reales en M7 con spoiler tapado; reportar (`reportContent`, backend) | "Me gusta" a reseñas (backend) y reportar desde M7 |
| HU-29 | M7 | **Parcial** | Joyas ocultas (< 300 lecturas) en pantalla real | Listas curadas: crear, editar, reaccionar (backend y pantalla) |
| HU-30 | M5A | **Falta** | — | *Panel Clip* 9:16 con QR (backend con `media.py` tipo `panel_clip` y pantalla) |
| HU-31 | M8 | **Parcial** | Cuenta real, cerrar sesión, **insignias** (p. ej. Cazatalentos) y **Top 4** leídos de `GET /api/auth/me`; backend para avatar (`uploadMyImage`) | Elegir el Top 4 desde la ficha de la obra (backend de escritura), estanterías, histograma y avatar en pantalla |
| HU-32 | M9 | **Parcial** | Perfil público real (`GET /api/public/mangalas/{id}`, con el candado +16 y sin datos privados): biografía, redes, rol, si busca dupla, cifras que el autor no puede editar, obras publicadas y tienda. Se abre desde la ficha de la obra | Botón seguir autor (backend con `author_follows` y pantalla) |
| HU-33 | M11 | **Parcial** | Backend: compra de tomo digital (`checkout` con `DIGITAL_VOLUME`) | Registro de descargas offline, cifrado AES-256 y bloqueo de capturas; pantalla real (hoy demo) |

### 4.4 Matriz MoSCoW de la clase (HU-01.1 a HU-09.4)

La matriz entregada en clase usa otra numeración. Sus **14 Must**, comparados con sus criterios de aceptación (DoD):

| HU de la matriz | Estado | Falta |
| :--- | :--- | :--- |
| HU-01.1, HU-01.3 (W1) | **Listo** | Enlaces reales a las tiendas o a un APK (hoy "beta cerrada") |
| HU-02.1 (M1, W2) | **Listo** | Inicio de sesión con Google/Apple: **descartado** (sin dominio propio; el DoD acepta correo y contraseña) |
| HU-02.2 (W2, M9) | **Listo** | Proveedor real de SMS (hoy el código sale en pantalla, modo demo) |
| HU-03.1 (W4) | **Listo** | — |
| HU-03.2 (W5A) | **Listo** | Rama `feat/studio-must-w5a-w5b`: publicar ya / programar / borrador, mini-encuesta y páginas en 360, 720 y 1080 px |
| HU-03.3 (W5B) | **Listo** | Rama `feat/studio-must-w5a-w5b`: temas en el simulador, tiempo de lectura y mínimo de 800 palabras (para inscribir la novela y para votar por un capítulo) |
| HU-05.1, HU-05.3 (M2, M4) | **Listo** | El DoD pedía modo oscuro: la App sigue el manual de marca v2.1 (crema) y tiene modo Noche en el lector |
| HU-06.1, HU-06.2 (M5A, M5B) | **Listo** | Rama `feat/movil-must-lectores-perfil` |
| HU-07.1, HU-07.2 (M3, M6) | **Listo** | — |
| HU-09.4 (M4, M10, W1) | **Listo** | Pasarela de pago real (hoy simulada) |

---

## 5. Pendientes por persona

**Prioridad** (matriz MoSCoW del proyecto): **Must** = indispensable para el MVP ·
**Should** = segunda ola · **Could** = deseable. "Ya" = el backend y las funciones del cliente existen.

### Miguel (Dev 1)
- Sus HU de MVP están completas. Antes de un lanzamiento real: proveedor de SMS (HU-04) y de correo/SMS para el
  código de recuperación (HU-03), pasarela de pago y cobro recurrente (HU-05, HU-11) y enlaces a las tiendas (HU-10).
- **Respaldos** diarios de PostgreSQL y del volumen de imágenes en el Raspberry Pi. Es el riesgo más grande hoy.
- Decisiones del pitch (comisión de preventa, paquete de $1, transferencia, votos del Pase):
  [`pitch/GUION_DEMO.md`](./pitch/GUION_DEMO.md), sección 6.
- Infraestructura: borrar el token viejo de GitHub, retirar el túnel viejo, activar la protección de `main`
  (GitHub Pro) y borrar en GitHub las ramas ya fusionadas.

### Abraham (Dev 2, backend) — en orden
Sus **Must** (HU-12/13, HU-14/15/16, HU-20, HU-21 y HU-23) quedaron hechos en la rama `feat/dev2-must-backend`.
La retención real (HU-24/25) y el glosario editable (HU-26) los cubrió Hugo para cerrar sus pantallas (rama `claude/project-thread-fidhu9`)
(sección 4). Falta:

| HU | Vista | Prioridad | Qué falta |
| :--- | :--- | :--- | :--- |
| HU-28, 29, 31 | M7, M8 | Should | "Me gusta" a reseñas, listas curadas, elegir el Top 4 y estanterías (`community_router.py`) |
| HU-32 | M9 | Could | Seguir autores (`author_follows`); el perfil público ya existe (`GET /api/public/mangalas/{id}`) |
| HU-30 | M5A | Could | *Panel Clip* 9:16 con QR (`media.py`, tipo `panel_clip`) |
| HU-33 | M11 | Could | Registro de descargas offline cifradas |

Todas las tablas ya existen. Reglas, plantilla y pruebas: [`backend/README.md`](../backend/README.md).

### Hugo (frontend web)
Sus pantallas (W1–W7 y SA1–SA5) quedaron completas con datos reales y con la paleta del manual de marca v2.1
(rama `claude/project-thread-fidhu9`). Para cerrarlas cubrió en el backend, de forma mínima: glosario editable,
lista de torneos por obra, reseñas destacadas, retención con telemetría real, categorías en `/api/auth/options` y
crear o terminar el *Smart Split*. Pendiente opcional: dividir el paquete de la web en partes (hoy pesa 525 kB).

### Sofía (frontend móvil)
Sus **Must** (HU-18 a HU-23) los terminó Miguel en la rama `feat/ejemplos-y-paleta-crema`, con sus cambios de crema y
los ajustes del manual de marca. Falta:

| HU | Vista | Prioridad | Qué falta | ¿Puede empezar? |
| :--- | :--- | :--- | :--- | :--- |
| HU-27 | M7 | Should | Buscador por #Tag y formato (`listWorks`) | Ya |
| HU-28 | M7 | Should | Reportar reseñas desde M7 (`reportContent`); las reseñas reales con *spoiler-blur* ya están | Ya (los "me gusta" esperan a Abraham) |
| HU-31 | M8 | Should | Subir avatar (`uploadMyImage`). Insignias, Top 4 y "Cambiar contraseña" ya están | Ya (elegir el Top 4 espera a Abraham) |
| HU-29 | M7 | Should | Listas curadas | Espera a Abraham |
| HU-32 | M9 | Could | Botón seguir en el perfil del autor (el perfil ya está) | Espera a Abraham |
| HU-30, HU-33 | M5A, M11 | Could | *Panel Clip* y bóveda offline | Espera a Abraham |

También: revisar el PR `feat/ejemplos-y-paleta-crema`.

---

## 6. Limitaciones conocidas

- **Pagos simulados:** ninguna compra cobra dinero real; todo lo demás (libros contables, comisiones, repartos) sí es real.
- **Código del teléfono en modo demo:** aparece en pantalla. En producción se cambia `OTP_DELIVERY` y se conecta un proveedor.
- **Sin respaldos automáticos** de la base de datos ni de las imágenes todavía.
- **`sofia_sv` no se puede aprobar en SA5** porque en la semilla nunca confirmó su teléfono. Es a propósito: para
  probar la aprobación, activa un Estudio nuevo (3.2 B).
- **Huella del dispositivo:** la App crea un identificador al azar la primera vez y lo guarda en el teléfono; si se
  desinstala la App (Android) se crea otro. La IP y la antigüedad de la cuenta cubren el resto (HU-23).
- **Comentarios sin "me gusta":** `likes_count` existe pero todavía no hay endpoint para dar "me gusta" (HU-28, Should).
- **Swagger (`/docs`) no es público:** solo en tu computadora (3.4) o dentro del Raspberry Pi.
- **Tareas automáticas:** corren dentro del backend cada pocos minutos (`MANGALA_JOBS=on`). Su estado está en
  `GET /api/admin/jobs` (con sesión de SuperAdmin).
- **La App Móvil no está publicada en las tiendas:** se prueba con Expo Go (3.3).
- **La calificación de M4 cuenta solo reseñas escritas:** una obra puede tener muchos votos en el torneo y pocas
  reseñas (en la historia del pitch, *Cenizas* muestra "5.0 ★ (1 lector)").
- **Diferencias entre el guion del pitch y la app** (comisión de preventa, Pase y votos…): ver
  [`pitch/GUION_DEMO.md`](./pitch/GUION_DEMO.md), sección 6.
