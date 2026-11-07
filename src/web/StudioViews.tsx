/**
 * FRONTEND WEB EXCLUSIVO — MANGALA WEB STUDIO (VISTAS W1, W3, W4, W5A, W6, W7)
 * Desplegado en Cloudflare Workers (https://mangala.miguelhg09.workers.dev).
 * - W1: Landing Page Comercial + Showcase Torneo + QR hacia App Móvil (Expo)
 * - W2: Login Unificado (en src/admin/SuperAdmin.tsx)
 * - W3: Dashboard de Analítica y Embudo de Retención Página por Página (01-18)
 * - W4: Creación de Ficha de Obra Original, Categorías y #Tags
 * - W5A: Subida de Capítulo WebP (Cero PDF), Sello SHA-256 y Simulador Móvil
 * - W6: Centro Financiero del Mangala (Tokens 70%, Propinas 90%, Balam Escrow y Retiros)
 * - W7: Contratos Smart Split de Dupla Creativa, Glosario sin Spoilers y Pausa Ética
 */
import { useState } from "react";
import { Badge, Balam, Button, Cover, Icon, Logo, Toast } from "../components/ui";
import type { SuperAdminTab } from "../admin/SuperAdmin";

export type WebView = "W1" | "W2" | "W3" | "W4" | "W5A" | "W6" | "W7" | SuperAdminTab;

function StudioSidebar({
  active,
  go,
}: {
  active: "analytics" | "works" | "upload" | "finance" | "collab";
  go: (v: WebView) => void;
}) {
  return (
    <aside className="studio-sidebar">
      <div className="studio-brand">
        <Balam size={38} />
        <div>
          <Logo compact />
          <small>WEB STUDIO</small>
        </div>
      </div>
      <div className="author-mini">
        <span>CH</span>
        <div>
          <b>@carlos_hn [HN]</b>
          <small>
            <Icon name="check" size={12} /> Mangala Verificado
          </small>
        </div>
      </div>
      <nav>
        <button className={active === "analytics" ? "active" : ""} onClick={() => go("W3")}>
          <Icon name="bar-chart" />
          <span>Dashboard y Retención</span>
        </button>
        <button className={active === "works" ? "active" : ""} onClick={() => go("W4")}>
          <Icon name="book" />
          <span>Mis Obras y #Tags</span>
        </button>
        <button className={active === "upload" ? "active" : ""} onClick={() => go("W5A")}>
          <Icon name="upload" />
          <span>
            Subir Capítulo
            <br />y Simulador
          </span>
        </button>
        <button className={active === "finance" ? "active" : ""} onClick={() => go("W6")}>
          <Icon name="wallet" />
          <span>Tokens, Merch y Billetera</span>
        </button>
        <button className={active === "collab" ? "active" : ""} onClick={() => go("W7")}>
          <Icon name="users" />
          <span>Duplas, Glosario y Hiatus</span>
        </button>
      </nav>
      <div style={{ marginTop: "auto", display: "flex", flexDirection: "column", gap: "8px" }}>
        <button className="back-web" onClick={() => go("SA1")}>
          <Icon name="shield" size={14} /> Consola SuperAdmin (SA1)
        </button>
        <button className="back-web" onClick={() => go("W1")}>
          ← Volver a la Web Principal
        </button>
      </div>
    </aside>
  );
}

function QR() {
  const cells = [
    0, 1, 2, 3, 4, 6, 8, 9, 10, 11, 12, 14, 16, 18, 20, 22, 24, 25, 26, 27, 28, 30, 32, 34, 36, 38,
    40, 42, 44, 46, 48, 49, 50, 51, 52, 56, 58, 60, 62, 64, 66, 68, 70, 72, 74, 76, 78, 80, 81, 82,
    83, 84, 88, 90, 92, 94, 96, 98, 100, 102, 104, 106, 108, 110, 112, 114, 116, 118, 120,
  ];
  return (
    <div className="qr">
      {Array.from({ length: 121 }).map((_, i) => (
        <i className={cells.includes(i) || (i * 7 + (i % 5)) % 13 < 4 ? "dark" : ""} key={i} />
      ))}
    </div>
  );
}

