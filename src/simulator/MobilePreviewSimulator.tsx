/**
 * SIMULADOR MÓVIL EMBEBIDO PARA AUTORES DEL WEB STUDIO (W5A / W7)
 * Nota importante:
 * - Este módulo vive dentro del Frontend Web únicamente para que el Mangala (autor)
 *   pueda previsualizar cómo se verá su obra/capítulo antes de publicarlo.
 * - La App Móvil real para lectores (iOS / Android con React Native + Expo)
 *   vive en la carpeta raíz `/mobile` del repositorio.
 */
import { useState } from "react";
import { Badge, Balam, Button, Cover, Icon, Logo, Toast } from "../components/ui";
import { QR } from "../web/StudioViews";

/** Campo de solo lectura (vista previa del checkout simulado). */
function Field({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <label className="web-field">
      <span>{label}</span>
      <input value={value} readOnly />
      {note && <small>{note}</small>}
    </label>
  );
}

export type MobileView = "M1" | "M2" | "M3" | "M4" | "M5A" | "M6" | "M10" | "M7" | "M8" | "M9" | "M11";

function MobileNav({
  active,
  go,
}: {
  active: "home" | "trophy" | "book" | "coins" | "user";
  go: (v: MobileView) => void;
}) {
  return (
    <nav className="mobile-nav">
      <button className={active === "home" ? "active" : ""} onClick={() => go("M2")}>
        <Icon name="home" />
        <span>Inicio</span>
      </button>
      <button className={active === "trophy" ? "active" : ""} onClick={() => go("M3")}>
        <Icon name="trophy" />
        <span>Torneo</span>
      </button>
      <button className={active === "book" ? "active" : ""} onClick={() => go("M4")}>
        <Icon name="book" />
        <span>Obra / Merch</span>
      </button>
      <button className={active === "coins" ? "active" : ""} onClick={() => go("M10")}>
        <Icon name="coins" />
        <span>Pagos / Tokens</span>
      </button>
      <button className={active === "user" ? "active" : ""} onClick={() => go("M8")}>
        <Icon name="user" />
        <span>Mi Perfil</span>
      </button>
    </nav>
  );
}

function MobileHeader({ go, tokens }: { go: (v: MobileView) => void; tokens: number }) {
  return (
    <header className="mobile-top">
      <Logo compact />
      <div className="mobile-top-actions">
        <Badge tone="dark">[HN]</Badge>
        <button className="token-pill" onClick={() => go("M10")}>
          <Icon name="coins" size={15} />
          {tokens} Tokens +
        </button>
      </div>
    </header>
  );
}

function M1({ go }: { go: (v: MobileView) => void }) {
  const [genres, setGenres] = useState(["Shonen / Acción", "Seinen +16", "Mitología Maya"]);
  const [showPassword, setShowPassword] = useState(false);
  const allGenres = [
    "Shonen / Acción",
    "Seinen +16",
    "Mitología Maya",
    "Novela Ligera",
    "Terror Regional",
    "Romance",
  ];
  return (
    <div className="mobile-page onboarding">
      <div className="brand-intro">
        <Balam />
        <div>
          <Logo />
          <p>El manga que nace aquí. De la pantalla al papel.</p>
        </div>
      </div>
      <section className="card access-card">
        <div className="eyebrow">TU PASAPORTE LECTOR</div>
        <h1>Descubre historias nacidas aquí.</h1>
        <p className="muted">Crea tu perfil lector y entra al torneo centroamericano.</p>
        <label className="icon-field">
          Correo electrónico
          <span>
            <Icon name="mail" size={17} />
            <input value="lector.hn@mangala.app" readOnly />
          </span>
        </label>
        <label className="icon-field">
          Contraseña
          <span>
            <Icon name="key" size={17} />
            <input type={showPassword ? "text" : "password"} value="MangaLa2025!" readOnly />
            <button
              onClick={() => setShowPassword((v) => !v)}
              aria-label="Mostrar u ocultar contraseña"
            >
              <Icon name={showPassword ? "eye-off" : "eye"} size={17} />
            </button>
          </span>
        </label>
        <div className="field-grid">
          <label>
            Fecha de nacimiento
            <input value="14 / 08 / 2005" readOnly />
          </label>
          <label>
            País
            <select value="[HN] Honduras" disabled>
              <option>[HN] Honduras</option>
            </select>
          </label>
        </div>
        <div className="verified-note">
          <Icon name="shield" size={18} />
          <span>
            <strong>Mayor de 16 años verificado</strong>
            <small>Inmutable · Habilita Seinen +16 y votos</small>
          </span>
        </div>
        <label>Elige al menos 3 géneros</label>
        <div className="chips">
          {allGenres.map((g) => (
            <button
              key={g}
              className={genres.includes(g) ? "selected" : ""}
              onClick={() =>
                setGenres((x) => (x.includes(g) ? x.filter((v) => v !== g) : [...x, g]))
              }
            >
              {g}
              {genres.includes(g) && " ✓"}
            </button>
          ))}
        </div>
        <div className="tag-row compact-tags">
          {["#MitologíaMaya", "#Nahual", "#Copán", "#Acción"].map((tag) => (
            <button key={tag}>
              <Icon name="tag" size={13} />
              {tag}
            </button>
          ))}
        </div>
        <Button primary className="full" onClick={() => go("M2")}>
          Entrar a MangaLa <span>→</span>
        </Button>
        <small className="fineprint">
          Al continuar aceptas los términos de la comunidad y la verificación anti-fraude.
        </small>
      </section>
    </div>
  );
}

