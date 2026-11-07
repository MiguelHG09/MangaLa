import { useState, type ReactNode } from "react";

type MobileView = "M1" | "M2" | "M3" | "M4" | "M5A" | "M6" | "M10" | "M7" | "M8" | "M9" | "M11";
type WebView = "W1" | "W2" | "W3" | "W4" | "W5A" | "W6" | "W7";
type View = MobileView | WebView;

const mobileViews: { id: MobileView; label: string }[] = [
  { id: "M1", label: "Acceso" },
  { id: "M2", label: "Inicio" },
  { id: "M3", label: "Torneo" },
  { id: "M4", label: "Obra y Merch" },
  { id: "M5A", label: "Lector" },
  { id: "M6", label: "Voto" },
  { id: "M10", label: "Pagos y Tokens" },
  { id: "M7", label: "Comunidad #Tags" },
  { id: "M8", label: "Pasaporte" },
  { id: "M9", label: "Autor" },
  { id: "M11", label: "Offline / Tomos" },
];

const webViews: { id: WebView; label: string }[] = [
  { id: "W1", label: "Landing" },
  { id: "W2", label: "Acceso" },
  { id: "W3", label: "Retención" },
  { id: "W4", label: "Ficha #Tags" },
  { id: "W5A", label: "Capítulo" },
  { id: "W6", label: "Finanzas y Tokens" },
  { id: "W7", label: "Duplas y Glosario" },
];