function W1({ goMobile, go }: { goMobile: () => void; go: (v: WebView) => void }) {
  return (
    <div className="web-page landing">
      <header className="web-nav">
        <div className="web-logo">
          <Balam size={42} />
          <Logo />
          <Badge tone="dark">[HN] Honduras</Badge>
        </div>
        <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
          <Button gold onClick={() => go("SA1")}>
            <Icon name="shield" size={15} /> Consola SuperAdmin (SA1)
          </Button>
          <Button onClick={() => go("W2")}>Entrar a Mangala Web Studio →</Button>
        </div>
      </header>
      <main>
        <section className="landing-hero">
          <div className="hero-copy">
            <Badge tone="gold">PLATAFORMA CENTROAMERICANA · 100% ORIGINAL · CERO PUBLICIDAD</Badge>
            <p className="overline">HISTORIAS NUESTRAS. LECTURAS QUE CUENTAN.</p>
            <h1>
              El manga que nace aquí.
              <br />
              <em>De la pantalla al papel.</em>
            </h1>
            <p className="lead">
              Lee mangas y novelas ligeras originales en español, valida tu voto con lectura real y
              lleva a las obras ganadoras directo a imprenta.
            </p>
            <div className="reader-conversion">
              <Button primary onClick={goMobile}>
                Descargar App para Lectores <span>iOS / Android →</span>
              </Button>
              <div className="qr-card">
                <QR />
                <span>
                  <b>Acceso instantáneo</b>Escanea para instalar la App Móvil
                </span>
              </div>
            </div>
            <div className="trust-row">
              <span>
                <Icon name="shield" /> Proof-of-Read auditado
              </span>
              <span>
                <Icon name="book" /> Obras 100% originales
              </span>
              <span>
                <Icon name="lock" /> Preventa en Escrow
              </span>
            </div>
          </div>
          <div className="live-showcase">
            <div className="showcase-head">
              <div>
                <small>EN VIVO · OCTUBRE</small>
                <h2>Torneo Mensual</h2>
              </div>
              <Badge>06d 14h</Badge>
            </div>
            <div className="featured-work">
              <Cover />
              <div>
                <Badge tone="gold">#1 · LIGA NOVATOS</Badge>
                <h3>El Último Nahual</h3>
                <p>
                  @carlos_hn <span>[HN]</span>
                </p>
                <div className="metric-row">
                  <div>
                    <strong>89%</strong>
                    <small>Retención</small>
                  </div>
                  <div>
                    <strong>142</strong>
                    <small>Lectores verificados</small>
                  </div>
                </div>
                <div className="show-progress">
                  <span>
                    <b>Preventa Tomo #1</b>
                    <b>86/100</b>
                  </span>
                  <div className="progress gold">
                    <i style={{ width: "86%" }} />
                  </div>
                  <small>Copias reservadas en Escrow</small>
                </div>
              </div>
            </div>
            <div className="showcase-foot">
              <Icon name="shield" />
              <span>Ranking certificado por lectura real, no por clics.</span>
            </div>
          </div>
        </section>
        <section className="creator-section">
          <div className="creator-title">
            <small>PARA QUIENES CREAN</small>
            <h2>¿Eres Mangala o Escritor de Novelas Ligeras?</h2>
            <p>
              Publica, mide el impacto real de tus capítulos y convierte a tus lectores en el primer
              tiraje de tu obra.
            </p>
          </div>
          <div className="benefit-grid">
            <article>
              <span>01</span>
              <h3>100% Derechos Tuyos</h3>
              <p>Conservas tu propiedad intelectual y el 90% neto de preventas y propinas.</p>
            </article>
            <article>
              <span>02</span>
              <h3>Liga Novatos Justa</h3>
              <p>Boost de 48h para cada estreno y votos auditados con Proof-of-Read.</p>
            </article>
            <article>
              <span>03</span>
              <h3>Impresión Garantizada</h3>
              <p>Tiraje físico financiado al alcanzar 100 copias en preventa.</p>
            </article>
          </div>
          <Button onClick={() => go("W2")}>Publicar mi Obra en Mangala Web Studio →</Button>
        </section>
      </main>
      <footer className="web-footer">
        <div>
          <Logo compact />
          <span>El manga que nace aquí.</span>
        </div>
        <button onClick={() => go("W2")}>Acceso Mangalas →</button>
        <span>Hecho en [HN] Honduras para Centroamérica.</span>
      </footer>
    </div>
  );
}

function Field({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <label className="web-field">
      <span>{label}</span>
      <input value={value} readOnly />
      {note && <small>{note}</small>}
    </label>
  );
}