function M2({ go, tokens }: { go: (v: MobileView) => void; tokens: number }) {
  return (
    <div className="mobile-page with-nav">
      <MobileHeader go={go} tokens={tokens} />
      <main className="mobile-content">
        <div className="search">
          <Icon name="search" />
          <span>Buscar manga, novela ligera o Mangala...</span>
        </div>
        <div className="filter-chips">
          <button className="selected">Todo</button>
          <button>Seinen +16</button>
          <button>Novelas Ligeras</button>
        </div>
        <div className="tag-row compact-tags">
          {["#MitologíaMaya", "#Nahual", "#Copán", "#Acción"].map((tag) => (
            <button key={tag} onClick={() => go("M7")}>
              <Icon name="tag" size={13} />
              {tag}
            </button>
          ))}
        </div>
        <div className="section-heading">
          <div>
            <small>RETOMA TU VIAJE</small>
            <h2>Seguir leyendo</h2>
          </div>
          <span>1 en curso</span>
        </div>
        <section className="card continue-card">
          <Cover small />
          <div className="continue-copy">
            <Badge>75% COMPLETADO</Badge>
            <h3>El Último Nahual</h3>
            <button className="author-link" onClick={() => go("M9")}>
              @carlos_hn · [HN]
            </button>
            <small>Cap. 4 · Pág. 14 de 18</small>
            <div className="progress">
              <i style={{ width: "75%" }} />
            </div>
            <Button primary onClick={() => go("M5A")}>
              Continuar Cap. 4 <span>→</span>
            </Button>
          </div>
        </section>
        <div className="section-heading talent-title">
          <div>
            <small>DESCUBRE ANTES QUE NADIE</small>
            <h2>Nuevos Talentos · Boost 48h</h2>
          </div>
        </div>
        <Badge>Visibilidad Garantizada · Sin Algoritmos</Badge>
        <div className="talent-grid">
          <button className="card talent-card" onClick={() => go("M4")}>
            <div className="cover-wrap">
              <Cover small />
              <span>ESTRENO &lt;48H</span>
            </div>
            <strong>El Último Nahual</strong>
            <small>@carlos_hn [HN]</small>
            <b>4.9 ★</b>
          </button>
          <button className="card talent-card" onClick={() => go("M4")}>
            <Cover small title="Crónicas de Copán" variant={2} />
            <strong>Crónicas de Copán</strong>
            <small>@elena_gt [GT]</small>
            <b>Novela Ligera · 4.8 ★</b>
          </button>
        </div>
        <section className="card tournament-banner">
          <div className="trophy-mark">
            <Icon name="trophy" size={28} />
          </div>
          <div>
            <small className="live">● Votación abierta · Cierra en 06d 14h</small>
            <h3>Torneo Mensual MangaLa</h3>
            <p>Tu lectura real valida el voto. Sin bots, sin popularidad comprada.</p>
            <Button onClick={() => go("M3")}>Entrar a la Arena del Torneo →</Button>
          </div>
        </section>
      </main>
      <MobileNav active="home" go={go} />
    </div>
  );
}

function M3({ go }: { go: (v: MobileView) => void }) {
  const [format, setFormat] = useState("Manga / Cómic");
  const [league, setLeague] = useState("Novatos");
  const works = [
    {
      rank: 1,
      title: "El Último Nahual",
      author: "@carlos_hn [HN]",
      stat: "89% Retención",
      readers: "142 lectores verificados · Umbral superado",
      variant: 1,
    },
    {
      rank: 2,
      title: "Sombras de Tegucigalpa",
      author: "@sofia_art [HN]",
      stat: "84% Retención",
      readers: "98 lectores verificados",
      variant: 3,
    },
    {
      rank: 3,
      title: "Jaguar de Obsidiana",
      author: "@balam_gt [GT]",
      stat: "81% Retención",
      readers: "64 lectores verificados",
      variant: 2,
    },
  ];
  return (
    <div className="mobile-page with-nav">
      <header className="arena-header">
        <small>ARENA CENTROAMERICANA</small>
        <h1>Torneo Mensual · Octubre</h1>
        <div>
          <Badge>● Votación abierta · Día 18/30</Badge>
          <span>
            Mis Votos: <b>2/3</b>
          </span>
        </div>
      </header>
      <main className="mobile-content tournament-content">
        <div className="rule-note">
          <Icon name="shield" />
          <p>
            <b>Umbral mínimo: 30 lectores verificados</b> con Proof-of-Read para ponderar la
            retención oficial.
          </p>
        </div>
        <label className="segment-label">FORMATO</label>
        <div className="segments">
          {["Manga / Cómic", "Novela Ligera"].map((x) => (
            <button className={format === x ? "active" : ""} onClick={() => setFormat(x)} key={x}>
              {x}
            </button>
          ))}
        </div>
        <label className="segment-label">LIGA</label>
        <div className="segments">
          {["Novatos", "Serializados"].map((x) => (
            <button className={league === x ? "active" : ""} onClick={() => setLeague(x)} key={x}>
              {x === "Novatos" ? "Liga Novatos" : "Liga Serializados"}
            </button>
          ))}
        </div>
        <div className="ranking-head">
          <h2>Tabla de posiciones</h2>
          <span>Actualizado ahora</span>
        </div>
        <div className="ranking-list">
          {works.map((w) => (
            <section className={`card rank-card rank-${w.rank}`} key={w.rank}>
              <div className="rank-number">#{w.rank}</div>
              <Cover small title={w.title} variant={w.variant} />
              <div className="rank-copy">
                <h3>{w.title}</h3>
                {w.rank === 1 ? (
                  <button className="author-link" onClick={() => go("M9")}>
                    {w.author}
                  </button>
                ) : (
                  <p>{w.author}</p>
                )}
                <b>
                  {w.rank === 1 ? "4.9 ★ · " : ""}
                  {w.stat}
                </b>
                <small>{w.readers}</small>
                <Button primary={w.rank === 1} onClick={() => go("M4")}>
                  Leer Obra para Votar →
                </Button>
              </div>
            </section>
          ))}
        </div>
      </main>
      <MobileNav active="trophy" go={go} />
    </div>
  );
}

