# Guion de la demo del pitch — ventana por ventana

> Basado en **«MangaLa — Guion del Pitch (7 min) · Versión 2»**. Este documento dice, frase por frase, qué
> pantalla se ve, en qué dispositivo, con qué cuenta, qué se toca y si hoy funciona de verdad.
> Las capturas de [`capturas/`](./capturas/) salieron de la app real con los datos de la historia, así que sirven
> tanto para el *pitch deck* como de plan B si falla el internet.

Índice: [1. Personajes](#1-los-personajes-cuentas-de-la-historia) · [2. Montaje](#2-montaje-en-el-escenario) ·
[3. Ventana por ventana](#3-ventana-por-ventana) · [4. Preparación](#4-preparación-paso-a-paso) ·
[5. Plan B](#5-plan-b) · [6. Diferencias guion ↔ app](#6-diferencias-entre-el-guion-y-la-app-decidir-en-equipo) ·
[7. Pendientes antes del pitch](#7-qué-falta-para-que-todo-sea-en-vivo)

**Estados:** **Real** = funciona con datos reales de la base · **Parcial** = funciona, con un detalle pendiente ·
**Demo** = la pantalla existe pero muestra datos fijos (se puede enseñar, pero no reacciona) · **Diapositiva** = no hay
pantalla para eso: va solo en el *deck*.

---

## 1. Los personajes (cuentas de la historia)

Las crea y las deja listas el comando `python -m app.demo_pitch` (sección 4). **No toca a ningún usuario real.**

| Cuenta | Quién es en el guion | Dónde se usa | Qué tiene cargado |
| :--- | :--- | :--- | :--- |
| `laura` | **Laura Mejía**, 19 años, Tegucigalpa. Dibuja desde los ocho. Mangala `@laura_dibuja` | Laptop → Mangala Web Studio | *Cenizas de Copán* (5 capítulos, Manga, `+13`): 312 votos verificados y 428 lectores en la **Liga Novatos**. Caída de lectores en la **pág. 9 del cap. 5**. KYC verificado, ~$52 disponibles para retirar |
| `rebeca` | **Rebeca Ortiz**, 18 años, Tegucigalpa. Lee de noche | Celular → App (Expo Go) | Pase MangaLa activo, 165 Tokens, tema OLED. Va en el **cap. 4, pág. 6**. Votó 5★ por el cap. 1 y le dejó 20 Tokens de propina a Laura cuando la obra tenía 12 lecturas. Top 4 con *Cenizas* en el #1 |
| `diego` | **Diego Paz**, guionista `@diego_guion` ("encuentra a su guionista") | Laptop (opcional) | Dupla con Laura en *Smart Split* 60/40; perfil "abierto a dupla con ilustrador" |
| `admin` | El equipo de MangaLa (SuperAdmin) | Laptop, segunda ventana | Consola SA1–SA5 |

- **Contraseñas:** `laura`, `rebeca` y `diego` usan `SEED_DEMO_PASSWORD`; `admin` usa `SEED_ADMIN_PASSWORD`. Cómo verlas
  y cambiarlas: [`../ACCESOS_Y_CREDENCIALES.md`](../ACCESOS_Y_CREDENCIALES.md). **Nunca las pongas en el *deck*.**
- **Rebeca no puede entrar a la web** (es lectora): su lugar es el celular. Laura y Diego entran al Web Studio.

---

## 2. Montaje en el escenario

| Pantalla | Qué hay abierto | Para qué |
| :--- | :--- | :--- |
| **Proyector = laptop** | Las diapositivas y dos ventanas del navegador: **A** (normal) con `laura` en el Web Studio y **B** (de incógnito) con `admin` en SA1 | Las sesiones no se mezclan porque cada ventana guarda la suya |
| **Celular de Rebeca** | Expo Go con la App, sesión de `rebeca`, duplicado en el proyector (Android: `scrcpy`; iPhone: AirPlay o QuickTime) | Todo lo de "para Rebeca" y el momento en vivo de la preventa |

Dirección web: **https://mangala.miguelhg09.workers.dev** (Web Studio en `/studio`).

---

## 3. Ventana por ventana

### Sección 1 · Gancho (0:00 – 1:10) — Diapositivas

> "Laura tiene 19 años y vive en Tegucigalpa… Rebeca, de 18 años, lee manga en el celular…"

La historia ocurre **antes** de MangaLa (otra plataforma, una página con anuncios): no se muestra la app.
Para ponerles cara en el *deck* puedes usar el perfil de Laura ([`14_w2p_perfil_laura`](./capturas/14_w2p_perfil_laura.png))
y el celular de Rebeca ([`30_m2_inicio_rebeca`](./capturas/30_m2_inicio_rebeca.png)).

> Ojo: en el guion el título de esta sección dice "la historia de **Carlos**", pero la historia es de Laura.

### Sección 2 · El problema (1:10 – 2:20) — Diapositivas

Sin pantallas de la app.

### Sección 3 · La solución (2:20 – 3:20)

| # | Frase | Dispositivo · cuenta | Pantalla y qué tocar | Estado | Captura |
| :---: | :--- | :--- | :--- | :---: | :---: |
| 3.1 | "Para Rebeca, una app… sin anuncios" | Celular · `rebeca` | **M2 Inicio**: arriba "Seguir leyendo · *Cenizas de Copán* · Cap. 4" y las obras publicadas. Cero anuncios | **Real** | [30](./capturas/30_m2_inicio_rebeca.png) |
| 3.2 | "cómoda para leer de noche" | Celular · `rebeca` | Toca **Reanudar en la pág. 6** → **M5 Lector** | **Demo** (el lector muestra texto fijo y aún no aplica su tema OLED) | [35](./capturas/35_m5_lector.png) |
| 3.3 | "sigue funcionando aunque no tenga internet" | Celular · `rebeca` | Pestaña **Pasaporte** → **Abrir bóveda offline (M11)** | **Demo** | [37](./capturas/37_m11_offline.png) |
| 3.4 | "su Pasaporte Lector… presume las historias que descubrió" | Celular · `rebeca` | Pestaña **Pasaporte (M8)**: cuenta, Pase activo y su **Top 4** con *Cenizas* en el #1 | **Real** | [32](./capturas/32_m8_pasaporte.png) |
| 3.5 | "Para Laura, el Web Studio: sube capítulos" | Laptop · `laura` (ventana A) | Menú **Subir Capítulo y Simulador (W5A)**: páginas, sello SHA-256 y vista en celular | **Real** | [11](./capturas/11_w5a_subir_capitulo.png) |
| 3.6 | "ve en qué página exacta se le van los lectores" | Laptop · `laura` | **Dashboard y Retención (W3)**: embudo del cap. 5 con la **caída en la pág. 9** marcada y la alerta | **Real** (los porcentajes vienen de los datos de la historia) | [10](./capturas/10_w3_embudo_laura.png) |
| 3.7 | "y encuentra a su guionista" | Laptop · `laura` | **Duplas, Glosario y Hitos (W7)**: contrato *Smart Split* 60/40 con `@diego_guion` | **Parcial** (se ve la dupla ya formada; **no hay buscador** de guionistas) | [12](./capturas/12_w7_dupla_diego.png) |
| 3.8 | "todo es original, a propósito" | Laptop | Landing **W1**: sello "Plataforma centroamericana · 100 % original · cero publicidad" | **Real** | [01](./capturas/01_w1_landing.png) |

### Sección 4 · El diferenciador: de la comunidad al papel (3:20 – 4:40) — el corazón de la demo

| # | Frase | Dispositivo · cuenta | Pantalla y qué tocar | Estado | Captura |
| :---: | :--- | :--- | :--- | :---: | :---: |
| 4.1 | "Cada mes hay un torneo con ligas separadas. Laura compite en la liga Novatos" | Celular · `rebeca` (o laptop, W1) | Pestaña **Torneo (M3)** → chip **Liga Novatos**: *Cenizas de Copán* #1 con 312 votos verificados | **Real** (fase `torneo`) | [31](./capturas/31_m3_torneo_novatos.png) · [02](./capturas/02_w1_top_torneo.png) |
| 4.2 | "para votar, Rebeca tiene que haber leído de verdad: 75 % y 45 segundos" | Celular · `rebeca` | En **M3** se lee la regla. Desde el lector, **Terminar capítulo · Votar** → **M6** "Certificado de lectura verificada" | Regla **Real** en el servidor (el voto se rechaza sin el 75 % y los 45 s); pantalla M6 **Demo** | [36](./capturas/36_m6_voto.png) |
| 4.3 | "Cenizas de Copán gana." | Laptop · `admin` (ventana B) | **SA3**: tarjeta de la Liga Novatos con *Cenizas* (312 votos · 428 lectores · retención 81 % · rating 4.8) y el botón **Certificar ganador** | **Real** | [21](./capturas/21_sa3_novatos_certificar.png) |
| 4.4 | "Y se abre una preventa del tomo físico, dentro de la app, con una meta de 100 ejemplares." | Celular · `rebeca` | Abre *Cenizas* (**M4**): sello **Ganador del torneo** y la tarjeta **Preventa física · Balam Escrow — 99 / 100** | **Real** (fase `preventa`) | [40](./capturas/40_m4_preventa_99.png) |
| 4.5 | (en vivo) Rebeca reserva la copia 100 | Celular · `rebeca` | **Pre-ordenar mi copia física** → **M10** → escribe "Tegucigalpa" en *Ciudad de entrega* → **Reservar** en "Tomo 1 · Edición Coleccionista — Cenizas de Copán" → confirma. Vuelve a M4: **100 / 100** | **Real** (pago simulado) | [41](./capturas/41_m10_reservar.png) · [42](./capturas/42_m4_preventa_100.png) |
| 4.6 | "Si se llega, la imprenta aliada imprime sin riesgo, porque los libros ya están vendidos." | Laptop · `admin` | **SA1** → bloque **Fideicomiso Balam Escrow · Preventas físicas**: *Cenizas* 100/100 "Fondos retenidos" → **Cerrar y enviar a imprenta** → confirmar → **"Meta alcanzada: en imprenta"** | **Real** | [45](./capturas/45_sa1_preventa_meta.png) · [46](./capturas/46_sa1_en_imprenta.png) |
| 4.7 | "Si no, se devuelve el cien por ciento del dinero." | Laptop · `admin` | En el mismo bloque, *El Último Nahual* va en 86/100: su botón dice **Cerrar y reembolsar** y solo se activa al vencer el plazo (una tarea automática lo hace sola) | **Real** | [46](./capturas/46_sa1_en_imprenta.png) |
| 4.8 | "Laura tiene su primer libro." | Laptop · `laura` | **Tokens, Merch y Billetera (W6)**: la preventa de *Cenizas* aparece en su saldo (Balam Escrow). En la landing, la preventa al 100 % | **Real** | [47](./capturas/47_w6_laura_preventa.png) · [44](./capturas/44_w1_preventa_100.png) |
| 4.9 | "Rebeca puede decir: yo lo descubrí." | Celular · `rebeca` | Pestaña **Pasaporte (M8)**: insignia **Cazatalentos Oficial de Cenizas de Copán** — "Votó por la obra cuando tenía 12 lecturas…" | **Real** | [43](./capturas/43_m8_pasaporte_cazatalentos.png) |
| 4.10 | "Y la editorial deja de apostar a ciegas." | — | Diapositiva (puede llevar la captura del embudo W3 como ejemplo de dato) | **Diapositiva** | [10](./capturas/10_w3_embudo_laura.png) |

> **Por qué hay dos fases:** el torneo (4.1) y la preventa (4.4) no pueden estar abiertos a la vez para la misma obra.
> Recomendado: carga la fase **`preventa`** antes de subir al escenario, muestra 4.1–4.3 con sus capturas en el
> *deck* y haz **en vivo** de 4.4 a 4.9. Si quieren 4.1–4.3 también en vivo: carguen `torneo` antes y, justo en
> "Cenizas de Copán gana", alguien con acceso al Raspberry Pi corre `preventa` (tarda segundos); Rebeca vuelve a
> abrir la obra en M4 y ya aparece la preventa.

### Sección 5 · Mercado y por qué ahora (4:40 – 5:20) — Diapositivas

Sin pantallas de la app.

### Sección 6 · Modelo de negocio (5:20 – 6:15)

| # | Frase | Dispositivo · cuenta | Pantalla | Estado | Captura |
| :---: | :--- | :--- | :--- | :---: | :---: |
| 6.1 | "las Plumas… se compran desde un dólar, con tarjeta de débito, transferencia o Tigo Money" | Celular · `rebeca` | Pestaña **Tokens (M10)**: paquetes en USD y lempiras; **Tarjeta débito / crédito** y **Tigo Money / Kash** | **Real** con diferencias (ver sección 6: Tokens ≠ Plumas, desde $1.99, sin transferencia) | [33](./capturas/33_m10_billetera.png) |
| 6.2 | "El autor se queda con… hasta el 90 % en propinas" | Laptop · `laura` | **W6**: "De dónde viene tu saldo" (capítulos 70/30, propinas 90/10) | **Real** | [13](./capturas/13_w6_finanzas_laura.png) |
| 6.3 | "el Pase Mangala, unos tres dólares al mes… Nunca vende votos." | Celular · `rebeca` | **M10**: "Pase MangaLa activo" ($2.99 al mes en SA4) | **Parcial** (ver sección 6: hoy el Pase **sí** da votos extra y no da Plumas mensuales) | [33](./capturas/33_m10_billetera.png) |
| 6.4 | "una comisión del 15 % por cada tomo vendido en preventa" | Laptop · `admin` | **SA4**: "Comisión de la plataforma en preventa" (hoy **10 %**; se cambia ahí mismo) | **Real** (valor a decidir) | [22](./capturas/22_sa4_precios.png) |
| 6.5 | "Radar Editorial, datos reales… para editoriales" | — | No existe todavía | **Diapositiva** | — |
| 6.6 | (opcional) "¿Cómo ganamos?" | Laptop · `admin` | **SA1**: ingresos brutos vs. comisión de MangaLa por línea de negocio | **Real** | [20](./capturas/20_sa1_ingresos.png) |

### Sección 7 · Cierre y petición (6:15 – 7:00) — Diapositivas

El sello **"Elegido por 100 lectores de MangaLa"** no existe en la app: va como imagen en el *deck*. Para cerrar se
puede dejar en pantalla la preventa en imprenta ([`46`](./capturas/46_sa1_en_imprenta.png)) o el Pasaporte de Rebeca
([`43`](./capturas/43_m8_pasaporte_cazatalentos.png)).

---

## 4. Preparación paso a paso

### Un día antes

1. **Fusionar los Pull Requests** en orden: `feat/admin-sa2-sa5` → `feat/base-backend-dev2` → `feat/demo-pitch`.
   Revisa en [`/api/health`](https://mangala.miguelhg09.workers.dev/api/health) que `deploy.up_to_date` sea `true`.
2. **Cargar la historia** en el Raspberry Pi:
   ```bash
   cd ~/proyectos/MangaLa
   docker compose exec backend python -m app.demo_pitch torneo
   ```
   Debe decir `Historia del pitch lista en fase 'torneo'`. Se puede correr las veces que quieras: no duplica nada.
3. **Probar las tres entradas:** `laura` en la web (ventana A), `admin` en la web (ventana B, incógnito) y `rebeca` en
   el celular. Si alguna contraseña no entra, ver [`ACCESOS_Y_CREDENCIALES.md`](../ACCESOS_Y_CREDENCIALES.md).
4. **Celular:** Expo Go para **SDK 54** y, en la laptop que va al pitch:
   ```bash
   cd mobile
   npm install
   npm run start:tunel     # deja esta terminal abierta TODO el pitch: la App vive en ella
   ```
5. **Ensayo completo** de la sección 3 de este documento. Para repetir el momento en vivo, vuelve a dejar la preventa
   en 99/100 con:
   ```bash
   docker compose exec backend python -m app.demo_pitch preventa
   ```
   Cada ensayo deja un recibo más de Rebeca y una ganancia más de Laura (el dinero nunca se borra de los libros
   contables): es normal.
6. **Decidir en equipo** las diferencias de la sección 6 (por ejemplo, poner la comisión de preventa en 15 % en SA4).

### 30 minutos antes

1. `docker compose exec backend python -m app.demo_pitch preventa` (deja *Cenizas* ganadora y la preventa en 99/100).
2. Ventana A: `laura` en **W3**. Ventana B: `admin` en **SA1**. Celular: `rebeca` en **Inicio**.
3. Celular en "No molestar", brillo alto y pantalla duplicada en el proyector.
4. Laptop conectada a la corriente y con `npm run start:tunel` corriendo.

### Después del pitch

`docker compose exec backend python -m app.demo_pitch torneo` regresa el torneo a "en curso" (la preventa con compras
se queda, porque tiene dinero registrado).

### Probarlo en tu computadora (sin el Raspberry Pi)

```bash
cp .env.example .env                       # llena POSTGRES_PASSWORD, JWT_SECRET y SEED_*_PASSWORD con tus valores
docker compose up -d db backend
docker compose exec backend python -m app.demo_pitch torneo
npm install && MANGALA_API_PROXY=http://localhost:8090 npm run dev   # web en http://localhost:8443
```

Para el celular contra tu backend local: el backend local solo escucha en `127.0.0.1` (por seguridad), así que el celular **no** lo ve por Wi-Fi. Con Android por USB: `adb reverse tcp:8090 tcp:8090` y en `mobile/.env` pon `EXPO_PUBLIC_API_URL=http://localhost:8090`. Si no, usa el servidor compartido (lo normal: no hay que configurar nada).
En tu computadora sí puedes empezar de cero con `docker compose down -v` (borra **solo tu base local**).
**En el Raspberry Pi nunca uses `down -v`:** borraría la base de producción.

---

## 5. Plan B

| Si pasa esto… | Haz esto |
| :--- | :--- |
| No hay internet en el lugar | Usa las capturas de [`capturas/`](./capturas/) en el *deck*, en el mismo orden de la sección 3. Comparte internet desde un celular si se puede |
| La web abre pero no hay datos | Revisa [`/api/health`](https://mangala.miguelhg09.workers.dev/api/health). Si el Raspberry Pi no responde, sigue con las capturas |
| La App no abre en Expo Go | Revisa que `npm run start:tunel` siga corriendo; si no, capturas 40 → 41 → 42 → 43 |
| La reserva falla en el celular | Di "la reserva se confirma con Tigo Money" y muestra 41 y 42; el admin igual puede cerrar la campaña en SA1 cuando llegue a 100 |
| Alguien tocó la cuenta de Rebeca | `docker compose exec backend python -m app.demo_pitch preventa` (tarda segundos) |

---

## 6. Diferencias entre el guion y la app (decidir en equipo)

| Tema | El guion dice | La app hoy | Opciones |
| :--- | :--- | :--- | :--- |
| Moneda | **Plumas** | **Tokens** en todas las pantallas | Cambiar el texto en la app (web y móvil) o decir "Tokens" en el pitch |
| Precio mínimo | "desde un dólar" | Paquete más barato: **$1.99** (60 Tokens) | Cambiar el paquete en **SA4** o decir "desde $1.99" |
| Formas de pago | Tarjeta de débito, **transferencia** o Tigo Money | Tarjeta (débito/crédito) y Tigo Money / Kash. **No hay transferencia** | Agregar el método (Miguel) o quitarlo del guion |
| Pase Mangala | Plumas mensuales + descargas ilimitadas. "**Nunca vende votos**" | Da **+3 votos al mes** (`PASS_EXTRA_VOTES`) y **no** da Plumas mensuales | Poner `PASS_EXTRA_VOTES` en 0 y agregar el bono mensual, o cambiar el guion. **Es la más importante:** contradice el mensaje del torneo |
| Comisión de preventa | **15 %** | **10 %** (`PLATFORM_PRESALE_FEE_PCT`) | Cambiarlo en **SA4** (un minuto) |
| Radar Editorial | Cuarta fuente de ingreso | No existe | Diapositiva / hoja de ruta |
| "Encuentra a su guionista" | Buscar guionista | Solo la dupla ya formada (*Smart Split*) y el distintivo "abierto a dupla" | Hoja de ruta, o un filtro "abierto a dupla" en el buscador (M7/W7) |
| Sello "Elegido por 100 lectores" | En el tomo impreso | No existe en la app | Imagen en el *deck* |
| Calificación en M4 | — | M4 dice "5.0 ★ (1 lector)" porque solo cuenta reseñas escritas (en la historia solo escribió Rebeca), mientras el torneo dice 428 lectores | No acercar esa parte en vivo, o sembrar más reseñas |
| Título de la sección 1 | "la historia de Carlos" | — | Corregir a "la historia de Laura" |

Coinciden con el guion: lectura gratis, sin anuncios, Pase ~$3 (hoy $2.99), propinas 90/10, regla 75 % + 45 s,
ligas separadas, meta de 100 copias y reembolso del 100 %.

---

## 7. Qué falta para que todo sea en vivo

| Ventana | Hoy | Quién | Qué falta |
| :--- | :---: | :--- | :--- |
| M5 Lector (3.2) | Demo | Sofía | Lector con el capítulo real y el tema OLED de la cuenta (el backend ya lo da: HU-20 / HU-22) |
| M6 Voto (4.2) | Demo | Sofía + Abraham | Pantalla real (el backend del voto ya existe) y voto ligado al torneo (HU-23) |
| M11 Bóveda offline (3.3) | Demo | Abraham + Sofía | Descargas cifradas (HU-33) |
| M9 Perfil del autor | Demo | Abraham + Sofía | Perfil público con obras (HU-32). Hoy muestra un autor fijo, por eso **no se usa en el guion** ([38](./capturas/38_m9_perfil_laura.png)) |
| W7 buscar guionista (3.7) | Parcial | Abraham + Hugo | Si el equipo decide mostrarlo |

Si algo de esto no llega a tiempo, se muestra con su captura: todas las ventanas del guion ya tienen una.

---

### Cómo se generaron las capturas

Con la base local, la historia cargada (`torneo` y luego `preventa`), la web (1440 × 900) y la App exportada para
navegador (390 × 844), siguiendo exactamente los pasos de la sección 3. Si cambian las pantallas antes del pitch,
vuelve a tomarlas siguiendo la misma tabla.