function Icon({ name, size = 20 }: { name: string; size?: number }) {
  const paths: Record<string, ReactNode> = {
    home: (
      <>
        <path d="M3 11 12 3l9 8" />
        <path d="M5 10v10h14V10M9 20v-6h6v6" />
      </>
    ),
    trophy: (
      <>
        <path d="M8 4h8v4c0 4-2 6-4 6s-4-2-4-6V4Z" />
        <path d="M8 6H4v2c0 3 2 4 5 4M16 6h4v2c0 3-2 4-5 4M12 14v4M8 21h8M9 18h6" />
      </>
    ),
    book: (
      <>
        <path d="M4 4h6a2 2 0 0 1 2 2v15a3 3 0 0 0-3-3H4V4Z" />
        <path d="M20 4h-6a2 2 0 0 0-2 2v15a3 3 0 0 1 3-3h5V4Z" />
      </>
    ),
    user: (
      <>
        <circle cx="12" cy="8" r="4" />
        <path d="M4 21c1-5 4-7 8-7s7 2 8 7" />
      </>
    ),
    search: (
      <>
        <circle cx="10" cy="10" r="6" />
        <path d="m15 15 5 5" />
      </>
    ),
    bookmark: <path d="M6 3h12v18l-6-4-6 4V3Z" />,
    upload: (
      <>
        <path d="M12 16V4m0 0L7 9m5-5 5 5" />
        <path d="M4 15v5h16v-5" />
      </>
    ),
    check: <path d="m5 12 4 4L19 6" />,
    lock: (
      <>
        <rect x="5" y="10" width="14" height="11" rx="2" />
        <path d="M8 10V7a4 4 0 0 1 8 0v3" />
      </>
    ),
    star: <path d="m12 2 3 6 7 .9-5 4.8 1.3 6.8L12 17l-6.3 3.5L7 13.7 2 8.9 9 8l3-6Z" />,
    phone: (
      <>
        <rect x="6" y="2" width="12" height="20" rx="3" />
        <path d="M10 5h4M11 19h2" />
      </>
    ),
    eye: (
      <>
        <path d="M2 12s4-6 10-6 10 6 10 6-4 6-10 6S2 12 2 12Z" />
        <circle cx="12" cy="12" r="2.5" />
      </>
    ),
    clock: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 7v5l4 2" />
      </>
    ),
    menu: (
      <>
        <path d="M4 7h16M4 12h16M4 17h16" />
      </>
    ),
    shield: (
      <>
        <path d="M12 2 4 5v6c0 5 3 9 8 11 5-2 8-6 8-11V5l-8-3Z" />
        <path d="m8 12 3 3 5-6" />
      </>
    ),
    coins: (
      <>
        <ellipse cx="9" cy="7" rx="6" ry="3" />
        <path d="M3 7v4c0 1.7 2.7 3 6 3 1 0 2-.1 2.8-.4M3 11v4c0 1.7 2.7 3 6 3h1" />
        <ellipse cx="16" cy="15" rx="5" ry="3" />
        <path d="M11 15v4c0 1.7 2.2 3 5 3s5-1.3 5-3v-4" />
      </>
    ),
    "credit-card": (
      <>
        <rect x="2" y="5" width="20" height="14" rx="2" />
        <path d="M2 10h20M6 15h4" />
        <rect x="15" y="13" width="3" height="2.5" rx=".5" />
      </>
    ),
    wallet: (
      <>
        <path d="M4 6h14a2 2 0 0 1 2 2v11H4a2 2 0 0 1-2-2V6a3 3 0 0 1 3-3h12v3" />
        <path d="M15 11h7v5h-7a2.5 2.5 0 0 1 0-5Z" />
      </>
    ),
    "shopping-bag": (
      <>
        <path d="M4 8h16l-1 13H5L4 8Z" />
        <path d="M8 10V6a4 4 0 0 1 8 0v4" />
      </>
    ),
    package: (
      <>
        <path d="m3 7 9-4 9 4-9 4-9-4Z" />
        <path d="M3 7v10l9 4 9-4V7M12 11v10M7 5l9 4" />
      </>
    ),
    tag: (
      <>
        <path d="M20 13 11 22 2 13V3h10l8 8a1.5 1.5 0 0 1 0 2Z" />
        <circle cx="7" cy="8" r="1.5" />
      </>
    ),
    award: (
      <>
        <circle cx="12" cy="9" r="6" />
        <path d="m8 14-2 8 6-3 6 3-2-8M12 6v6M9 9h6" />
      </>
    ),
    sparkles: (
      <>
        <path d="m12 2 1.4 4.6L18 8l-4.6 1.4L12 14l-1.4-4.6L6 8l4.6-1.4L12 2Z" />
        <path d="m19 14 .8 2.2L22 17l-2.2.8L19 20l-.8-2.2L16 17l2.2-.8L19 14ZM5 13l.7 2.3L8 16l-2.3.7L5 19l-.7-2.3L2 16l2.3-.7L5 13Z" />
      </>
    ),
    heart: (
      <path d="M20.8 5.8a5.5 5.5 0 0 0-7.8 0L12 6.9l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 22l8.8-8.4a5.5 5.5 0 0 0 0-7.8Z" />
    ),
    "alert-triangle": (
      <>
        <path d="M10.3 3.6 1.8 18.2A2 2 0 0 0 3.5 21h17a2 2 0 0 0 1.7-2.8L13.7 3.6a2 2 0 0 0-3.4 0Z" />
        <path d="M12 9v4M12 17h.01" />
      </>
    ),
    "bar-chart": (
      <>
        <path d="M4 20V10h4v10M10 20V4h4v16M16 20v-7h4v7M2 20h20" />
      </>
    ),
    unlock: (
      <>
        <rect x="5" y="10" width="14" height="11" rx="2" />
        <path d="M9 10V7a4 4 0 0 1 7.5-2" />
      </>
    ),
    mail: (
      <>
        <rect x="2" y="4" width="20" height="16" rx="2" />
        <path d="m3 6 9 7 9-7" />
      </>
    ),
    key: (
      <>
        <circle cx="8" cy="15" r="4" />
        <path d="m11 12 9-9M16 7l3 3M14 9l2 2" />
      </>
    ),
    "eye-off": (
      <>
        <path d="M3 3 21 21M10.6 10.7a2 2 0 0 0 2.7 2.7M9.9 4.3A10.7 10.7 0 0 1 12 4c6 0 10 8 10 8a17 17 0 0 1-2.1 3M6.6 6.6C3.8 8.4 2 12 2 12s4 8 10 8c1.3 0 2.5-.4 3.5-1" />
      </>
    ),
    laptop: (
      <>
        <rect x="4" y="4" width="16" height="12" rx="1.5" />
        <path d="M2 19h20M8 19l1-3h6l1 3" />
      </>
    ),
    crop: (
      <>
        <path d="M4 2v15a3 3 0 0 0 3 3h15M2 4h15a3 3 0 0 1 3 3v15" />
        <path d="M8 8h8v8H8z" />
      </>
    ),
    share: (
      <>
        <circle cx="18" cy="5" r="3" />
        <circle cx="6" cy="12" r="3" />
        <circle cx="18" cy="19" r="3" />
        <path d="m8.7 10.7 6.6-4.2M8.7 13.3l6.6 4.2" />
      </>
    ),
    download: (
      <>
        <path d="M12 3v12M7 10l5 5 5-5" />
        <path d="M4 18v3h16v-3" />
      </>
    ),
    users: (
      <>
        <circle cx="9" cy="8" r="4" />
        <path d="M2 21c.8-5 3.2-7 7-7s6.2 2 7 7M16 4a4 4 0 0 1 0 8M17 14c3 .5 4.5 2.7 5 6" />
      </>
    ),
    "pause-circle": (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M9 8v8M15 8v8" />
      </>
    ),
  };
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
    >
      {paths[name] ?? paths.book}
    </svg>
  );
}