function M4({
  go,
  tokens,
  setTokens,
  onCheckout,
}: {
  go: (v: MobileView) => void;
  tokens: number;
  setTokens: (value: number) => void;
  onCheckout: (category: "tokens" | "presale" | "pass") => void;
}) {
  const [unlocked, setUnlocked] = useState<string[]>(["Cap. 4"]);
  const unlock = (chapter: string) => {
    if (unlocked.includes(chapter)) return go("M5A");
    if (tokens < 15) return go("M10");
    setTokens(tokens - 15);
    setUnlocked([...unlocked, chapter]);
  };
  const chapters = [
    { title: "Cap. 5: La Sombra de Copán", paid: true },
    { title: "Cap. 4: El Despertar del Jaguar", paid: true },
    { title: "Cap. 3: Ruinas de Copán", paid: false },
    { title: "Cap. 2: El Sello de Jade", paid: false },
    { title: "Cap. 1: Inicio de la Saga", paid: false },
  ];
  return (
    <div className="mobile-page with-nav">
      <header className="detail-header">
        <button onClick={() => go("M2")}>← Inicio</button>
        <strong>Detalle de Obra</strong>
        <button aria-label="Guardar">
          <Icon name="bookmark" />
        </button>
      </header>
      <main className="mobile-content work-detail">
        <div className="work-hero">
          <Cover />
          <div className="work-meta">
            <Badge tone="gold">#1 Torneo · Liga Novatos</Badge>
            <h1>El Último Nahual</h1>
            <button className="author-link" onClick={() => go("M9")}>
              @carlos_hn · <span>[HN] Honduras</span>
            </button>
            <div>
              <Badge tone="dark">Seinen +16</Badge>
              <Badge tone="dark">100% Derechos del Autor</Badge>
            </div>
            <b className="rating">
              4.9 ★ <small>(210 reseñas)</small>
            </b>
          </div>
        </div>
        <p className="synopsis">
          En las ruinas de Copán, Carlos descubre que el último guardián nahual vive en su sombra.
          Despertarlo puede salvar su pueblo o liberar un poder ancestral.
        </p>
        <div className="tag-row">
          {["#MitologíaMaya", "#Nahual", "#Copán", "#Acción"].map((tag) => (
            <button key={tag} onClick={() => go("M7")}>
              <Icon name="tag" size={13} />
              {tag}
            </button>
          ))}
        </div>
        <Button primary className="full" onClick={() => go("M5A")}>
          Leer Capítulo 4 (Verificar Voto) →
        </Button>
        <section className="card presale-card">
          <Badge tone="gold">
            <Icon name="trophy" size={14} /> EXCLUSIVO GANADOR DEL TORNEO · #1 LIGA NOVATOS
          </Badge>
          <div className="presale-kicker">PREVENTA EDITORIAL · 100 COPIAS</div>
          <h2>De la pantalla al papel.</h2>
          <p>
            La pre-orden se abre oficialmente después de ganar el Torneo Mensual. Al llegar a 100
            ejemplares, se financia el tiraje sin riesgo de inventario.{" "}
            <b>90% utilidad neta para el Mangala.</b>
          </p>
          <div className="escrow">
            <Icon name="lock" size={18} /> Fondos retenidos en Escrow · Preventa en curso
          </div>
          <div className="presale-stat">
            <strong>86 / 100</strong>
            <span>copias reservadas</span>
          </div>
          <div className="progress gold">
            <i style={{ width: "86%" }} />
          </div>
          <small>Faltan 14 copias · 12 días · $12.00 USD / L. 295 HNL</small>
          <div className="guarantee">
            <Icon name="shield" size={20} />
            <span>
              <b>Garantía Balam Escrow</b>Si no llega a 100 copias, reembolso automático del 100%
              sin comisiones.
            </span>
          </div>
          <Button gold className="full" onClick={() => onCheckout("presale")}>
            <Icon name="package" /> Pre-ordenar Tomo Físico del Ganador ($12.00) →
          </Button>
        </section>
        <section className="card merch-card">
          <div className="merch-heading">
            <Icon name="shopping-bag" />
            <div>
              <small>CATÁLOGO DEL GANADOR</small>
              <h2>Merch Oficial de la Obra</h2>
            </div>
          </div>
          {[
            ["Camiseta Oficial Balam Nahual", "Algodón Premium · $18.00 USD (L. 445 HNL)"],
            ["Póster Coleccionable A3", "Ruinas de Copán · $8.00 USD (L. 198 HNL)"],
            ["Pack Stickers Holográficos", "Separador Jade · $5.00 USD (L. 124 HNL)"],
          ].map(([name, price]) => (
            <div className="merch-item" key={name}>
              <span>
                <Icon name="shopping-bag" size={16} />
              </span>
              <div>
                <b>{name}</b>
                <small>{price}</small>
              </div>
            </div>
          ))}
          <Button className="full" onClick={() => onCheckout("presale")}>
            Comprar Merch Oficial en Checkout →
          </Button>
        </section>
        <div className="chapter-head">
          <h2>Capítulos publicados</h2>
          <span>{tokens} Tokens disponibles</span>
        </div>
        <div className="token-rule">
          <Icon name="coins" />
          <span>
            <b>Leer para votar</b>El próximo capítulo en competencia cuesta 15 Tokens. Al
            completarlo habilitas tu voto Proof-of-Read.
          </span>
        </div>
        <div className="chapter-list">
          {chapters.map((c) => {
            const short = c.title.split(":")[0];
            const isUnlocked = unlocked.includes(short);
            return (
              <button onClick={() => (c.paid ? unlock(short) : go("M5A"))} key={c.title}>
                <div>
                  <b>{c.title}</b>
                  <small>
                    {c.paid
                      ? isUnlocked
                        ? "Desbloqueado con 15 Tokens · Listo para leer"
                        : "Próximo capítulo en competencia · 15 Tokens"
                      : "Gratuito · 100% leído"}
                  </small>
                </div>
                <span>
                  {c.paid ? <Icon name={isUnlocked ? "unlock" : "coins"} size={17} /> : "100% →"}
                </span>
              </button>
            );
          })}
        </div>
        <Button className="full" onClick={() => go("M11")}>
          <Icon name="download" /> Biblioteca Offline y Tomos →
        </Button>
      </main>
      <MobileNav active="book" go={go} />
    </div>
  );
}