function W2({ go }: { go: (v: WebView) => void }) {
  const [showPassword, setShowPassword] = useState(false);
  return (
    <div className="web-page studio-login">
      <header className="studio-subhead">
        <Button onClick={() => go("W1")}>← Volver a la Página Principal</Button>
        <div>
          <Balam size={34} />
          <Logo compact />
          <span>Web Studio</span>
        </div>
        <Badge>Paso 1 de 3 · Activación de Creador</Badge>
      </header>
      <main className="login-main">
        <div className="login-heading">
          <small>BIENVENIDO, CREADOR</small>
          <h1>Activa tu perfil Mangala</h1>
          <p>Una cuenta verificada protege tus obras, tu comunidad y tus regalías.</p>
        </div>
        <section className="card login-card">
          <div className="login-column">
            <div className="column-title">
              <span>01</span>
              <div>
                <h2>Cuenta unificada</h2>
                <p>Identidad y candado anti-bots</p>
              </div>
            </div>
            <label className="web-field icon-field">
              <span>Correo electrónico</span>
              <span>
                <Icon name="mail" size={17} />
                <input value="carlos.mangala@studio.hn" readOnly />
              </span>
            </label>
            <label className="web-field icon-field">
              <span>Contraseña segura</span>
              <span>
                <Icon name="key" size={17} />
                <input type={showPassword ? "text" : "password"} value="MangalaStudio!" readOnly />
                <button onClick={() => setShowPassword((v) => !v)}>
                  <Icon name={showPassword ? "eye-off" : "eye"} size={17} />
                </button>
              </span>
            </label>
            <div className="two-fields">
              <Field
                label="Fecha de nacimiento"
                value="20 / 08 / 2001"
                note="Mayor de 16 años · Verificado e inmutable"
              />
              <Field label="País" value="[HN] Honduras" />
            </div>
            <Field
              label="Teléfono verificado por SMS / OTP"
              value="+504 9988-7766 · Código Verificado ✓"
              note="Candado: 1 teléfono = 1 cuenta"
            />
          </div>
          <div className="login-column">
            <div className="column-title">
              <span>02</span>
              <div>
                <h2>Perfil público Mangala</h2>
                <p>Así te conocerán tus lectores</p>
              </div>
            </div>
            <Field label="Pseudónimo público" value="@carlos_hn" />
            <label className="web-field">
              <span>Rol creativo</span>
              <select defaultValue="integral">
                <option value="integral">Autor Integral: Guion + Ilustración</option>
                <option>Ilustrador de Manga</option>
                <option>Escritor de Novela Ligera</option>
              </select>
            </label>
            <Field
              label="Cuenta local para regalías"
              value="Banco Atlántida / BAC Honduras — HNL / USD"
            />
            <label className="oath">
              <input type="checkbox" defaultChecked />
              <span>
                <b>DECLARACIÓN JURADA DE AUTORÍA ORIGINAL</b>Confirmo bajo juramento que poseo el
                100% de los derechos de esta obra y que NO es un fanfic ni infringe propiedad
                intelectual de terceros.
              </span>
            </label>
          </div>
          <div className="login-action">
            <span>
              <Icon name="lock" /> Tus datos se cifran y nunca se muestran públicamente.
            </span>
            <Button primary onClick={() => go("W4")}>
              Activar mi Web Studio y Crear Obra →
            </Button>
          </div>
        </section>
      </main>
    </div>
  );
}