function Balam({ size = 44 }: { size?: number }) {
  return (
    <svg
      className="balam"
      width={size}
      height={size}
      viewBox="0 0 64 64"
      aria-label="Balam, jaguar de MangaLa"
    >
      <path fill="#0A1F1C" d="M8 22 14 7l11 9h14L50 7l6 15-4 27-20 10L12 49Z" />
      <path fill="#F6EBD3" d="m15 19 9 2 8 12 8-12 9-2-4 25-13 8-13-8Z" />
      <path fill="#E8561E" d="m13 12 10 7-8-1Zm38 0-10 7 8-1ZM25 36l7-5 7 5-7 9Z" />
      <path fill="#5CC4A4" d="m20 27 8 2-5 4Zm24 0-8 2 5 4Z" />
      <circle cx="23" cy="29" r="1.6" fill="#0A1F1C" />
      <circle cx="41" cy="29" r="1.6" fill="#0A1F1C" />
    </svg>
  );
}

function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <span className={`logo ${compact ? "logo-compact" : ""}`}>
      <b>M</b>anga<b>L</b>a
    </span>
  );
}

function Cover({
  title = "El Último Nahual",
  small = false,
  variant = 1,
}: {
  title?: string;
  small?: boolean;
  variant?: number;
}) {
  return (
    <div className={`cover cover-${variant} ${small ? "cover-small" : ""}`}>
      <div className="cover-moon" />
      <div className="cover-temple">
        <i />
        <i />
        <i />
      </div>
      <div className="cover-jaguar">
        <span />
        <b />
      </div>
      <div className="cover-copy">
        <small>MangaLa Original</small>
        <strong>{title}</strong>
      </div>
    </div>
  );
}

function Badge({
  children,
  tone = "jade",
}: {
  children: ReactNode;
  tone?: "jade" | "gold" | "dark";
}) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}

function Button({
  children,
  onClick,
  primary = false,
  gold = false,
  disabled = false,
  className = "",
}: {
  children: ReactNode;
  onClick?: () => void;
  primary?: boolean;
  gold?: boolean;
  disabled?: boolean;
  className?: string;
}) {
  return (
    <button
      type="button"
      className={`btn ${primary ? "btn-primary" : gold ? "btn-gold" : "btn-secondary"} ${className}`}
      onClick={onClick}
      disabled={disabled}
    >
      {children}
    </button>
  );
}

function Toast({ children }: { children: ReactNode }) {
  return (
    <div className="toast">
      <Icon name="check" size={18} />
      {children}
    </div>
  );
}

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
      <button className="back-web" onClick={() => go("W1")}>
        ← Volver a la Web
      </button>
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
        <Button onClick={() => go("W2")}>Entrar a Mangala Web Studio →</Button>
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