function MangaCanvas() {
  return (
    <div className="manga-canvas">
      <div className="panel panel-a">
        <div className="manga-moon" />
        <div className="manga-silhouette" />
        <p>
          El jade ancestral
          <br />
          aún late...
        </p>
      </div>
      <div className="panel panel-b">
        <div className="eye-art" />
        <p>
          ...bajo las piedras
          <br />
          de Copán.
        </p>
      </div>
      <div className="panel panel-c">
        <div className="burst" />
        <strong>¡DESPIERTA!</strong>
      </div>
    </div>
  );
}

function M5({ go }: { go: (v: MobileView) => void }) {
  const [mode, setMode] = useState<"manga" | "novel">("manga");
  const [layout, setLayout] = useState<"vertical" | "rtl">("vertical");
  const [theme, setTheme] = useState<"oled" | "sepia" | "paper">("oled");
  const [fontSize, setFontSize] = useState(16);
  const [glossary, setGlossary] = useState(false);
  const [clip, setClip] = useState(false);
  const [shared, setShared] = useState(false);
  return (
    <div className="reader-page">
      <header className="reader-hud">
        <div className="reader-title">
          <button onClick={() => go("M4")}>← Ficha</button>
          <div>
            <small>EL ÚLTIMO NAHUAL</small>
            <strong>Cap. 4 · Pág. 18/18</strong>
          </div>
        </div>
        <div className="reader-controls">
          <div className="segments compact">
            <button className={mode === "manga" ? "active" : ""} onClick={() => setMode("manga")}>
              Manga WebP
            </button>
            <button className={mode === "novel" ? "active" : ""} onClick={() => setMode("novel")}>
              Novela OLED
            </button>
          </div>
          <div className="micro-controls">
            <button
              onClick={() => setLayout("vertical")}
              className={layout === "vertical" ? "active" : ""}
            >
              Scroll Vertical
            </button>
            <button onClick={() => setLayout("rtl")} className={layout === "rtl" ? "active" : ""}>
              Paginado RTL
            </button>
            <span>Zoom 1.0x</span>
          </div>
          {mode === "novel" && (
            <div className="novel-preferences">
              <div>
                {(["oled", "sepia", "paper"] as const).map((value) => (
                  <button
                    key={value}
                    className={theme === value ? "active" : ""}
                    onClick={() => setTheme(value)}
                  >
                    {value === "oled" ? "OLED" : value === "sepia" ? "Sepia" : "Papel"}
                  </button>
                ))}
              </div>
              <div>
                <button onClick={() => setFontSize((value) => Math.max(14, value - 2))}>A-</button>
                <span>{fontSize}px</span>
                <button onClick={() => setFontSize((value) => Math.min(22, value + 2))}>A+</button>
              </div>
            </div>
          )}
        </div>
      </header>
      <main className={`reader-canvas ${mode} theme-${theme}`}>
        {mode === "manga" ? (
          <MangaCanvas />
        ) : (
          <article className="novel-canvas" style={{ fontSize }}>
            <small>CAPÍTULO CUATRO</small>
            <h1>El despertar del jaguar</h1>
            <p>
              La noche había caído sobre{" "}
              <button className="glossary-term" onClick={() => setGlossary(true)}>
                Copán
              </button>
              , pero las piedras no dormían.
            </p>
            <p>
              Carlos apoyó la palma sobre el glifo. Un pulso tibio atravesó el jade y subió por su
              brazo como una raíz buscando el cielo.
            </p>
            <blockquote>—El jade ancestral aún late bajo las piedras de Copán.</blockquote>
            <p>
              Entonces abrió los ojos. No eran los suyos. Dos brasas verdes observaron el mundo
              desde la sombra de un{" "}
              <button className="glossary-term" onClick={() => setGlossary(true)}>
                jaguar
              </button>
              .
            </p>
            {glossary && (
              <div className="glossary-popover">
                <div>
                  <Icon name="book" />
                  <strong>Glosario sin Spoilers</strong>
                </div>
                <h3>Balam / Jaguar Nahual</h3>
                <p>Espíritu ancestral guardián de las estelas de Copán.</p>
                <button onClick={() => setGlossary(false)}>Cerrar</button>
              </div>
            )}
            <div className="chapter-end">FIN DEL CAPÍTULO 04</div>
          </article>
        )}
      </main>
      <footer className="reader-bottom">
        <div className="progress">
          <i style={{ width: "100%" }} />
        </div>
        <div className="proof">
          <Icon name="shield" />
          <span>
            <strong>Proof-of-Read Verificado</strong>
            <small>100% recorrido · 1m 08s lectura activa · Supera ≥75% y ≥45s</small>
          </span>
        </div>
        <Button className="full clip-button" onClick={() => setClip(true)}>
          <Icon name="crop" /> Recortar Panel Clip QR (Viral)
        </Button>
        <Button primary className="full" onClick={() => go("M6")}>
          Finalizar Capítulo y Votar →
        </Button>
      </footer>
      {clip && (
        <div className="modal-backdrop mobile-modal clip-modal-backdrop">
          <div className="clip-modal">
            <button className="clip-close" onClick={() => setClip(false)}>
              Cerrar
            </button>
            <div className="clip-heading">
              <Icon name="crop" />
              <div>
                <small>FORMATO STORY 9:16</small>
                <h2>Panel Clip / Quote Clip con QR</h2>
              </div>
            </div>
            <div className="story-poster">
              <div className="story-brand">
                <Logo compact />
                <Badge>CLIP OFICIAL</Badge>
              </div>
              <div className="story-art">
                <div className="preview-moon" />
                <div className="preview-jaguar" />
                <blockquote>“El jade ancestral aún late bajo las piedras de Copán.”</blockquote>
              </div>
              <div className="story-credit">
                <span>
                  <b>El Último Nahual</b>@carlos_hn [HN]
                </span>
                <QR />
              </div>
            </div>
            <div className="clip-security">
              <Icon name="shield" />
              <span>
                <b>Protección activa</b>Bloqueado en capítulos pagados con Tokens; habilitado en
                capítulos abiertos para difusión viral.
              </span>
            </div>
            {shared && <Toast>Póster con QR preparado para compartir.</Toast>}
            <Button gold className="full" onClick={() => setShared(true)}>
              <Icon name="share" /> Compartir Póster con QR →
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

function M6({
  go,
  tokens,
  setTokens,
}: {
  go: (v: MobileView) => void;
  tokens: number;
  setTokens: (value: number) => void;
}) {
  const [voted, setVoted] = useState(false);
  const [tip, setTip] = useState(false);
  const [rating, setRating] = useState(5);
  return (
    <div className="mobile-page vote-page">
      <header className="detail-header">
        <button onClick={() => go("M5A")}>← Capítulo</button>
        <strong>Fin del Cap. 04</strong>
        <button onClick={() => go("M2")}>Inicio</button>
      </header>
      <main className="mobile-content">
        <section className="card audit-card">
          <Badge>✓ LECTURA VERIFICADA · PROOF-OF-READ</Badge>
          <div className="audit-seal">
            <Icon name="shield" size={38} />
          </div>
          <h1>¡Tu voto cuenta para llevar esta obra a imprenta!</h1>
          <p>
            Como desbloqueaste este capítulo con Tokens y lo leíste completo, puedes votar por él si
            es tu mejor opción del torneo.
          </p>
          <div className="telemetry">
            <span>
              <Icon name="coins" /> Capítulo desbloqueado <b>15 Tokens</b>
            </span>
            <span>
              <Icon name="clock" /> Tiempo activo <b>1m 08s · ≥45s OK</b>
            </span>
            <span>
              <Icon name="eye" /> Scroll completado <b>100% · ≥75% OK</b>
            </span>
            <span>
              <Icon name="shield" /> Derecho a voto <b>Habilitado por lectura real</b>
            </span>
          </div>
          <div className="scout">
            <Icon name="star" />
            <span>
              <b>Insignia Cazatalentos disponible</b>Apoya antes de sus primeros 100 votos y
              desbloquea una medalla permanente.
            </span>
          </div>
          {voted ? (
            <>
              <Toast>¡Voto #143 registrado en la Liga Novatos!</Toast>
              <Button className="full" onClick={() => go("M3")}>
                Ver posición actual en el torneo →
              </Button>
            </>
          ) : (
            <Button primary className="full" onClick={() => setVoted(true)}>
              Emitir Voto Oficial (Quedan 2 de 3 votos)
            </Button>
          )}
        </section>
        <section className="card rating-card">
          <div>
            <h2>Valora el capítulo</h2>
            <span className="stars">
              {[1, 2, 3, 4, 5].map((x) => (
                <button onClick={() => setRating(x)} className={x <= rating ? "on" : ""} key={x}>
                  ★
                </button>
              ))}
            </span>
            <b>{rating === 5 ? "4.9" : `${rating}.0`}</b>
          </div>
          <Button
            gold
            onClick={() => {
              if (tokens >= 20) {
                setTokens(tokens - 20);
                setTip(true);
              } else go("M10");
            }}
          >
            <Icon name="coins" /> Enviar Propina de 20 Tokens · 90% neto
          </Button>
          {tip && <Toast>20 Tokens enviados a @carlos_hn · Saldo: {tokens} Tokens</Toast>}
        </section>
        <div className="vote-links">
          <Button onClick={() => go("M4")}>Volver a la Ficha y Preventa Física</Button>
          <Button onClick={() => go("M3")}>Ver Tabla de Posiciones del Torneo</Button>
        </div>
      </main>
    </div>
  );
}

function M10({
  go,
  tokens,
  setTokens,
  initialCategory,
}: {
  go: (v: MobileView) => void;
  tokens: number;
  setTokens: (value: number) => void;
  initialCategory: "tokens" | "presale" | "pass";
}) {
  const [category, setCategory] = useState<"tokens" | "presale" | "pass">(initialCategory);
  const [tokenPack, setTokenPack] = useState(1);
  const [cart, setCart] = useState([0]);
  const [method, setMethod] = useState<"card" | "wallet">("card");
  const [receipt, setReceipt] = useState(false);
  const packs = [
    {
      name: "Paquete Lector",
      tokens: 60,
      bonus: "",
      usd: "1.99",
      hnl: "49",
      note: "Desbloquea 4 capítulos",
    },
    {
      name: "Paquete Cazatalentos",
      tokens: 200,
      bonus: "+20 Bonus",
      usd: "4.99",
      hnl: "123",
      note: "Más Popular",
    },
    {
      name: "Paquete Mecenas",
      tokens: 500,
      bonus: "+75 Bonus",
      usd: "9.99",
      hnl: "247",
      note: "Apoyo de alto impacto",
    },
  ];
  const products = [
    {
      name: "Pre-orden Tomo Físico Impreso #1",
      note: "86/100 en Balam Escrow",
      usd: 12,
      hnl: 295,
      icon: "package",
    },
    {
      name: "Camiseta Oficial Balam Nahual",
      note: "Talla M/L",
      usd: 18,
      hnl: 445,
      icon: "shopping-bag",
    },
    {
      name: "Póster Coleccionable A3 Copán",
      note: "Incluye Separador Jade",
      usd: 8,
      hnl: 198,
      icon: "shopping-bag",
    },
  ];
  const total =
    category === "tokens"
      ? { usd: packs[tokenPack].usd, hnl: packs[tokenPack].hnl }
      : category === "pass"
        ? { usd: "2.99", hnl: "74" }
        : {
            usd: cart.reduce((sum, i) => sum + products[i].usd, 0).toFixed(2),
            hnl: String(cart.reduce((sum, i) => sum + products[i].hnl, 0)),
          };
  const confirm = () => {
    if (category === "tokens")
      setTokens(
        tokens + packs[tokenPack].tokens + (tokenPack === 1 ? 20 : tokenPack === 2 ? 75 : 0),
      );
    if (category === "pass") setTokens(tokens + 80);
    setReceipt(true);
  };
  return (
    <div className="mobile-page payment-page with-nav">
      <header className="detail-header payment-header">
        <button onClick={() => go("M4")}>← Volver</button>
        <strong>Pasarela de Pago y Tokens</strong>
        <Badge tone="dark">[HN] HNL / USD</Badge>
      </header>
      <main className="mobile-content">
        <section className="card balance-card">
          <div className="balance-icon">
            <Icon name="coins" size={25} />
          </div>
          <div>
            <small>SALDO MANGALA</small>
            <h1>{tokens} Tokens disponibles</h1>
            <span>
              Equiv. L. {Math.round(tokens * 0.617)} HNL / ${(tokens * 0.025).toFixed(2)} USD
            </span>
          </div>
          <p>
            Usa Tokens para desbloquear el próximo capítulo de las obras en competencia y habilitar
            tu voto verificado según lo que leíste.
          </p>
        </section>
        <div className="segments payment-tabs">
          <button
            className={category === "tokens" ? "active" : ""}
            onClick={() => setCategory("tokens")}
          >
            Recargar Tokens
          </button>
          <button
            className={category === "presale" ? "active" : ""}
            onClick={() => setCategory("presale")}
          >
            Ganador y Merch
          </button>
          <button
            className={category === "pass" ? "active" : ""}
            onClick={() => setCategory("pass")}
          >
            Pase $2.99
          </button>
        </div>
        {category === "tokens" && (
          <section className="purchase-options">
            {packs.map((pack, i) => (
              <button
                className={`purchase-option ${tokenPack === i ? "selected" : ""}`}
                onClick={() => setTokenPack(i)}
                key={pack.name}
              >
                <Icon name="coins" />
                <span>
                  <b>
                    {pack.name}: {pack.tokens} Tokens
                  </b>
                  <small>
                    {pack.bonus} · {pack.note}
                  </small>
                </span>
                <strong>
                  ${pack.usd}
                  <small> L. {pack.hnl}</small>
                </strong>
              </button>
            ))}
          </section>
        )}
        {category === "presale" && (
          <section className="purchase-options">
            <div className="winner-label">
              <Icon name="trophy" /> El Último Nahual · #1 Ganador del Torneo
            </div>
            {products.map((product, i) => (
              <button
                className={`purchase-option ${cart.includes(i) ? "selected" : ""}`}
                onClick={() =>
                  setCart((current) =>
                    current.includes(i) ? current.filter((item) => item !== i) : [...current, i],
                  )
                }
                key={product.name}
              >
                <span className="check-box">
                  {cart.includes(i) && <Icon name="check" size={13} />}
                </span>
                <Icon name={product.icon} />
                <span>
                  <b>{product.name}</b>
                  <small>{product.note}</small>
                </span>
                <strong>
                  ${product.usd.toFixed(2)}
                  <small> L. {product.hnl}</small>
                </strong>
              </button>
            ))}
            <label className="web-field">
              <span>Dirección de envío local</span>
              <input value="San Pedro Sula / Tegucigalpa, [HN] Honduras" readOnly />
            </label>
          </section>
        )}
        {category === "pass" && (
          <section className="card pass-card">
            <Icon name="sparkles" size={30} />
            <div>
              <Badge tone="gold">PASE MENSUAL</Badge>
              <h2>MangaLa Pass · $2.99</h2>
              <p>
                Sin anuncios · +80 Tokens mensuales · Lectura offline cifrada · 10% de descuento en
                Pre-órdenes y Merch Oficial.
              </p>
            </div>
          </section>
        )}
        <section className="card payment-gateway">
          <div className="panel-title">
            <div>
              <small>PASARELA LOCAL SEGURA</small>
              <h2>Método de pago</h2>
            </div>
            <Icon name="shield" />
          </div>
          <div className="payment-methods">
            <button className={method === "card" ? "active" : ""} onClick={() => setMethod("card")}>
              <Icon name="credit-card" />
              Tarjeta Bancaria HN<small>BAC / Atlántida / Ficohsa</small>
            </button>
            <button
              className={method === "wallet" ? "active" : ""}
              onClick={() => setMethod("wallet")}
            >
              <Icon name="phone" />
              Billetera Local<small>Tigo Money / Kash HN</small>
            </button>
          </div>
          <div className="payment-form">
            {method === "card" ? (
              <>
                <Field label="Nombre en la tarjeta" value="Sofía Valladares" />
                <Field label="Número de tarjeta" value="4532 •••• •••• 4821" />
                <div className="two-fields">
                  <Field label="Vencimiento" value="08 / 28" />
                  <Field label="CVV" value="•••" />
                </div>
              </>
            ) : (
              <>
                <Field label="Número de celular vinculado" value="+504 9876-5432" />
                <Field label="Usuario Kash / Referencia" value="@sofia_hn" />
              </>
            )}
          </div>
          <div className="secure-note">
            <Icon name="shield" />
            <span>
              <b>Pago cifrado SSL · Garantía Balam Escrow</b>70% a 90% neto directo al Mangala
            </span>
          </div>
          <Button primary className="full" onClick={confirm}>
            Confirmar Pago Seguro (${total.usd} USD / L. {total.hnl} HNL) →
          </Button>
        </section>
      </main>
      <MobileNav active="coins" go={go} />
      {receipt && (
        <div className="modal-backdrop mobile-modal">
          <div className="receipt-card">
            <div className="success-ring">
              <Icon name="check" size={34} />
            </div>
            <Badge>COMPROBANTE DIGITAL VERIFICADO</Badge>
            <h2>Pago Aprobado</h2>
            <p>Recibo #ML-84920 · ${total.usd} USD</p>
            <div className="receipt-line">
              <span>Nuevo saldo</span>
              <b>{tokens} Tokens</b>
            </div>
            {category === "presale" && <Toast>Pre-orden actualizada: 87 / 100 en Escrow</Toast>}
            <Button
              className="full"
              onClick={() => {
                setReceipt(false);
                go("M4");
              }}
            >
              Ir a Desbloquear Capítulo y Votar →
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

function M7({ go }: { go: (v: MobileView) => void }) {
  const [activeTags, setActiveTags] = useState(["#MitologíaMaya"]);
  const [spoiler, setSpoiler] = useState(false);
  const [hidden, setHidden] = useState(false);
  const tags = ["#MitologíaMaya", "#Nahual", "#Copán", "#Seinen+16", "#FolkloreHN"];
  return (
    <div className="mobile-page community-page with-nav">
      <header className="detail-header">
        <button onClick={() => go("M2")}>← Inicio</button>
        <strong>Comunidad y #Tags</strong>
        <button onClick={() => go("M8")}>Pasaporte</button>
      </header>
      <main className="mobile-content">
        <section className="card tag-search">
          <div className="search">
            <Icon name="search" />
            <span>Buscar obras, listas o #Tags...</span>
          </div>
          <div className="tag-row">
            {tags.map((tag) => (
              <button
                key={tag}
                className={activeTags.includes(tag) ? "active" : ""}
                onClick={() =>
                  setActiveTags((current) =>
                    current.includes(tag)
                      ? current.filter((item) => item !== tag)
                      : [...current, tag],
                  )
                }
              >
                <Icon name="tag" size={14} />
                {tag}
              </button>
            ))}
          </div>
          <button
            className={`hidden-gems ${hidden ? "active" : ""}`}
            onClick={() => setHidden(!hidden)}
          >
            <Icon name="sparkles" size={15} />
            Joyas Ocultas (&lt;300 lecturas)
          </button>
          {hidden && (
            <div className="gem-result">
              <Cover small title="Luna de Xunantunich" variant={2} />
              <span>
                <b>Luna de Xunantunich</b>
                <small>@ixchel_gt [GT] · 184 lecturas verificadas</small>
              </span>
            </div>
          )}
        </section>
        <div className="section-heading">
          <div>
            <small>LECTURA REAL, OPINIONES REALES</small>
            <h2>Reseñas Verificadas</h2>
          </div>
        </div>
        <section className="card review-card">
          <div className="review-head">
            <span className="avatar">MH</span>
            <div>
              <b>@marco_hn [HN]</b>
              <small>5.0 ★ · hace 2 horas</small>
            </div>
          </div>
          <p>
            Una fantasía mesoamericana con identidad propia. La secuencia del templo tiene un ritmo
            increíble.
          </p>
          <div className="review-proof">
            <Icon name="check" />
            Capítulo pagado con Tokens y leído al 100%
          </div>
          <Badge tone="gold">
            <Icon name="heart" size={13} /> Destacado por el Mangala (@carlos_hn)
          </Badge>
        </section>
        <section className="card review-card spoiler-card">
          <div className="review-head">
            <span className="avatar">EG</span>
            <div>
              <b>@elena_gt [GT]</b>
              <small>4.5 ★ · Cap. 4</small>
            </div>
          </div>
          <p className={spoiler ? "" : "blurred"}>
            El giro donde la sombra del jaguar responde al glifo cambia por completo el destino de
            Carlos y explica el sello de jade.
          </p>
          {!spoiler && (
            <button className="spoiler-veil" onClick={() => setSpoiler(true)}>
              <Icon name="alert-triangle" />
              Contiene Spoiler del Cap. 4<small>Toca para revelar</small>
            </button>
          )}
        </section>
        <section className="card curated-list">
          <Icon name="book" />
          <div>
            <small>LISTA CURADA POR LA COMUNIDAD</small>
            <h3>Mejor Fantasía Mesoamericana y Cómic C.A.</h3>
            <p>12 obras · por @sofia_lectora [HN]</p>
          </div>
        </section>
        <Button primary className="full">
          Publicar mi Reseña Verificada →
        </Button>
      </main>
      <MobileNav active="user" go={go} />
    </div>
  );
}

function M8({ go }: { go: (v: MobileView) => void }) {
  const favorites = [
    ["El Último Nahual", 1],
    ["Crónicas de Copán", 2],
    ["Sombras de Tegucigalpa", 3],
    ["Jaguar de Obsidiana", 2],
  ] as const;
  const bars = [14, 18, 22, 31, 45, 62, 78, 94, 82, 100];
  return (
    <div className="mobile-page passport-page with-nav">
      <header className="detail-header">
        <button onClick={() => go("M2")}>← Inicio</button>
        <strong>Pasaporte Lector</strong>
        <button className="gold-link" onClick={() => go("M10")}>
          Tokens →
        </button>
      </header>
      <main className="mobile-content">
        <section className="card identity-card">
          <div className="passport-avatar">SV</div>
          <div>
            <h1>Sofía Valladares</h1>
            <p>@sofia_lectora [HN]</p>
            <Badge tone="gold">
              <Icon name="award" size={14} /> Cazatalentos Oficial · Nivel 4
            </Badge>
          </div>
        </section>
        <div className="passport-metrics">
          <div>
            <strong>42</strong>
            <span>Capítulos Desbloqueados</span>
          </div>
          <div>
            <strong>18</strong>
            <span>Votos Verificados</span>
          </div>
          <div>
            <strong>2</strong>
            <span>Pre-órdenes Físicas</span>
          </div>
        </div>
        <section className="card favorites-card">
          <div className="section-heading">
            <h2>Mis 4 Obras Favoritas</h2>
            <span>TOP 4</span>
          </div>
          <div className="favorites-grid">
            {favorites.map(([title, variant]) => (
              <button onClick={() => go("M4")} key={title}>
                <Cover small title={title} variant={variant} />
                <b>{title}</b>
              </button>
            ))}
          </div>
        </section>
        <section className="card histogram-card">
          <h2>Calificaciones e Insignias</h2>
          <div className="mini-histogram">
            {bars.map((height, i) => (
              <i key={i} style={{ height: `${height}%` }}>
                <span>{(i + 1) / 2}</span>
              </i>
            ))}
          </div>
          <div className="passport-awards">
            <div>
              <Icon name="award" />
              <span>
                <b>Cazatalentos Temprano</b>&lt;100 votos
              </span>
            </div>
            <div>
              <Icon name="package" />
              <span>
                <b>Mecenas de Pre-orden</b>Física y Merch
              </span>
            </div>
          </div>
        </section>
        <Button className="full" onClick={() => go("M11")}>
          <Icon name="download" /> Biblioteca Offline y Tomos →
        </Button>
        <Button primary className="full" onClick={() => go("M7")}>
          Explorar Comunidad y #Tags →
        </Button>
      </main>
      <MobileNav active="user" go={go} />
    </div>
  );
}

function M9({ go }: { go: (v: MobileView) => void }) {
  return (
    <div className="mobile-page with-nav author-profile-page">
      <header className="detail-header">
        <button onClick={() => go("M4")}>← Volver a Obra</button>
        <strong>Perfil del Mangala</strong>
        <Badge tone="dark">[HN] Honduras</Badge>
      </header>
      <main className="mobile-content">
        <section className="card public-author-card">
          <div className="author-avatar-large">CH</div>
          <div className="public-author-title">
            <h1>Carlos Mendoza</h1>
            <p>@carlos_hn [HN]</p>
            <Badge>
              <Icon name="check" size={13} /> Mangala Verificado · Autor Integral
            </Badge>
          </div>
          <div className="collab-status">
            <Icon name="users" />
            <span>
              <b>Abierto a Dupla Creativa</b>Busca Colorista / Asistente
            </span>
          </div>
          <p className="author-bio">
            Ilustrador y narrador nacido en Copán Ruinas, Honduras. Creando fantasía mesoamericana
            de la pantalla al papel.
          </p>
        </section>
        <div className="author-metrics">
          <div>
            <strong>1,840</strong>
            <span>Lecturas Reales</span>
          </div>
          <div>
            <strong>89.2%</strong>
            <span>Retención</span>
          </div>
          <div>
            <strong>#1</strong>
            <span>Liga Novatos</span>
          </div>
        </div>
        <section className="card author-work-card">
          <div className="section-heading">
            <div>
              <small>CATÁLOGO DEL MANGALA</small>
              <h2>Obras Publicadas</h2>
            </div>
            <span>100% Originales</span>
          </div>
          <button onClick={() => go("M4")}>
            <Cover small />
            <span>
              <Badge tone="gold">#1 LIGA NOVATOS</Badge>
              <b>El Último Nahual</b>
              <small>Manga / Cómic · Seinen +16 · 5 Capítulos</small>
              <em>Ver ficha completa →</em>
            </span>
          </button>
        </section>
        <section className="card author-shop-card">
          <div className="merch-heading">
            <Icon name="shopping-bag" />
            <div>
              <small>APOYO DIRECTO</small>
              <h2>Merch y Pre-orden Activa</h2>
            </div>
          </div>
          <button onClick={() => go("M10")}>
            <Icon name="package" />
            <span>
              <b>Tomo Físico #1</b>
              <small>86/100 en Balam Escrow</small>
            </span>
            <strong>$12.00</strong>
          </button>
          <button onClick={() => go("M10")}>
            <Icon name="shopping-bag" />
            <span>
              <b>Camiseta Balam Nahual</b>
              <small>Algodón Premium</small>
            </span>
            <strong>$18.00</strong>
          </button>
        </section>
        <Button primary className="full" onClick={() => go("M10")}>
          Apoyar con Propina en Tokens o Pre-ordenar →
        </Button>
      </main>
      <MobileNav active="book" go={go} />
    </div>
  );
}

function M11({
  go,
  tokens,
  setTokens,
}: {
  go: (v: MobileView) => void;
  tokens: number;
  setTokens: (value: number) => void;
}) {
  const [purchased, setPurchased] = useState(false);
  const acquire = () => {
    if (tokens < 120) return go("M10");
    setTokens(tokens - 120);
    setPurchased(true);
  };
  return (
    <div className="mobile-page with-nav offline-page">
      <header className="detail-header">
        <button onClick={() => go("M8")}>← Pasaporte</button>
        <strong>Offline y Tomos Digitales</strong>
        <Icon name="shield" />
      </header>
      <main className="mobile-content">
        <section className="card encryption-banner">
          <Icon name="lock" size={27} />
          <div>
            <h2>Cifrado AES-256 + FLAG_SECURE Activo</h2>
            <p>
              Los capítulos descargados se guardan cifrados dentro de la app, invisibles en la
              galería del teléfono, para proteger los derechos del Mangala.
            </p>
          </div>
        </section>
        <section className="card downloads-card">
          <div className="panel-title">
            <div>
              <small>MEMORIA CIFRADA</small>
              <h2>Capítulos Descargados</h2>
            </div>
            <Icon name="download" />
          </div>
          <div className="offline-item">
            <Cover small />
            <span>
              <b>El Último Nahual</b>
              <small>Cap. 1 al Cap. 4 · 14.2 MB WebP Cifrado</small>
              <Badge>
                <Icon name="shield" size={12} /> AES-256
              </Badge>
            </span>
            <button onClick={() => go("M5A")}>Leer sin Conexión →</button>
          </div>
          <div className="offline-item text-download">
            <Icon name="book" />
            <span>
              <b>Crónicas de Copán</b>
              <small>Prólogo · 1.8 MB Texto OLED</small>
            </span>
            <button onClick={() => go("M5A")}>Leer sin Conexión →</button>
          </div>
        </section>
        <section className="card digital-volume-card">
          <div className="panel-title">
            <div>
              <small>DESCARGA PERMANENTE</small>
              <h2>Tomos Digitales Compilados</h2>
            </div>
            <Badge tone="gold">COLECCIONISTA</Badge>
          </div>
          <div className="volume-product">
            <Cover small />
            <div>
              <h3>El Último Nahual — Tomo Digital #1</h3>
              <p>
                Capítulos 1 al 8 + 12 páginas de bocetos inéditos de @carlos_hn + Mapa de Copán en
                alta definición.
              </p>
              <span>70% ingreso neto al Mangala</span>
            </div>
          </div>
          {purchased && <Toast>Tomo Digital #1 adquirido y cifrado en tu biblioteca.</Toast>}
          <Button primary className="full" onClick={acquire} disabled={purchased}>
            <Icon name={purchased ? "check" : "download"} />{" "}
            {purchased
              ? "Tomo Digital adquirido"
              : "Adquirir Tomo Digital ($2.99 USD o 120 Tokens) →"}
          </Button>
          <small className="balance-caption">Saldo disponible: {tokens} Tokens</small>
        </section>
      </main>
      <MobileNav active="book" go={go} />
    </div>
  );
}

export { M1, M2, M3, M4, M5, M6, M7, M8, M9, M10, M11 };