function WorkForm() {
  const [format, setFormat] = useState("Manga / Cómic");
  const [direction, setDirection] = useState("Oriental RTL");
  const [rating, setRating] = useState("+16 Seinen");
  const [tags, setTags] = useState(["#MitologíaMaya", "#Nahual", "#Copán", "#Acción"]);
  const allTags = [
    "#MitologíaMaya",
    "#Nahual",
    "#Copán",
    "#Acción",
    "#FantasíaÉpica",
    "#FolkloreHN",
  ];
  return (
    <div className="work-form">
      <Field label="Título de la obra" value="El Último Nahual" />
      <label className="segment-label">FORMATO</label>
      <div className="segments">
        {["Manga / Cómic", "Webtoon Vertical", "Novela Ligera"].map((value) => (
          <button
            key={value}
            className={format === value ? "active" : ""}
            onClick={() => setFormat(value)}
          >
            {value}
          </button>
        ))}
      </div>
      <div className="form-row">
        <div>
          <label className="segment-label">SENTIDO DE LECTURA</label>
          <div className="segments">
            {["Oriental RTL", "Occidental LTR"].map((value) => (
              <button
                key={value}
                className={direction === value ? "active" : ""}
                onClick={() => setDirection(value)}
              >
                {value}
              </button>
            ))}
          </div>
        </div>
        <div>
          <label className="segment-label">CLASIFICACIÓN</label>
          <div className="segments">
            {["ATP", "+13", "+16 Seinen"].map((value) => (
              <button
                key={value}
                className={rating === value ? "active" : ""}
                onClick={() => setRating(value)}
              >
                {value}
              </button>
            ))}
          </div>
          <small className="warning">Contenido +18 NSFW no permitido</small>
        </div>
      </div>
      <Field
        label="Género principal"
        value="Fantasía Mesoamericana / Seinen +16"
        note="Se congela 7 días antes del cierre del torneo"
      />
      <div className="tag-editor">
        <label>
          <Icon name="tag" size={16} /> Etiquetas temáticas (#Tags de búsqueda)
        </label>
        <div className="tag-row">
          {allTags.map((tag) => (
            <button
              key={tag}
              className={tags.includes(tag) ? "active" : ""}
              onClick={() =>
                setTags((current) =>
                  current.includes(tag)
                    ? current.filter((item) => item !== tag)
                    : [...current, tag],
                )
              }
            >
              <Icon name="tag" size={12} />
              {tag}
            </button>
          ))}
          <button
            onClick={() =>
              setTags((current) =>
                current.includes("#LeyendasCA") ? current : [...current, "#LeyendasCA"],
              )
            }
          >
            + Añadir #Tag
          </button>
        </div>
      </div>
      <label className="web-field">
        <span>Sinopsis</span>
        <textarea
          readOnly
          value="En las ruinas de Copán, un joven descubre que el último guardián nahual vive en su sombra. Despertarlo puede salvar su pueblo o liberar un poder ancestral."
        />
      </label>
      <label className="tournament-switch">
        <input type="checkbox" defaultChecked />
        <i />
        <span>
          <b>Inscribir obra automáticamente en el Torneo Mensual</b>Liga Novatos · Octubre
        </span>
      </label>
    </div>
  );
}

function W4({ go }: { go: (v: WebView) => void }) {
  return (
    <div className="web-page studio-layout">
      <StudioSidebar active="works" go={go} />
      <main className="studio-main">
        <header className="workspace-head">
          <div>
            <button onClick={() => go("W2")}>← Volver a Perfil Mangala</button>
            <h1>Crear Ficha de Obra Original</h1>
            <Badge>Propiedad Intelectual 100% del Mangala</Badge>
          </div>
          <Button disabled>+ Nuevo Capítulo</Button>
        </header>
        <section className="card work-editor">
          <div className="cover-column">
            <div className="editor-cover">
              <Cover />
              <div className="cover-status">
                <Icon name="check" />
                WebP Optimizado · Ratio 2:3 OK
              </div>
            </div>
            <Button>
              <Icon name="upload" /> Reemplazar portada
            </Button>
            <small>Recomendado: 1600 × 2400 px · Máx. 8 MB</small>
          </div>
          <WorkForm />
        </section>
        <div className="workspace-actions">
          <span>Último guardado: Hoy, 10:42 AM</span>
          <Button>Guardar Borrador</Button>
          <Button primary onClick={() => go("W5A")}>
            Guardar Ficha y Subir Capítulo →
          </Button>
        </div>
      </main>
    </div>
  );
}

function UploadMode({ mode }: { mode: "manga" | "novel" }) {
  if (mode === "novel")
    return (
      <div className="novel-editor">
        <div className="editor-tools">
          H1 &nbsp; H2 &nbsp; <b>B</b> &nbsp; <i>I</i> &nbsp; “ Cita ”
        </div>
        <textarea
          defaultValue={
            "La noche había caído sobre Copán, pero las piedras no dormían.\n\nCarlos apoyó la palma sobre el glifo. Un pulso tibio atravesó el jade...\n\n—El jade ancestral aún late bajo las piedras de Copán."
          }
        />
        <small>682 palabras · 4 min de lectura estimada</small>
      </div>
    );
  const pages = ["Portada", "Templo", "Invocación", "Nahual"];
  return (
    <>
      <div className="dropzone">
        <Icon name="upload" size={32} />
        <h3>Arrastra aquí tus páginas</h3>
        <p>JPG, PNG o WebP · Hasta 60 páginas por capítulo</p>
        <Button>Seleccionar archivos</Button>
      </div>
      <div className="pdf-warning">
        <Icon name="alert-triangle" size={18} />
        <strong>PDF BLOQUEADO</strong>
        <span>
          Garantizamos lectura móvil fluida, compresión WebP y telemetría página por página.
        </span>
      </div>
      <div className="page-grid">
        {pages.map((p, i) => (
          <div key={p}>
            <div className={`page-thumb art-${i}`}>
              <span>{String(i + 1).padStart(2, "0")}</span>
            </div>
            <b>
              #{String(i + 1).padStart(2, "0")} {p}
            </b>
            <small>WebP OK · {(1.2 + i / 10).toFixed(1)} MB</small>
          </div>
        ))}
      </div>
    </>
  );
}

function W5({ go, goMobile }: { go: (v: WebView) => void; goMobile: () => void }) {
  const [mode, setMode] = useState<"manga" | "novel">("manga");
  const [published, setPublished] = useState(false);
  return (
    <div className="web-page studio-layout">
      <StudioSidebar active="upload" go={go} />
      <main className="studio-main upload-main">
        <header className="workspace-head upload-head">
          <div>
            <button onClick={() => go("W4")}>← Volver a Ficha de Obra</button>
            <h1>Subida del Capítulo 4</h1>
            <p>El Último Nahual · El Despertar del Jaguar</p>
          </div>
          <div className="upload-head-controls">
            <div className="segments">
              <button className={mode === "manga" ? "active" : ""} onClick={() => setMode("manga")}>
                Modo Manga · Lote WebP
              </button>
              <button className={mode === "novel" ? "active" : ""} onClick={() => setMode("novel")}>
                Novela Ligera · Texto
              </button>
            </div>
            <Badge>✓ Sello SHA-256 de Autoría Generado</Badge>
          </div>
        </header>
        <div className="upload-grid">
          <section className="card upload-panel">
            <div className="panel-title">
              <div>
                <small>CONTENIDO DEL CAPÍTULO</small>
                <h2>
                  {mode === "manga" ? "Páginas y orden de lectura" : "Editor de novela ligera"}
                </h2>
              </div>
              <span>{mode === "manga" ? "4 / 60 páginas" : "Borrador activo"}</span>
            </div>
            <UploadMode mode={mode} />
            <label className="web-field note-field">
              <span>Nota del Mangala al final del capítulo</span>
              <input value="Gracias por leer. El jade apenas empieza a despertar." readOnly />
            </label>
          </section>
          <section className="card simulator-panel">
            <div className="panel-title">
              <div>
                <small>SIMULADOR EN TIEMPO REAL</small>
                <h2>Vista en App Móvil</h2>
              </div>
              <span className="live-dot">● EN VIVO</span>
            </div>
            <div className="phone-preview">
              <div className="phone-speaker" />
              <div className="preview-top">
                El Último Nahual <span>18/18</span>
              </div>
              {mode === "manga" ? (
                <div className="preview-art">
                  <div className="preview-moon" />
                  <div className="preview-jaguar" />
                  <p>¡El jade ancestral aún late!</p>
                </div>
              ) : (
                <div className="preview-novel">
                  <small>CAPÍTULO CUATRO</small>
                  <h3>El despertar del jaguar</h3>
                  <p>La noche había caído sobre Copán, pero las piedras no dormían...</p>
                </div>
              )}
              <div className="preview-bottom">100% recorrido</div>
            </div>
            <label className="guide-switch">
              <input type="checkbox" defaultChecked />
              <i />
              <span>Guía de Legibilidad de Globos</span>
            </label>
            <div className="segments">
              <button className="active">Vertical Webtoon</button>
              <button>Paginado RTL</button>
            </div>
          </section>
        </div>
        <div className="workspace-actions">
          <span>
            <Icon name="shield" /> Timestamp y hash listos para publicación
          </span>
          <Button>Guardar Borrador con Timestamp</Button>
          <Button primary onClick={() => setPublished(true)}>
            Publicar Capítulo en la App Móvil →
          </Button>
        </div>
        {published && (
          <div className="modal-backdrop">
            <div className="publish-modal">
              <div className="success-ring">
                <Icon name="check" size={40} />
              </div>
              <Badge>PUBLICACIÓN CERTIFICADA</Badge>
              <h2>¡Capítulo 4 publicado con éxito!</h2>
              <p>
                Tu capítulo ya está disponible para lectores. El sello SHA-256 de autoría fue
                generado y guardado.
              </p>
              <div className="hash">
                <span>SELLO DE AUTORÍA</span>
                <code>9f86d081...b0f00a08</code>
              </div>
              <Button
                className="full"
                onClick={() => {
                  setPublished(false);
                  go("W4");
                }}
              >
                Ir a Mis Obras y Ficha →
              </Button>
              <Button className="full" onClick={goMobile}>
                Ver en App Móvil →
              </Button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function W3({ go }: { go: (v: WebView) => void }) {
  const [featured, setFeatured] = useState(false);
  const retention = [100, 98, 97, 96, 94, 93, 91, 91, 85, 88, 90, 89, 88, 87, 88, 89, 89, 89];
  return (
    <div className="web-page studio-layout">
      <StudioSidebar active="analytics" go={go} />
      <main className="studio-main dashboard-main">
        <header className="workspace-head">
          <div>
            <button>Dashboard editorial</button>
            <h1>Rendimiento de El Último Nahual</h1>
            <Badge>Datos Proof-of-Read · Octubre</Badge>
          </div>
          <Button>Últimos 30 días</Button>
        </header>
        <div className="kpi-grid">
          {[
            ["Lecturas Verificadas", "1,840", "+24% esta semana · Boost 48h", "eye"],
            ["Retención Oficial", "89.2%", "Promedio: 1m 08s por capítulo", "bar-chart"],
            [
              "Desbloqueos con Tokens y Votos",
              "142 Votos",
              "Proof-of-Read · capítulos leídos",
              "coins",
            ],
            ["Pre-orden Ganador + Merch", "86 / 100", "$1,412.00 USD en Escrow + Merch", "package"],
          ].map(([label, value, note, icon], i) => (
            <article className={`card kpi-card kpi-${i}`} key={label}>
              <Icon name={icon} />
              <small>{label}</small>
              <strong>{value}</strong>
              <span>{note}</span>
            </article>
          ))}
        </div>
        <div className="analytics-grid">
          <section className="card retention-panel">
            <div className="panel-title">
              <div>
                <small>CAPÍTULO 4 · PÁGINAS 01–18</small>
                <h2>Embudo de Retención Página por Página</h2>
              </div>
              <Badge>89.2% PROMEDIO</Badge>
            </div>
            <div className="retention-chart">
              {retention.map((value, i) => (
                <div key={i} className={i === 8 ? "drop" : ""}>
                  <span>{value}%</span>
                  <i style={{ height: `${value}%` }} />
                  <small>{String(i + 1).padStart(2, "0")}</small>
                </div>
              ))}
            </div>
            <div className="drop-alert">
              <Icon name="alert-triangle" />
              <span>
                <b>Alerta de Caída · -6% en Pág. 09</b>Exceso de texto detectado en globo de diálogo
                · Revisar en Simulador Móvil.
              </span>
              <Button onClick={() => go("W5A")}>Abrir Simulador</Button>
            </div>
          </section>
          <section className="card reader-reviews">
            <div className="panel-title">
              <div>
                <small>FEEDBACK CERTIFICADO</small>
                <h2>Reseñas de Lectores</h2>
              </div>
              <Icon name="lock" />
            </div>
            <article>
              <div>
                <span className="avatar">MH</span>
                <b>@marco_hn [HN]</b>
                <strong>5.0 ★</strong>
              </div>
              <p>
                La secuencia del templo tiene un ritmo increíble. Se siente una historia nuestra.
              </p>
              <small>
                <Icon name="check" size={13} /> Inmutable · lectura 100%
              </small>
              <Button gold={featured} onClick={() => setFeatured(true)}>
                <Icon name="heart" />
                {featured ? "Destacada por el Mangala" : "Destacar como Mangala"}
              </Button>
            </article>
            <article>
              <div>
                <span className="avatar">EG</span>
                <b>@elena_gt [GT]</b>
                <strong>4.5 ★</strong>
              </div>
              <p>Gran atmósfera y uso del folklore regional.</p>
              <small>
                <Icon name="check" size={13} /> Inmutable · lectura 100%
              </small>
            </article>
          </section>
        </div>
        <div className="workspace-actions">
          <span>Actualizado hace 2 minutos</span>
          <Button>Exportar Reporte Editorial</Button>
          <Button primary onClick={() => go("W6")}>
            Ir a Finanzas, Tokens y Merch →
          </Button>
        </div>
      </main>
    </div>
  );
}

function W6({ go }: { go: (v: WebView) => void }) {
  const [withdrawn, setWithdrawn] = useState(false);
  return (
    <div className="web-page studio-layout">
      <StudioSidebar active="finance" go={go} />
      <main className="studio-main finance-main">
        <header className="workspace-head">
          <div>
            <button>Centro financiero</button>
            <h1>Tokens, Merch y Billetera</h1>
            <Badge tone="gold">Liquidación local · [HN] Honduras</Badge>
          </div>
          <Button>
            <Icon name="wallet" /> Historial de movimientos
          </Button>
        </header>
        <div className="finance-kpis">
          {[
            [
              "Saldo Disponible para Retiro",
              "$428.50 USD",
              "L. 10,626 HNL · Tokens + Propinas + Merch liquidado",
              "wallet",
            ],
            [
              "Ingresos por Tokens",
              "70% Neto al Mangala",
              "15 Tokens por capítulo · Habilita voto del lector",
              "coins",
            ],
            [
              "Pre-orden Ganador + Merch",
              "$1,032.00 en Escrow",
              "86/100 copias · 90% neto al alcanzar la meta",
              "package",
            ],
          ].map(([label, value, note, icon], i) => (
            <article className={`card finance-kpi finance-${i}`} key={label}>
              <Icon name={icon} />
              <small>{label}</small>
              <strong>{value}</strong>
              <span>{note}</span>
            </article>
          ))}
        </div>
        <div className="finance-grid">
          <section className="card token-config">
            <div className="panel-title">
              <div>
                <small>MONETIZACIÓN EDITORIAL</small>
                <h2>Capítulos por Tokens y Merch Oficial</h2>
              </div>
              <Icon name="coins" />
            </div>
            {[
              [
                "Cap. 5: La Sombra de Copán",
                "Desbloqueo con 15 Tokens ACTIVO · Habilita voto Proof-of-Read",
                true,
              ],
              [
                "Cap. 4: El Despertar del Jaguar",
                "15 Tokens · 142 lecturas con voto verificado",
                true,
              ],
              ["Cap. 1 al Cap. 3", "Gratuitos de entrada · Captación de lectores", false],
            ].map(([title, note, active]) => (
              <div className="chapter-setting" key={String(title)}>
                <span>
                  <b>{title}</b>
                  <small>{note}</small>
                </span>
                <i className={active ? "on" : ""} />
              </div>
            ))}
            <div className="merch-sales">
              <h3>
                <Icon name="shopping-bag" /> Ventas de Merch Oficial
              </h3>
              <div>
                <span>Camiseta Balam Nahual</span>
                <b>18 vendidas · $324 USD</b>
              </div>
              <div>
                <span>Póster A3 Copán + Separador</span>
                <b>24 vendidos · $192 USD</b>
              </div>
            </div>
          </section>
          <section className="card pro-bank">
            <div className="panel-title">
              <div>
                <small>CRECIMIENTO Y RETIRO</small>
                <h2>Plan Mangala Pro · $4.99/mes</h2>
              </div>
              <Icon name="wallet" />
            </div>
            <div className="ethical-note">
              <Icon name="shield" />
              <span>
                <b>Ventaja creativa, nunca competitiva</b>Mangala Pro otorga analíticas avanzadas y
                Split Pay de co-autoría, pero NUNCA da ventaja ni votos en el Torneo Mensual.
              </span>
            </div>
            <div className="bank-account">
              <small>CUENTA BANCARIA DESTINO</small>
              <h3>Banco Atlántida / BAC Credomatic</h3>
              <p>Honduras · Cuenta verificada a nombre de Carlos M. [HN]</p>
              <Badge>Cuenta verificada</Badge>
            </div>
            <div className="withdraw-summary">
              <span>Disponible ahora</span>
              <strong>$428.50 USD</strong>
              <small>L. 10,626 HNL · Comisión local $0.00</small>
            </div>
          </section>
        </div>
        <div className="workspace-actions">
          <span>
            <Icon name="shield" /> Retiro cifrado y trazable
          </span>
          <Button onClick={() => go("W7")}>Configurar Split Pay de Dupla Creativa</Button>
          <Button primary onClick={() => setWithdrawn(true)}>
            Solicitar Retiro a Banco Local HN ($428.50) →
          </Button>
        </div>
        {withdrawn && (
          <div className="modal-backdrop">
            <div className="publish-modal">
              <div className="success-ring">
                <Icon name="check" size={38} />
              </div>
              <Badge>TRANSFERENCIA SOLICITADA</Badge>
              <h2>Retiro bancario en proceso</h2>
              <p>
                Folio #ML-HN-42850 · Banco Atlántida / BAC · Llegada estimada: 1–2 días hábiles.
              </p>
              <Button className="full" onClick={() => setWithdrawn(false)}>
                Cerrar comprobante
              </Button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function W7({ go, goMobile }: { go: (v: WebView) => void; goMobile: () => void }) {
  const [split, setSplit] = useState<"50" | "60">("60");
  const [hiatus, setHiatus] = useState(false);
  const [saved, setSaved] = useState(false);
  return (
    <div className="web-page studio-layout">
      <StudioSidebar active="collab" go={go} />
      <main className="studio-main collab-main">
        <header className="workspace-head collab-head">
          <div>
            <button onClick={() => go("W4")}>← Volver a Ficha de Obra</button>
            <h1>Duplas Creativas, Glosario y Estado de Obra</h1>
            <Badge>Contratos Automáticos de Co-Autoría</Badge>
          </div>
          <div className="collab-summary">
            <Icon name="users" />
            <span>
              <b>El Último Nahual</b>Equipo creativo verificado
            </span>
          </div>
        </header>
        <div className="collab-grid">
          <section className="card split-panel">
            <div className="panel-title">
              <div>
                <small>SMART SPLIT AUTOMÁTICO</small>
                <h2>Contrato de Dupla Creativa</h2>
              </div>
              <Icon name="users" />
            </div>
            <p>
              Asocia un co-autor registrado para dividir automáticamente en tiempo real cada ingreso
              por Tokens, Propinas, Merch Oficial y Pre-orden Física.
            </p>
            <label className="segment-label">DISTRIBUCIÓN DE REGALÍAS NETAS</label>
            <div className="segments">
              <button className={split === "50" ? "active" : ""} onClick={() => setSplit("50")}>
                50% / 50%
              </button>
              <button className={split === "60" ? "active" : ""} onClick={() => setSplit("60")}>
                60% / 40%
              </button>
            </div>
            <div className="split-person">
              <span className="author-avatar-small">CH</span>
              <div>
                <b>Autor Principal</b>
                <small>Ilustrador / Creador · @carlos_hn [HN]</small>
              </div>
              <strong>{split}%</strong>
            </div>
            <div className="split-person">
              <span className="author-avatar-small guest">EG</span>
              <div>
                <b>Co-Autora Invitada</b>
                <small>Guionista / Lore · @elena_gt [GT]</small>
              </div>
              <strong>{split === "60" ? "40" : "50"}%</strong>
            </div>
            <div className="contract-status">
              <Icon name="check" />
              <span>
                <b>Contrato firmado por ambas partes</b>Liquidación automática activa
              </span>
            </div>
          </section>
          <section className="card lore-panel">
            <div className="panel-title">
              <div>
                <small>VINCULADO AL LECTOR MÓVIL</small>
                <h2>Glosario Oficial sin Spoilers</h2>
              </div>
              <Icon name="book" />
            </div>
            <article>
              <span>CA</span>
              <div>
                <h3>Carlos · El Aprendiz</h3>
                <p>Joven arqueólogo en Copán que despierta el vínculo con el jaguar de jade.</p>
                <small>#PersonajePrincipal · Cap. 1</small>
              </div>
            </article>
            <article>
              <span>BA</span>
              <div>
                <h3>Balam · El Último Nahual</h3>
                <p>
                  Espíritu guardián ancestral; se activa como tarjeta emergente cuando el lector
                  toca su nombre.
                </p>
                <small>#Nahual · Cap. 4</small>
              </div>
            </article>
            <Button>
              <Icon name="book" /> + Añadir Personaje al Glosario
            </Button>
          </section>
          <section className="card hiatus-panel">
            <div className="panel-title">
              <div>
                <small>SALUD DEL ARTISTA</small>
                <h2>Modo Pausa Programada</h2>
              </div>
              <Icon name="pause-circle" />
            </div>
            <label className="hiatus-toggle">
              <input type="checkbox" checked={hiatus} onChange={() => setHiatus(!hiatus)} />
              <i />
              <span>
                <b>Activar Descanso Programado</b>Hiatus ético sin penalización
              </span>
            </label>
            <div className="ethical-note">
              <Icon name="shield" />
              <span>
                <b>MangaLa cuida la salud del artista</b>Al programar una pausa con fecha de
                regreso, tu obra muestra un aviso oficial y congela tu retención de 89.2% sin
                penalización.
              </span>
            </div>
            <label className="web-field">
              <span>Fecha de regreso anunciada</span>
              <input value="15 de Noviembre · Cap. 6" readOnly />
            </label>
            <div className={`hiatus-preview ${hiatus ? "active" : ""}`}>
              <Icon name="pause-circle" />
              <span>
                <b>{hiatus ? "Pausa programada activa" : "Publicación regular"}</b>
                {hiatus
                  ? "Regreso anunciado a lectores: 15 de Noviembre"
                  : "Próximo capítulo según calendario editorial"}
              </span>
            </div>
          </section>
        </div>
        {saved && (
          <Toast>Contrato Smart Split, Glosario y Estado de Obra guardados correctamente.</Toast>
        )}
        <div className="workspace-actions">
          <span>
            <Icon name="shield" /> Acuerdos cifrados y auditables
          </span>
          <Button onClick={goMobile}>Previsualizar Perfil Público del Mangala</Button>
          <Button primary onClick={() => setSaved(true)}>
            Guardar Contrato Smart Split y Glosario →
          </Button>
        </div>
      </main>
    </div>
  );
}

export { QR, W1, W3, W4, W5, W6, W7 };