export default function App() {
  const [webView, setWebView] = useState<WebView>("W1");
  const [mobilePreviewModal, setMobilePreviewModal] = useState<MobileView | null>(null);
  const [showDownloadAppModal, setShowDownloadAppModal] = useState(false);
  const [toast, setToast] = useState("");
  const [tokens, setTokens] = useState(250);
  const [checkoutCategory, setCheckoutCategory] = useState<"tokens" | "presale" | "pass">("tokens");

  const goWeb = (view: WebView) => {
    setMobilePreviewModal(null);
    setWebView(view);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const goMobilePreview = (view: MobileView) => {
    setMobilePreviewModal(view);
  };

  const openCheckout = (category: "tokens" | "presale" | "pass") => {
    setCheckoutCategory(category);
    setMobilePreviewModal("M10");
  };

  return (
    <div className="app-root web-only-root">
      <div className="web-shell">
        {webView === "W1" && (
          <W1 goMobile={() => setShowDownloadAppModal(true)} go={goWeb} />
        )}
        {webView === "W2" && <W2 go={goWeb} />}
        {webView === "W3" && <W3 go={goWeb} />}
        {webView === "W4" && <W4 go={goWeb} />}
        {webView === "W5A" && (
          <W5 go={goWeb} goMobile={() => goMobilePreview("M4")} />
        )}
        {webView === "W6" && <W6 go={goWeb} />}
        {webView === "W7" && (
          <W7 go={goWeb} goMobile={() => goMobilePreview("M9")} />
        )}
      </div>

      {showDownloadAppModal && (
        <div
          className="modal-backdrop"
          onClick={() => setShowDownloadAppModal(false)}
        >
          <div
            className="card publish-modal"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="success-ring">
              <Icon name="phone" size={34} />
            </div>
            <Badge tone="gold">APP MÓVIL LECTOR · REACT NATIVE (EXPO)</Badge>
            <h2>Descarga MangaLa en tu Celular</h2>
            <p>
              La experiencia de lectura inmersiva, desbloqueo con Tokens y voto
              Proof-of-Read vive en nuestra App Móvil oficial para iOS y Android.
            </p>
            <div
              style={{
                display: "flex",
                justifyContent: "center",
                margin: "18px 0",
              }}
            >
              <div className="qr-card" style={{ maxWidth: "320px" }}>
                <QR />
                <span>
                  <b>Escanea con Expo Go / Cámara</b>
                  Disponible para iOS y Android · 100% libre de anuncios
                </span>
              </div>
            </div>
            <div className="modal-actions">
              <Button onClick={() => setShowDownloadAppModal(false)}>
                Cerrar
              </Button>
              <Button
                primary
                onClick={() => {
                  setShowDownloadAppModal(false);
                  goWeb("W2");
                }}
              >
                Soy Autor · Ir al Mangala Web Studio →
              </Button>
            </div>
          </div>
        </div>
      )}

      {mobilePreviewModal && (
        <div
          className="modal-backdrop"
          onClick={() => setMobilePreviewModal(null)}
        >
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: "12px",
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                width: "390px",
                background: "#0a1f1c",
                padding: "8px 14px",
                borderRadius: "12px",
                border: "1px solid #367a70",
              }}
            >
              <span style={{ fontSize: "12px", color: "#5cc4a4" }}>
                Simulador en Vivo · Vista Lector Móvil
              </span>
              <Button onClick={() => setMobilePreviewModal(null)}>
                × Volver al Web Studio
              </Button>
            </div>
            <div className="phone-shell">
              {mobilePreviewModal === "M1" && <M1 go={goMobilePreview} />}
              {mobilePreviewModal === "M2" && (
                <M2 go={goMobilePreview} tokens={tokens} />
              )}
              {mobilePreviewModal === "M3" && <M3 go={goMobilePreview} />}
              {mobilePreviewModal === "M4" && (
                <M4
                  go={goMobilePreview}
                  tokens={tokens}
                  setTokens={setTokens}
                  onCheckout={openCheckout}
                />
              )}
              {mobilePreviewModal === "M5A" && <M5 go={goMobilePreview} />}
              {mobilePreviewModal === "M6" && (
                <M6
                  go={goMobilePreview}
                  tokens={tokens}
                  setTokens={setTokens}
                />
              )}
              {mobilePreviewModal === "M10" && (
                <M10
                  go={goMobilePreview}
                  tokens={tokens}
                  setTokens={setTokens}
                  initialCategory={checkoutCategory}
                />
              )}
              {mobilePreviewModal === "M7" && <M7 go={goMobilePreview} />}
              {mobilePreviewModal === "M8" && <M8 go={goMobilePreview} />}
              {mobilePreviewModal === "M9" && <M9 go={goMobilePreview} />}
              {mobilePreviewModal === "M11" && (
                <M11
                  go={goMobilePreview}
                  tokens={tokens}
                  setTokens={setTokens}
                />
              )}
            </div>
          </div>
        </div>
      )}

      {toast && (
        <div className="global-toast">
          <Icon name="check" />
          {toast}
        </div>
      )}
    </div>
  );
}
