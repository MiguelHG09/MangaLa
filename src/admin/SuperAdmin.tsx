import { useEffect, useState } from "react";
import { Badge, Balam, Button, Cover, Icon, Logo, Toast } from "../components/ui";
import { MangalaActivation } from "../web/MangalaActivation";
import { ChangePasswordForm, PasswordRecovery } from "../web/PasswordForms";
import { WebRegister } from "../web/WebRegister";
import { KycQueue } from "./KycQueue";
import { PresaleCampaigns } from "./PresaleCampaigns";
import { QuarantineReview } from "./QuarantineReview";
import { ReportsQueue } from "./ReportsQueue";
import { TournamentEnrollments } from "./TournamentEnrollments";
import { ApiError, apiRequest, clearSessionToken, saveSessionToken } from "../api/client";
import {
  type AdminCategoryRow,
  type AdminTagRow,
  type AdminTournamentRow,
  type AdminUserRow,
  type AdminWorkRow,
  type EscrowCampaign,
  type AuditLogRow,
  type PayoutRow,
  type RevenueRow,
  type TokenPackRow,
  createCategory,
  createTag,
  createTournament,
  createUser,
  declareWinner,
  deleteUser,
  resetUserPassword,
  describeApiError,
  fetchCatalog,
  fetchDashboard,
  fetchPricing,
  fetchTournaments,
  fetchUsers,
  formatDate,
  reviewPayout,
  savePricing,
  saveTokenPackage,
  toggleTag,
  updateUserStatus,
  updateWorkModeration,
} from "./adminApi";

export type SuperAdminTab = "SA1" | "SA2" | "SA3" | "SA4" | "SA5";

export interface SessionUser {
  username: string;
  email: string;
  fullName: string;
  role: "SUPERADMIN" | "MANGALA" | "READER";
  penName?: string;
  countryCode: string;
}

export function WebLogin({
  onBack,
  onLoginSuccess,
  notice,
  activationUser,
  onCancelActivation,
}: {
  onBack: () => void;
  /** Usuario con sesión pero sin perfil Mangala: abre directamente el paso de activación (HU-04). */
  activationUser?: SessionUser | null;
  onCancelActivation?: () => void;
  /** Motivo por el que se pidió iniciar sesión (p. ej. acceso a la Consola sin rol). */
  notice?: string;
  onLoginSuccess: (user: SessionUser, target: "SA1" | "W3" | "W4") => void;
}) {
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [loading, setLoading] = useState(false);
  const [pendingUser, setPendingUser] = useState<SessionUser | null>(activationUser ?? null);
  // HU-01: "Crear cuenta" en la web; al terminar sigue la activación Mangala (HU-04).
  // HU-03: "¿Olvidaste tu contraseña?" abre la recuperación con código.
  const [mode, setMode] = useState<"login" | "register" | "forgot">("login");
  const [loginNotice, setLoginNotice] = useState("");
  // HU-03: entró con una contraseña temporal (SA5): debe elegir la suya antes de seguir.
  const [forced, setForced] = useState<{ user: SessionUser; target: "SA1" | "W3" | "W4"; hasProfile: boolean } | null>(null);

  // Autocompletan solo el usuario: las contraseñas de las cuentas semilla viven en el .env
  // del Raspberry Pi y se comparten en privado (nunca dentro del código público del Web Studio).
  const fillSuperAdmin = () => {
    setIdentifier("admin");
    setPassword("");
    setErrorMsg("");
  };

  const fillPruebaCreator = () => {
    setIdentifier("prueba");
    setPassword("");
    setErrorMsg("");
  };

  const handleLogin = async (targetOverride?: "SA1" | "W3" | "W4") => {
    setErrorMsg("");
    setLoading(true);
    const cleanId = identifier.trim().toLowerCase();

    // No reutilizar el token de una sesión anterior mientras se valida la nueva.
    clearSessionToken();
    try {
      const data = await apiRequest<{
        access_token?: string;
        role?: SessionUser["role"];
        user?: { username?: string; email?: string; full_name?: string; role?: SessionUser["role"]; country_code?: string };
        mangala_profile?: { pen_name?: string } | null;
        must_change_password?: boolean;
      }>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ identifier: identifier.trim(), password }),
      });
      // HU-03: conserva el JWT para que W4, W6 y SA1–SA5 llamen a la API con sesión real.
      if (typeof data.access_token === "string") saveSessionToken(data.access_token);
      const role = data.role || data.user?.role || "MANGALA";
      const sessionUser: SessionUser = {
        username: data.user?.username || cleanId,
        email: data.user?.email || `${cleanId}@mangala.lat`,
        fullName: data.user?.full_name || "Usuario MangaLa",
        role,
        penName: data.mangala_profile?.pen_name || undefined,
        countryCode: data.user?.country_code || "HN",
      };
      setLoading(false);
      setLoginNotice("");
      // HU-03: con contraseña temporal primero se elige una propia.
      if (data.must_change_password) {
        setForced({
          user: sessionUser,
          target: targetOverride || (role === "SUPERADMIN" ? "SA1" : "W3"),
          hasProfile: Boolean(data.mangala_profile),
        });
        return;
      }
      // HU-04: una cuenta sin perfil Mangala completa la activación antes de entrar al Estudio.
      if (role !== "SUPERADMIN" && !data.mangala_profile) {
        setPendingUser(sessionUser);
        return;
      }
      onLoginSuccess(
        sessionUser,
        targetOverride || (role === "SUPERADMIN" ? "SA1" : "W3"),
      );
      return;
    } catch (error) {
      // El servidor respondió (credenciales inválidas, cuenta suspendida…): mostrar su motivo.
      if (error instanceof ApiError && error.status !== 0) {
        setLoading(false);
        setErrorMsg(error.message);
        return;
      }
      // Sin conexión: continúa con el modo demostración de las cuentas semilla.
    }

    // Sin respuesta válida del backend: no reutilizar el token de una sesión anterior.
    clearSessionToken();
    setLoading(false);
    // Modo demostración sin servidor: SOLO en desarrollo local (npm run dev), nunca en el sitio
    // publicado. No compara contraseñas: cualquier contraseña escrita aquí quedaría expuesta en el bundle.
    if (
      import.meta.env.DEV &&
      (cleanId === "admin" || cleanId === "admin@mangala.lat")
    ) {
      onLoginSuccess(
        {
          username: "admin",
          email: "admin@mangala.lat",
          fullName: "SuperAdmin Editorial MangaLa",
          role: "SUPERADMIN",
          countryCode: "HN",
        },
        "SA1",
      );
      return;
    }

    if (
      import.meta.env.DEV &&
      (cleanId === "prueba" ||
        cleanId === "prueba@mangala.lat" ||
        cleanId === "carlos_hn" ||
        cleanId === "carlos.mangala@studio.hn")
    ) {
      onLoginSuccess(
        {
          username: "prueba",
          email: "prueba@mangala.lat",
          fullName: "Usuario de Prueba (Lector & Mangala)",
          role: "MANGALA",
          penName: "@prueba_hn",
          countryCode: "HN",
        },
        targetOverride || "W3",
      );
      return;
    }

    setErrorMsg(
      "No pudimos conectar con el servidor de MangaLa. Revisa tu conexión e inténtalo de nuevo.",
    );
  };

  return (
    <div className="web-page studio-login">
      <header className="studio-subhead">
        <Button onClick={onBack}>← Volver a la Página Principal</Button>
        <div>
          <Balam size={34} />
          <Logo compact />
          <span>Acceso Unificado Web · Studio & SuperAdmin</span>
        </div>
        <Badge>Autenticación Nativa · PostgreSQL 16 (3FN)</Badge>
      </header>
      <main className="login-main">
        <div className="login-heading">
          <small>PORTAL WEB DE CREADORES Y ADMINISTRACIÓN</small>
          <h1>{pendingUser ? "Un paso más para tu Estudio" : "Inicia sesión o activa tu Estudio Mangala"}</h1>
          <p>
            {pendingUser ? (
              <>
                Completa tu perfil de creador para publicar obras, inscribirte al Torneo y recibir
                regalías.
              </>
            ) : (
              <>
                Si ingresas con credenciales de <b>SuperAdmin</b>, accederás directamente al{" "}
                <b>Dashboard de Ingresos de Plataforma (SA1)</b>. Si ingresas como <b>Mangala</b>,
                abrirás tu Estudio Creativo.
              </>
            )}
          </p>
        </div>

        {notice && (
          <div className="form-alert form-alert-error" role="alert">
            <Icon name="lock" size={18} />
            <div>
              <b>Acceso restringido</b>
              <span>{notice}</span>
            </div>
          </div>
        )}

        {!pendingUser && (
          <div className="mode-switch" role="tablist" aria-label="Acceso">
            <Button primary={mode === "login"} onClick={() => setMode("login")}>
              Iniciar sesión
            </Button>
            <Button primary={mode === "register"} onClick={() => setMode("register")}>
              Crear cuenta nueva
            </Button>
          </div>
        )}

        {!pendingUser && mode === "login" && (
        <section
          className="card"
          style={{
            marginBottom: "18px",
            padding: "14px 18px",
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "12px",
            borderColor: "var(--amber)",
            background: "var(--amber-soft)",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <Icon name="shield" size={22} />
            <div>
              <strong style={{ display: "block", color: "var(--ink)" }}>
                Cuentas Semilla Activas en PostgreSQL 16 (Raspberry Pi)
              </strong>
              <small style={{ color: "var(--ink-2)" }}>
                Elige un perfil para autocompletar el usuario, escribe la
                contraseña que te compartió tu equipo y pulsa Entrar.
              </small>
            </div>
          </div>
          <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
            <Button gold onClick={fillSuperAdmin}>
              <Icon name="shield" size={16} /> SuperAdmin (@admin)
            </Button>
            <Button onClick={fillPruebaCreator}>
              <Icon name="user" size={16} /> Estudio Mangala (@prueba)
            </Button>
          </div>
        </section>
        )}

        {forced ? (
          <section className="card login-card">
            <ChangePasswordForm
              forced
              username={forced.user.username}
              onChanged={() => {
                const next = forced;
                setForced(null);
                setPassword("");
                if (next.user.role !== "SUPERADMIN" && !next.hasProfile) setPendingUser(next.user);
                else onLoginSuccess(next.user, next.target);
              }}
              onCancel={() => {
                clearSessionToken();
                setForced(null);
                setPassword("");
              }}
            />
          </section>
        ) : !pendingUser && mode === "forgot" ? (
          <PasswordRecovery
            initialIdentifier={identifier}
            onCancel={() => setMode("login")}
            onDone={(message) => {
              setMode("login");
              setPassword("");
              setLoginNotice(message);
            }}
          />
        ) : !pendingUser && mode === "register" ? (
          <WebRegister onRegistered={(user) => setPendingUser(user)} />
        ) : pendingUser ? (
          <MangalaActivation
            user={pendingUser}
            onActivated={(user) => onLoginSuccess(user, "W3")}
            onCancel={() => {
              setPendingUser(null);
              onCancelActivation?.();
            }}
          />
        ) : (
        <section className="card login-card">
          <form
            className="login-column"
            onSubmit={(e) => e.preventDefault()}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.target as HTMLElement).tagName === "INPUT") {
                e.preventDefault();
                if (!loading && identifier.trim() && password) void handleLogin();
              }
            }}
          >
            <div className="column-title">
              <span>01</span>
              <div>
                <h2>Acceso Nativo Seguro</h2>
                <p>Sin OAuth2 de terceros · JWT + Bcrypt</p>
              </div>
            </div>
            <label className="web-field icon-field">
              <span>Usuario o correo electrónico</span>
              <span>
                <Icon name="mail" size={17} />
                <input
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="admin o prueba@mangala.lat"
                  autoComplete="username"
                  spellCheck={false}
                />
              </span>
            </label>
            <label className="web-field icon-field">
              <span>Contraseña</span>
              <span>
                <Icon name="key" size={17} />
                <input
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  autoComplete="current-password"
                />
                <button
                  type="button"
                  aria-label={showPassword ? "Ocultar contraseña" : "Mostrar contraseña"}
                  onClick={() => setShowPassword((v) => !v)}
                >
                  <Icon name={showPassword ? "eye-off" : "eye"} size={17} />
                </button>
              </span>
            </label>

            {loginNotice && !errorMsg && (
              <div className="form-alert form-alert-ok" role="status">
                <Icon name="shield" size={18} />
                <div>
                  <span>{loginNotice}</span>
                </div>
              </div>
            )}

            {errorMsg && (
              <div className="form-alert form-alert-error" role="alert">
                <Icon name="alert-triangle" size={18} />
                <div>
                  <b>No pudimos iniciar sesión</b>
                  <span>{errorMsg}</span>
                </div>
              </div>
            )}

            <Button
              primary
              disabled={loading || !identifier.trim() || !password}
              onClick={() => void handleLogin()}
            >
              {loading
                ? "Verificando…"
                : identifier.trim().toLowerCase() === "admin"
                  ? "Iniciar Sesión en Dashboard de Ingresos (SA1) →"
                  : "Entrar al Mangala Web Studio →"}
            </Button>
            <button
              type="button"
              className="link-button"
              style={{ marginTop: 10, alignSelf: "flex-start" }}
              onClick={() => {
                setErrorMsg("");
                setMode("forgot");
              }}
            >
              ¿Olvidaste tu contraseña?
            </button>
            <small
              className="block-muted"
              style={{ marginTop: 12, display: "flex", alignItems: "center", gap: 6 }}
            >
              <Icon name="lock" size={13} /> Cada inicio de sesión queda auditado en{" "}
              <code>security_audit_logs</code>.
            </small>
          </form>

          <div className="login-column">
            <div className="column-title">
              <span>02</span>
              <div>
                <h2>¿Primera vez como creador?</h2>
                <p>Activa tu Estudio Mangala después de entrar</p>
              </div>
            </div>
            <ol className="activation-steps">
              <li>
                <b>Inicia sesión</b> con tu cuenta de lector de la App MangaLa.
              </li>
              <li>
                <b>Completa tu perfil Mangala:</b> pseudónimo, rol creativo, teléfono verificado y
                cuenta bancaria local para tus regalías.
              </li>
              <li>
                <b>Firma la Declaración Jurada</b> de autoría 100% original. Sin ella no se activa
                el Estudio.
              </li>
            </ol>
            <p className="block-muted">
              Si tu cuenta ya es Mangala, entrarás directo a tu Estudio (W3). Las cuentas SuperAdmin
              abren la Consola (SA1).
            </p>
          </div>
        </section>
        )}
      </main>
    </div>
  );
}

const usdFmt = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const hnlFmt = new Intl.NumberFormat("es-HN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const usd = (amount: number) => `$${usdFmt.format(amount)} USD`;
const hnl = (amountUsd: number, rate: number) => `L ${hnlFmt.format(amountUsd * rate)} HNL`;
const PAYOUT_LABEL: Record<string, string> = {
  PENDING_REVIEW: "En revisión",
  APPROVED: "Aprobado",
  PAID: "Pagado",
  REJECTED: "Rechazado",
};

export function SuperAdminConsole({
  activeTab,
  setActiveTab,
  sessionUser,
  onLogout,
  onOpenStudio,
}: {
  activeTab: SuperAdminTab;
  setActiveTab: (tab: SuperAdminTab) => void;
  sessionUser: SessionUser;
  onLogout: () => void;
  onOpenStudio: () => void;
}) {
  const [bannerToast, setBannerToast] = useState("");
  const [errorBanner, setErrorBanner] = useState("");
  /** live = datos de PostgreSQL · offline = sin conexión, se muestran datos de ejemplo. */
  const [syncState, setSyncState] = useState<"loading" | "live" | "offline">("loading");
  const [syncDetail, setSyncDetail] = useState("");

  // SA1 State — Ingresos, Escrow y Liquidaciones
  const [kpis, setKpis] = useState({
    gmvUsd: 3955.63,
    netRevenueUsd: 949.35,
    escrowHeldUsd: 1032,
    activeUsers: 6,
    worksInReview: 1,
  });
  const [revenueRows, setRevenueRows] = useState<RevenueRow[]>([
    {
      title: "Desbloqueo de Capítulos y Tomos Digitales",
      rule: "70% Autor / 30% Plataforma",
      grossUsd: 1890,
      platformFeeUsd: 567,
      creatorNetUsd: 1323,
    },
    {
      title: "Preventa Física Ganador Torneo (Balam Escrow)",
      rule: "90% Imprenta+Autor / 10% Plataforma",
      grossUsd: 1032,
      platformFeeUsd: 103.2,
      creatorNetUsd: 928.8,
    },
    {
      title: "Propinas Directas en Votos y MangaLa Pass",
      rule: "90% Autor / 10% Plataforma",
      grossUsd: 1033.63,
      platformFeeUsd: 279.15,
      creatorNetUsd: 754.48,
    },
  ]);
  const [escrowTitle, setEscrowTitle] = useState("El Último Nahual");
  const [escrowGoal, setEscrowGoal] = useState(100);
  const [payouts, setPayouts] = useState<PayoutRow[]>([
    {
      id: 2,
      folio: "#ML-HN-51904",
      penName: "@carlos_hn",
      authorName: "Carlos Hernández [HN]",
      amountUsd: 320.0,
      amountLocal: 7920.0,
      bankName: "Banco Atlántida / BAC Honduras (****-7710)",
      status: "PENDING_REVIEW",
      requestedAt: "Hoy, 09:15 AM",
    },
    {
      id: 1,
      folio: "#ML-HN-42850",
      penName: "@prueba_hn",
      authorName: "Usuario Prueba [HN]",
      amountUsd: 250.0,
      amountLocal: 6187.5,
      bankName: "Banco Atlántida (HN) (****-4821)",
      status: "PAID",
      requestedAt: "05 Nov 2026",
    },
  ]);
  const [escrowCopies, setEscrowCopies] = useState(86);
  const [campaigns, setCampaigns] = useState<EscrowCampaign[]>([]);

  // SA2 State — Obras por Autor, Moderación, Categorías y #Tags
  const [authorFilter, setAuthorFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [editingWorkId, setEditingWorkId] = useState<number | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editCategory, setEditCategory] = useState("");
  const [editRating, setEditRating] = useState("PLUS_16");

  const [works, setWorks] = useState<AdminWorkRow[]>([
    {
      id: 5,
      title: "La Leyenda del Cadejo Negro",
      slug: "la-leyenda-del-cadejo-negro",
      authorPenName: "@carlos_hn",
      authorName: "Carlos Hernández",
      country: "HN",
      format: "MANGA_COMIC",
      ageRating: "PLUS_16",
      categoryName: "Terror Folclórico Regional",
      tags: ["#FantasíaOscura", "#Honduras", "#FolcloreCA"],
      chaptersCount: 1,
      verifiedVotes: 0,
      verifiedReaders: 0,
      moderationStatus: "IN_REVIEW",
      updatedAt: "Hace 18 min",
    },
    {
      id: 1,
      title: "El Último Nahual",
      slug: "el-ultimo-nahual",
      authorPenName: "@prueba_hn",
      authorName: "Usuario Prueba (Estudio Mangala)",
      country: "HN",
      format: "MANGA_COMIC",
      ageRating: "PLUS_16",
      categoryName: "Fantasía Mesoamericana / Acción",
      tags: ["#MitologíaMaya", "#Nahual", "#Acción", "#Honduras"],
      chaptersCount: 4,
      verifiedVotes: 418,
      verifiedReaders: 512,
      moderationStatus: "PUBLISHED",
      updatedAt: "06 Nov 2026",
    },
    {
      id: 2,
      title: "Crónicas de Copán",
      slug: "cronicas-de-copan",
      authorPenName: "@elena_gt",
      authorName: "Elena Morales",
      country: "GT",
      format: "NOVELA_LIGERA",
      ageRating: "PLUS_13",
      categoryName: "Fantasía Histórica / Misterio",
      tags: ["#MitologíaMaya", "#NovelaLigera", "#Misterio"],
      chaptersCount: 3,
      verifiedVotes: 342,
      verifiedReaders: 405,
      moderationStatus: "PUBLISHED",
      updatedAt: "05 Nov 2026",
    },
    {
      id: 3,
      title: "Sombra de Jade",
      slug: "sombra-de-jade",
      authorPenName: "@sofia_sv",
      authorName: "Sofía Rivas",
      country: "SV",
      format: "WEBTOON_VERTICAL",
      ageRating: "PLUS_13",
      categoryName: "Acción / Sobrenatural",
      tags: ["#Acción", "#FolcloreCA"],
      chaptersCount: 2,
      verifiedVotes: 189,
      verifiedReaders: 245,
      moderationStatus: "PUBLISHED",
      updatedAt: "04 Nov 2026",
    },
    {
      id: 4,
      title: "Ecos del Morazán (Joya Oculta)",
      slug: "ecos-del-morazan",
      authorPenName: "@carlos_hn",
      authorName: "Carlos Hernández",
      country: "HN",
      format: "MANGA_COMIC",
      ageRating: "PLUS_16",
      categoryName: "Cyberpunk Centroamericano",
      tags: ["#Honduras", "#CyberpunkCA", "#Seinen"],
      chaptersCount: 2,
      verifiedVotes: 94,
      verifiedReaders: 178,
      moderationStatus: "PUBLISHED",
      updatedAt: "02 Nov 2026",
    },
  ]);

  const [categories, setCategories] = useState<AdminCategoryRow[]>([
    {
      id: 1,
      slug: "fantasia-mesoamericana",
      name: "Fantasía Mesoamericana / Acción",
      description: "Cosmovisión maya, lenca y nahual con acción épica.",
      isActive: true,
    },
    {
      id: 2,
      slug: "fantasia-historica",
      name: "Fantasía Histórica / Misterio",
      description: "Misterios arqueológicos, códices y crónicas.",
      isActive: true,
    },
    {
      id: 3,
      slug: "accion-sobrenatural",
      name: "Acción / Sobrenatural",
      description: "Batallas urbanas contra leyendas regionales.",
      isActive: true,
    },
    {
      id: 4,
      slug: "cyberpunk-centroamericano",
      name: "Cyberpunk Centroamericano",
      description: "Ciencia ficción especulativa en Centroamérica.",
      isActive: true,
    },
    {
      id: 5,
      slug: "terror-folclorico",
      name: "Terror Folclórico Regional",
      description: "El Cadejo, La Siguanaba y mitos oscuros.",
      isActive: true,
    },
    {
      id: 6,
      slug: "novela-ligera-regional",
      name: "Novela Ligera / Narrativa Ilustrada",
      description: "Prosa seriada con ilustraciones y glosario.",
      isActive: true,
    },
  ]);
  const [newCategoryName, setNewCategoryName] = useState("");
  const [newCategoryDesc, setNewCategoryDesc] = useState("");

  const [tags, setTags] = useState<AdminTagRow[]>([
    { id: 1, slug: "#MitologíaMaya", displayName: "Mitología Maya", tagType: "THEME", isActive: true },
    { id: 2, slug: "#Nahual", displayName: "Nahual", tagType: "THEME", isActive: true },
    { id: 3, slug: "#Acción", displayName: "Acción", tagType: "THEME", isActive: true },
    { id: 4, slug: "#FantasíaOscura", displayName: "Fantasía Oscura", tagType: "MOOD", isActive: true },
    { id: 5, slug: "#Honduras", displayName: "Honduras", tagType: "REGION", isActive: true },
    { id: 6, slug: "#CyberpunkCA", displayName: "Cyberpunk CA", tagType: "THEME", isActive: true },
    { id: 7, slug: "#NovelaLigera", displayName: "Novela Ligera", tagType: "THEME", isActive: true },
    { id: 8, slug: "#FolcloreCA", displayName: "Folclore Centroamericano", tagType: "THEME", isActive: true },
    { id: 9, slug: "#Seinen", displayName: "Seinen (+16)", tagType: "MOOD", isActive: true },
    { id: 10, slug: "#Misterio", displayName: "Misterio Arqueológico", tagType: "MOOD", isActive: true },
  ]);
  const [newTagSlug, setNewTagSlug] = useState("");
  const [newTagType, setNewTagType] = useState<"THEME" | "REGION" | "MOOD">("THEME");

  // SA3 State — Concursos / Torneos Mensuales
  const [tournaments, setTournaments] = useState<AdminTournamentRow[]>([
    {
      id: 1,
      name: "Torneo Mensual Noviembre 2026 — Liga Serializados",
      league: "SERIALIZADOS",
      format: "ALL (Manga, Webtoon y Novela Ligera)",
      startsAt: "2026-11-01",
      endsAt: "2026-11-30",
      genreFreezeAt: "2026-11-23",
      status: "ACTIVE",
      minVerifiedReaders: 30,
      proofMinScrollPct: 75,
      proofMinSeconds: 45,
      presaleGoalCopies: 100,
      prizeDescription:
        "Financiamiento de Pre-orden Física (100 copias en Balam Escrow) + Línea de Merch Oficial",
      winnerWorkTitle: "El Último Nahual (@prueba_hn)",
      enrollments: [],
      quarantinePending: 0,
    },
    {
      id: 2,
      name: "Torneo Mensual Noviembre 2026 — Liga Novatos",
      league: "NOVATOS",
      format: "ALL (Manga, Webtoon y Novela Ligera)",
      startsAt: "2026-11-01",
      endsAt: "2026-11-30",
      genreFreezeAt: "2026-11-23",
      status: "ACTIVE",
      minVerifiedReaders: 30,
      proofMinScrollPct: 75,
      proofMinSeconds: 45,
      presaleGoalCopies: 100,
      prizeDescription:
        "Boost Editorial 48h + Pre-orden Física de 100 copias + Insignia Campeón Novato",
      enrollments: [],
      quarantinePending: 0,
    },
  ]);
  const [tourName, setTourName] = useState(
    "Torneo Especial Diciembre 2026 — Copa Mesoamericana",
  );
  const [tourLeague, setTourLeague] = useState<"NOVATOS" | "SERIALIZADOS" | "ABIERTA">(
    "NOVATOS",
  );
  const [tourFormat, setTourFormat] = useState("ALL");
  const [tourStarts, setTourStarts] = useState("2026-12-01");
  const [tourEnds, setTourEnds] = useState("2026-12-31");
  const [tourFreeze, setTourFreeze] = useState("2026-12-24");
  const [tourMinReaders, setTourMinReaders] = useState(30);
  const [tourMinScroll, setTourMinScroll] = useState(75);
  const [tourMinSeconds, setTourMinSeconds] = useState(45);
  const [tourGoalCopies, setTourGoalCopies] = useState(100);
  const [tourPrize, setTourPrize] = useState(
    "Tiraje físico de 100 copias en Balam Escrow + Merch Oficial + Destacado Hero",
  );

  // SA4 State — Configuración de Precios por Tokens y Comisiones
  const [chapterTokensCost, setChapterTokensCost] = useState(15);
  const [volumeTokensCost, setVolumeTokensCost] = useState(120);
  const [suggestedTipTokens, setSuggestedTipTokens] = useState(20);
  const [platformChapterFeePct, setPlatformChapterFeePct] = useState(30);
  const [platformTipFeePct, setPlatformTipFeePct] = useState(10);
  const [mangalaPassUsd, setMangalaPassUsd] = useState(2.99);
  const [presaleUnitUsd, setPresaleUnitUsd] = useState(12.0);
  const [exchangeRateHnl, setExchangeRateHnl] = useState(24.75);

  const [tokenPacks, setTokenPacks] = useState<TokenPackRow[]>([
    {
      id: 1,
      code: "STARTER_60",
      name: "Paquete Inicial — 60 Tokens",
      baseTokens: 60,
      bonusTokens: 0,
      priceUsd: 1.99,
      isActive: true,
    },
    {
      id: 2,
      code: "POPULAR_200",
      name: "Paquete Popular — 200 Tokens (+20 Bono)",
      baseTokens: 200,
      bonusTokens: 20,
      priceUsd: 4.99,
      isActive: true,
    },
    {
      id: 3,
      code: "PRO_500",
      name: "Cofre Mangala — 500 Tokens (+80 Bono)",
      baseTokens: 500,
      bonusTokens: 80,
      priceUsd: 9.99,
      isActive: true,
    },
  ]);

  // SA5 State — Seguridad, Usuarios y Bitácora
  const [users, setUsers] = useState<AdminUserRow[]>([
    {
      id: 1,
      username: "admin",
      email: "admin@mangala.lat",
      fullName: "SuperAdmin Editorial MangaLa",
      countryCode: "HN",
      role: "SUPERADMIN",
      status: "ACTIVE",
      kycStatus: "VERIFIED",
      tokenBalance: 9999,
      worksCount: 0,
      isSelf: true,
      isProtected: true,
    },
    {
      id: 2,
      username: "prueba",
      email: "prueba@mangala.lat",
      fullName: "Usuario de Prueba (Lector & Mangala)",
      countryCode: "HN",
      role: "MANGALA",
      status: "ACTIVE",
      penName: "@prueba_hn",
      kycStatus: "VERIFIED",
      tokenBalance: 250,
      worksCount: 1,
    },
    {
      id: 3,
      username: "carlos_hn",
      email: "carlos.hn@mangala.lat",
      fullName: "Carlos Hernández",
      countryCode: "HN",
      role: "MANGALA",
      status: "ACTIVE",
      penName: "@carlos_hn",
      kycStatus: "VERIFIED",
      tokenBalance: 180,
      worksCount: 2,
    },
    {
      id: 4,
      username: "elena_gt",
      email: "elena.gt@mangala.lat",
      fullName: "Elena Morales",
      countryCode: "GT",
      role: "MANGALA",
      status: "ACTIVE",
      penName: "@elena_gt",
      kycStatus: "VERIFIED",
      tokenBalance: 140,
      worksCount: 1,
    },
    {
      id: 5,
      username: "sofia_sv",
      email: "sofia.sv@mangala.lat",
      fullName: "Sofía Rivas",
      countryCode: "SV",
      role: "MANGALA",
      status: "ACTIVE",
      penName: "@sofia_sv",
      kycStatus: "PENDING",
      tokenBalance: 95,
      worksCount: 1,
    },
    {
      id: 6,
      username: "marco_lector",
      email: "marco.hn@mangala.lat",
      fullName: "Marco Valladares (Lector Verificado)",
      countryCode: "HN",
      role: "READER",
      status: "ACTIVE",
      kycStatus: "N/A",
      tokenBalance: 110,
      worksCount: 0,
    },
  ]);

  const [newUsername, setNewUsername] = useState("");
  const [newEmail, setNewEmail] = useState("");
  const [newFullName, setNewFullName] = useState("");
  // Las cuentas Mangala no se crean aquí: la persona activa su Estudio en W2 (teléfono con código y banco).
  const [newRole, setNewRole] = useState<"READER" | "SUPERADMIN">("READER");
  const [newCountry, setNewCountry] = useState("HN");
  // Sin contraseña por defecto: se escribe o se genera una aleatoria y se comparte en privado.
  const [newPassword, setNewPassword] = useState("");
  const [newBirthDate, setNewBirthDate] = useState("");
  const [newTokens, setNewTokens] = useState(0);

  const [auditLogs, setAuditLogs] = useState<AuditLogRow[]>([
    {
      id: 1,
      action: "LOGIN_OK",
      actor: "@admin",
      target: "@admin",
      severity: "INFO",
      details: "Ingreso a Consola SuperAdmin (SA1 Dashboard de Ingresos).",
      timestamp: "Hace 1 min",
    },
    {
      id: 2,
      action: "WORK_IN_REVIEW",
      actor: "@carlos_hn",
      target: "La Leyenda del Cadejo Negro",
      severity: "INFO",
      details: "Obra enviada a cola de moderación editorial (SA2).",
      timestamp: "Hace 18 min",
    },
    {
      id: 3,
      action: "PAYOUT_REQUESTED",
      actor: "@carlos_hn",
      target: "#ML-HN-51904",
      severity: "INFO",
      details: "Solicitud de retiro ACH por $320.00 USD (L 7,920.00 HNL) pendiente en SA1.",
      timestamp: "Hace 42 min",
    },
    {
      id: 4,
      action: "SYSTEM_SEED_3NF_V3",
      actor: "@admin",
      target: "PostgreSQL 16",
      severity: "INFO",
      details: "Esquema normalizado 3FN de 33 tablas verificado con cuentas 'admin' y 'prueba'.",
      timestamp: "Hoy",
    },
  ]);

  const notify = (msg: string, actionCode = "ADMIN_ACTION", target = "Sistema") => {
    setErrorBanner("");
    setBannerToast(msg);
    // Sin conexión se anota en la bitácora local; en vivo la bitácora real se recarga del servidor.
    if (syncState !== "live") {
      setAuditLogs((prev) => [
        {
          id: Date.now(),
          action: actionCode,
          actor: `@${sessionUser.username}`,
          target,
          severity: "INFO",
          details: msg,
          timestamp: "Justo ahora",
        },
        ...prev,
      ]);
    }
    setTimeout(() => setBannerToast(""), 4200);
  };

  const notifyError = (context: string, error: unknown) => {
    setBannerToast("");
    setErrorBanner(`${context}: ${describeApiError(error)}`);
  };

  // ---------------------------------------------------------------------------
  // Carga de datos reales (GET /api/admin/*) con el JWT de la sesión.
  // ---------------------------------------------------------------------------
  type Section = "dashboard" | "catalog" | "tournaments" | "pricing" | "users";

  const loaders: Record<Section, () => Promise<void>> = {
    dashboard: async () => {
      const d = await fetchDashboard();
      setKpis(d.kpis);
      if (d.revenue.length) setRevenueRows(d.revenue);
      setPayouts(d.payouts);
      setCampaigns(d.campaigns);
      if (d.escrow) {
        setEscrowCopies(d.escrow.reservedCopies);
        setEscrowGoal(d.escrow.goalCopies);
        setEscrowTitle(d.escrow.title);
      }
    },
    catalog: async () => {
      const c = await fetchCatalog();
      setWorks(c.works);
      setCategories(c.categories);
      setTags(c.tags);
    },
    tournaments: async () => setTournaments(await fetchTournaments()),
    pricing: async () => {
      const { values: v, packages } = await fetchPricing();
      if (v.CHAPTER_UNLOCK_TOKENS != null) setChapterTokensCost(v.CHAPTER_UNLOCK_TOKENS);
      if (v.DIGITAL_VOLUME_TOKENS != null) setVolumeTokensCost(v.DIGITAL_VOLUME_TOKENS);
      if (v.SUGGESTED_TIP_TOKENS != null) setSuggestedTipTokens(v.SUGGESTED_TIP_TOKENS);
      if (v.PLATFORM_CHAPTER_FEE_PCT != null) setPlatformChapterFeePct(v.PLATFORM_CHAPTER_FEE_PCT);
      if (v.PLATFORM_TIP_FEE_PCT != null) setPlatformTipFeePct(v.PLATFORM_TIP_FEE_PCT);
      if (v.MANGALA_PASS_USD != null) setMangalaPassUsd(v.MANGALA_PASS_USD);
      if (v.PRESALE_UNIT_USD != null) setPresaleUnitUsd(v.PRESALE_UNIT_USD);
      if (v.EXCHANGE_RATE_HNL != null) setExchangeRateHnl(v.EXCHANGE_RATE_HNL);
      if (packages.length) setTokenPacks(packages);
    },
    users: async () => {
      const u = await fetchUsers();
      setUsers(u.users);
      setAuditLogs(u.auditLogs);
    },
  };

  /** Recarga en silencio las secciones afectadas después de una acción exitosa. */
  const refresh = (...sections: Section[]) => {
    sections.forEach((section) =>
      loaders[section]().catch((error) => notifyError("No se pudo actualizar la vista", error)),
    );
  };

  const loadAll = async () => {
    setSyncState("loading");
    const sections = Object.keys(loaders) as Section[];
    const results = await Promise.allSettled(sections.map((section) => loaders[section]()));
    const failed = results.filter((r): r is PromiseRejectedResult => r.status === "rejected");
    if (failed.length === 0) {
      setSyncState("live");
      setSyncDetail("");
    } else {
      setSyncState(failed.length === results.length ? "offline" : "live");
      setSyncDetail(describeApiError(failed[0].reason));
    }
  };

  useEffect(() => {
    void loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Funciones SA1
  const handlePayoutDecision = async (
    id: number,
    decision: "PAID" | "REJECTED",
    folio: string,
  ) => {
    const before = payouts;
    setPayouts((prev) =>
      prev.map((p) => (p.id === id ? { ...p, status: decision } : p)),
    );
    try {
      await reviewPayout(id, decision, `Procesado desde SA1 por @${sessionUser.username}`);
      notify(
        decision === "PAID"
          ? `Retiro bancario ${folio} aprobado y marcado como pagado.`
          : `Retiro bancario ${folio} rechazado.`,
        "PAYOUT_REVIEWED",
        folio,
      );
      refresh("dashboard", "users");
    } catch (error) {
      setPayouts(before);
      notifyError(`No se pudo dictaminar el retiro ${folio}`, error);
    }
  };

  // Funciones SA2
  const handleWorkStatusChange = async (
    workId: number,
    newStatus: AdminWorkRow["moderationStatus"],
  ) => {
    const targetWork = works.find((w) => w.id === workId);
    const before = works;
    setWorks((prev) =>
      prev.map((w) =>
        w.id === workId
          ? { ...w, moderationStatus: newStatus, updatedAt: "Justo ahora" }
          : w,
      ),
    );
    try {
      await updateWorkModeration(workId, {
        moderation_status: newStatus,
        reason: `Cambio de estado editorial en SA2 a ${newStatus}`,
      });
      const statusLabel =
        newStatus === "IN_REVIEW"
          ? "puesta EN REVISIÓN (oculta temporalmente del catálogo lector)"
          : newStatus === "PUBLISHED"
            ? "liberada y publicada para la App Móvil y la Web"
            : "suspendida por moderación";
      notify(
        `Obra "${targetWork?.title}" de ${targetWork?.authorPenName} ${statusLabel}.`,
        "WORK_MODERATION",
        targetWork?.title || `Obra #${workId}`,
      );
      refresh("catalog", "dashboard", "users");
    } catch (error) {
      setWorks(before);
      notifyError(`No se pudo cambiar el estado de "${targetWork?.title ?? workId}"`, error);
    }
  };

  const startEditWork = (w: AdminWorkRow) => {
    setEditingWorkId(w.id);
    setEditTitle(w.title);
    setEditCategory(w.categoryName);
    setEditRating(w.ageRating);
  };

  const saveEditWork = async (workId: number) => {
    const target = works.find((w) => w.id === workId);
    if (!target) return;
    const title = editTitle.trim() || target.title;
    const category = categories.find((c) => c.name === editCategory);
    try {
      await updateWorkModeration(workId, {
        moderation_status: target.moderationStatus,
        title,
        category_id: category?.id,
        age_rating: editRating,
        reason: "Edición de ficha editorial desde SA2.",
      });
      setWorks((prev) =>
        prev.map((w) =>
          w.id === workId
            ? { ...w, title, categoryName: editCategory, ageRating: editRating, updatedAt: "Justo ahora" }
            : w,
        ),
      );
      setEditingWorkId(null);
      notify(`Ficha de la obra "${title}" actualizada.`, "WORK_EDITED", title);
      refresh("catalog", "users");
    } catch (error) {
      notifyError(`No se pudo guardar la ficha de "${target.title}"`, error);
    }
  };

  const handleAddCategory = async () => {
    const name = newCategoryName.trim();
    if (!name) return;
    const description =
      newCategoryDesc.trim() || "Categoría oficial habilitada por SuperAdmin.";
    try {
      await createCategory(name, description);
      setNewCategoryName("");
      setNewCategoryDesc("");
      notify(`Categoría oficial "${name}" creada.`, "CATEGORY_CREATED", name);
      refresh("catalog");
    } catch (error) {
      notifyError(`No se pudo crear la categoría "${name}"`, error);
    }
  };

  const handleAddTag = async () => {
    const raw = newTagSlug.trim();
    if (!raw) return;
    const compact = raw.replace(/\s+/g, "");
    const slug = compact.startsWith("#") ? compact : `#${compact}`;
    const display = raw.replace(/^#/, "");
    try {
      await createTag(slug, display, newTagType);
      setNewTagSlug("");
      notify(`Etiqueta ${slug} (${newTagType}) añadida al catálogo de #Tags.`, "TAG_CREATED", slug);
      refresh("catalog");
    } catch (error) {
      notifyError(`No se pudo crear la etiqueta ${slug}`, error);
    }
  };

  const handleToggleTag = async (tagId: number, slug: string) => {
    const before = tags;
    setTags((prev) =>
      prev.map((t) => (t.id === tagId ? { ...t, isActive: !t.isActive } : t)),
    );
    try {
      await toggleTag(tagId);
      notify(`Estado del #Tag ${slug} actualizado en el buscador comunitario.`, "TAG_TOGGLED", slug);
      refresh("catalog");
    } catch (error) {
      setTags(before);
      notifyError(`No se pudo cambiar el estado de ${slug}`, error);
    }
  };

  // Funciones SA3
  const handleCreateTournament = async () => {
    const name = tourName.trim();
    if (!name) return;
    try {
      await createTournament({
        name,
        league: tourLeague,
        format: tourFormat,
        starts_at: `${tourStarts}T00:00:00`,
        ends_at: `${tourEnds}T23:59:59`,
        genre_freeze_at: `${tourFreeze}T23:59:59`,
        min_verified_readers: tourMinReaders,
        proof_min_scroll_pct: tourMinScroll,
        proof_min_seconds: tourMinSeconds,
        presale_goal_copies: tourGoalCopies,
        prize_description: tourPrize,
      });
      notify(
        `Concurso "${name}" (${tourLeague}) creado con Proof-of-Read >=${tourMinScroll}% y >=${tourMinSeconds}s.`,
        "TOURNAMENT_CREATED",
        name,
      );
      refresh("tournaments", "users");
    } catch (error) {
      notifyError(`No se pudo crear el concurso "${name}"`, error);
    }
  };

  const handleCertifyWinner = async (t: AdminTournamentRow) => {
    if (!t.leaderWorkId) return;
    const label = t.leaderLabel ?? `Obra #${t.leaderWorkId}`;
    if (
      !window.confirm(
        `¿Certificar a "${label}" como ganadora de "${t.name}"? El torneo se cerrará y se abrirá su preventa física.`,
      )
    )
      return;
    try {
      try {
        await declareWinner(t.id, t.leaderWorkId);
      } catch (error) {
        const early = error instanceof ApiError && error.status === 409 && error.message.includes("cierre anticipado");
        if (!early) throw error;
        if (!window.confirm(`${error.message}\n\n¿Cerrar "${t.name}" hoy y certificar a "${label}"? Quedará registrado como cierre anticipado.`))
          return;
        await declareWinner(t.id, t.leaderWorkId, true);
      }
      notify(
        `Ganador certificado (${label}). Se abrió su campaña de preventa física en Balam Escrow.`,
        "WINNER_CERTIFIED",
        label,
      );
      refresh("tournaments", "dashboard", "users");
    } catch (error) {
      notifyError(`No se pudo certificar al ganador de "${t.name}"`, error);
    }
  };

  // Funciones SA4
  const handleSavePricing = async () => {
    try {
      await savePricing({
        CHAPTER_UNLOCK_TOKENS: chapterTokensCost,
        DIGITAL_VOLUME_TOKENS: volumeTokensCost,
        SUGGESTED_TIP_TOKENS: suggestedTipTokens,
        PLATFORM_CHAPTER_FEE_PCT: platformChapterFeePct,
        PLATFORM_TIP_FEE_PCT: platformTipFeePct,
        MANGALA_PASS_USD: mangalaPassUsd,
        PRESALE_UNIT_USD: presaleUnitUsd,
        EXCHANGE_RATE_HNL: exchangeRateHnl,
      });
      await Promise.all(tokenPacks.map((pkg) => saveTokenPackage(pkg)));
      notify(
        `Tarifas guardadas: capítulo ${chapterTokensCost} Tokens, tomo digital ${volumeTokensCost} Tokens, split ${100 - platformChapterFeePct}%/${platformChapterFeePct}%, tasa L ${exchangeRateHnl}.`,
        "PRICING_UPDATED",
        "platform_pricing_configs",
      );
      refresh("pricing", "users");
    } catch (error) {
      notifyError("No se pudieron guardar las tarifas", error);
    }
  };

  // Funciones SA5
  /** Contraseña aleatoria de 14 caracteres (letras y números) generada en el navegador. */
  const generatePassword = () => {
    const alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789";
    const bytes = new Uint32Array(14);
    crypto.getRandomValues(bytes);
    let password = Array.from(bytes, (n) => alphabet[n % alphabet.length]).join("");
    if (!/\d/.test(password)) password = password.slice(0, 13) + "7";
    if (!/[A-Za-z]/.test(password)) password = "M" + password.slice(1);
    setNewPassword(password);
  };

  const handleCreateUser = async () => {
    const cleanUser = newUsername.trim().replace(/^@/, "");
    if (!cleanUser || !newEmail.trim() || !newFullName.trim()) {
      notifyError("Faltan datos", new Error("Escribe usuario, correo y nombre completo."));
      return;
    }
    if (!newPassword || !newBirthDate) {
      notifyError("Faltan datos", new Error("Escribe (o genera) la contraseña inicial y la fecha de nacimiento."));
      return;
    }
    try {
      await createUser({
        username: cleanUser,
        email: newEmail.trim(),
        password: newPassword,
        full_name: newFullName.trim(),
        birth_date: newBirthDate,
        country_code: newCountry,
        role: newRole,
        token_balance: newTokens,
      });
      setNewUsername("");
      setNewEmail("");
      setNewFullName("");
      setNewPassword("");
      setNewBirthDate("");
      setNewTokens(0);
      notify(
        `Cuenta @${cleanUser} (${newRole}) creada${newTokens ? ` con ${newTokens} Tokens de regalo` : ""}. Comparte la contraseña en privado.`,
        "USER_CREATED",
        `@${cleanUser}`,
      );
      refresh("users", "dashboard");
    } catch (error) {
      notifyError(`No se pudo crear la cuenta @${cleanUser}`, error);
    }
  };

  const handleToggleUserStatus = async (u: AdminUserRow) => {
    if (u.isProtected) return;
    const nextStatus = u.status === "ACTIVE" ? "SUSPENDED" : "ACTIVE";
    const typed = window.prompt(
      nextStatus === "SUSPENDED"
        ? `Motivo para suspender a @${u.username} (queda en la bitácora):`
        : `Motivo para reactivar a @${u.username} (queda en la bitácora):`,
    );
    if (typed === null) return;
    const reason = typed.trim();
    if (!reason) {
      notifyError(`No se actualizó @${u.username}`, new Error("El motivo es obligatorio."));
      return;
    }
    const before = users;
    setUsers((prev) =>
      prev.map((item) => (item.id === u.id ? { ...item, status: nextStatus } : item)),
    );
    try {
      await updateUserStatus(u.id, { status: nextStatus, reason });
      notify(`Cuenta @${u.username} actualizada a estado ${nextStatus}.`, "USER_STATUS_CHANGED", `@${u.username}`);
      refresh("users", "dashboard");
    } catch (error) {
      setUsers(before);
      notifyError(`No se pudo actualizar la cuenta @${u.username}`, error);
    }
  };

  // HU-03 / HU-38: contraseña temporal (se muestra una sola vez en pantalla).
  const [tempPassword, setTempPassword] = useState<{ username: string; password: string } | null>(null);
  const handleResetPassword = async (u: AdminUserRow) => {
    if (u.isProtected) return;
    if (
      !window.confirm(
        `¿Dar una contraseña temporal a @${u.username}? Se cerrarán sus sesiones y tendrá que elegir una propia al entrar.`,
      )
    )
      return;
    try {
      const res = await resetUserPassword(u.id);
      setTempPassword({ username: res.username, password: res.temporary_password });
      notify(`Contraseña temporal creada para @${u.username}.`, "ADMIN_PASSWORD_RESET", `@${u.username}`);
      refresh("users");
    } catch (error) {
      notifyError(`No se pudo restablecer la contraseña de @${u.username}`, error);
    }
  };

  const handleDeleteUser = async (u: AdminUserRow) => {
    if (u.isProtected) return;
    if (
      !window.confirm(
        `¿Borrar la cuenta @${u.username}? Quedará en estado DELETED y no podrá iniciar sesión.`,
      )
    )
      return;
    const before = users;
    setUsers((prev) =>
      prev.map((item) => (item.id === u.id ? { ...item, status: "DELETED" } : item)),
    );
    try {
      await deleteUser(u.id);
      notify(`Usuario @${u.username} (${u.role}) dado de baja (borrado lógico).`, "USER_DELETED", `@${u.username}`);
      refresh("users", "dashboard");
    } catch (error) {
      setUsers(before);
      notifyError(`No se pudo dar de baja a @${u.username}`, error);
    }
  };

  const filteredWorks = works.filter((w) => {
    if (authorFilter !== "ALL" && w.authorPenName !== authorFilter) return false;
    if (statusFilter !== "ALL" && w.moderationStatus !== statusFilter)
      return false;
    return true;
  });

  const uniqueAuthors = Array.from(new Set(works.map((w) => w.authorPenName)));
  const worksInReviewCount = works.filter(
    (w) => w.moderationStatus === "IN_REVIEW",
  ).length;

  return (
    <div className="web-page studio-layout superadmin-layout">
      <aside className="studio-sidebar superadmin-sidebar">
        <div className="studio-brand">
          <Balam size={32} />
          <Logo compact />
        </div>
        <div className="author-pill superadmin-pill">
          <span className="author-avatar">SA</span>
          <div>
            <b>@{sessionUser.username} [HN]</b>
            <small>
              <Icon name="shield" size={12} /> SuperAdmin Global
            </small>
          </div>
        </div>

        <nav>
          <button
            className={activeTab === "SA1" ? "active" : ""}
            onClick={() => setActiveTab("SA1")}
          >
            <Icon name="bar-chart" />
            <span>
              SA1 · Dashboard de Ingresos{" "}
              <br />y Balam Escrow
            </span>
          </button>
          <button
            className={activeTab === "SA2" ? "active" : ""}
            onClick={() => setActiveTab("SA2")}
          >
            <Icon name="layers" />
            <span>
              SA2 · Obras por Autor,{" "}
              <br />
              Revisión, #Tags y Categorías
            </span>
          </button>
          <button
            className={activeTab === "SA3" ? "active" : ""}
            onClick={() => setActiveTab("SA3")}
          >
            <Icon name="trophy" />
            <span>
              SA3 · Crear Concursos{" "}
              <br />y Torneos Mensuales
            </span>
          </button>
          <button
            className={activeTab === "SA4" ? "active" : ""}
            onClick={() => setActiveTab("SA4")}
          >
            <Icon name="coins" />
            <span>
              SA4 · Precios de Tokens,{" "}
              <br />
              Paquetes y Comisiones
            </span>
          </button>
          <button
            className={activeTab === "SA5" ? "active" : ""}
            onClick={() => setActiveTab("SA5")}
          >
            <Icon name="shield" />
            <span>
              SA5 · Seguridad, Usuarios{" "}
              <br />y Bitácora Auditada
            </span>
          </button>
        </nav>

        <div
          style={{
            marginTop: "auto",
            display: "flex",
            flexDirection: "column",
            gap: "8px",
          }}
        >
          <button className="back-web" onClick={onOpenStudio}>
            <Icon name="book" size={15} /> Ir a Vista Mangala Studio (W3)
          </button>
          <button className="back-web" onClick={onLogout}>
            <Icon name="log-out" size={15} /> Cerrar Sesión SuperAdmin
          </button>
        </div>
      </aside>

      <main className="studio-main superadmin-main">
        {bannerToast && <Toast>{bannerToast}</Toast>}

        <div className={`sync-strip sync-${syncState}`} role="status" aria-live="polite">
          <span className="sync-dot" aria-hidden="true" />
          <span>
            {syncState === "loading" && "Cargando datos del servidor…"}
            {syncState === "live" &&
              (syncDetail
                ? `Datos en vivo, con secciones sin actualizar: ${syncDetail}`
                : "Datos en vivo desde PostgreSQL (Raspberry Pi)")}
            {syncState === "offline" &&
              `Sin conexión con el servidor. Se muestran datos de ejemplo y los cambios no se guardarán. ${syncDetail}`}
          </span>
          {syncState !== "loading" && (
            <button type="button" className="sync-retry" onClick={() => void loadAll()}>
              <Icon name="refresh" size={14} /> Recargar
            </button>
          )}
        </div>

        {errorBanner && (
          <div className="form-alert form-alert-error" role="alert">
            <Icon name="alert-triangle" size={18} />
            <div>
              <b>No se completó la acción</b>
              <span>{errorBanner}</span>
            </div>
            <button
              type="button"
              className="sync-retry"
              aria-label="Cerrar aviso"
              onClick={() => setErrorBanner("")}
            >
              Cerrar
            </button>
          </div>
        )}

        {/* =====================================================================
            SA1 — DASHBOARD DE INGRESOS DE PLATAFORMA, COMISIONES Y BALAM ESCROW
           ===================================================================== */}
        {activeTab === "SA1" && (
          <>
            <header className="workspace-head">
              <div>
                <button>CONSOLA CENTRAL SUPERADMIN · VISTA INICIAL (SA1)</button>
                <h1>Dashboard Financiero de Ingresos, Comisiones y Balam Escrow</h1>
                <Badge>
                  Tasa oficial 1 USD = L {exchangeRateHnl} HNL · PostgreSQL 16 (3FN)
                </Badge>
              </div>
              <div style={{ display: "flex", gap: "10px" }}>
                <Button onClick={() => setActiveTab("SA4")}>
                  <Icon name="settings" size={16} /> Configurar Precios de Tokens (SA4)
                </Button>
                <Button primary onClick={() => setActiveTab("SA2")}>
                  Obras en Revisión ({worksInReviewCount}) →
                </Button>
              </div>
            </header>

            <div className="kpi-grid">
              <article className="card kpi-card kpi-0">
                <Icon name="coins" />
                <small>Volumen Bruto Transaccionado (GMV)</small>
                <strong>{usd(kpis.gmvUsd)}</strong>
                <span>{hnl(kpis.gmvUsd, exchangeRateHnl)} · Tokens + Preventas + Pass</span>
              </article>
              <article className="card kpi-card kpi-1">
                <Icon name="wallet" />
                <small>Ingreso Neto Plataforma (Comisiones {platformChapterFeePct}% / {platformTipFeePct}%)</small>
                <strong>{usd(kpis.netRevenueUsd)}</strong>
                <span>{hnl(kpis.netRevenueUsd, exchangeRateHnl)} · Margen operativo MangaLa</span>
              </article>
              <article className="card kpi-card kpi-2">
                <Icon name="lock" />
                <small>Balam Escrow Retenido (Meta {escrowGoal} Copias)</small>
                <strong>{usd(kpis.escrowHeldUsd)}</strong>
                <span>{escrowCopies} / {escrowGoal} copias reservadas · {hnl(kpis.escrowHeldUsd, exchangeRateHnl)}</span>
              </article>
              <article className="card kpi-card kpi-3">
                <Icon name="layers" />
                <small>Obras en Cola de Revisión / Usuarios Activos</small>
                <strong>
                  {kpis.worksInReview} en Revisión · {kpis.activeUsers} Usuarios
                </strong>
                <span>Conteo directo de works y users en PostgreSQL</span>
              </article>
            </div>

            <div className="analytics-grid">
              <section className="card">
                <div className="panel-title">
                  <div>
                    <small>DESGLOSE AUDITADO POR FUENTE DE INGRESO</small>
                    <h2>Ingresos Brutos vs. Comisión MangaLa vs. Regalías a Autores</h2>
                  </div>
                  <Badge>Libro Mayor Inmutable (token_ledger)</Badge>
                </div>

                <div className="admin-table-wrap">
                  <table className="admin-table admin-table-money">
                    <thead>
                      <tr>
                        <th>Línea de Ingreso</th>
                        <th>Bruto (USD / HNL)</th>
                        <th>Comisión MangaLa</th>
                        <th>Neto Creadores / Imprenta</th>
                      </tr>
                    </thead>
                    <tbody>
                      {revenueRows.map((row) => (
                        <tr key={row.title}>
                          <td>
                            <b>{row.title}</b>
                            {row.rule && <small className="block-muted">{row.rule}</small>}
                          </td>
                          <td>
                            <b>{usd(row.grossUsd)}</b>
                            <small className="block-muted">{hnl(row.grossUsd, exchangeRateHnl)}</small>
                          </td>
                          <td style={{ color: "var(--leaf-ink)", fontWeight: 700 }}>
                            {usd(row.platformFeeUsd)}
                          </td>
                          <td>{usd(row.creatorNetUsd)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div style={{ marginTop: "18px" }}>
                  <Badge>FIDEICOMISO BALAM ESCROW · PREVENTAS FÍSICAS</Badge>
                  <PresaleCampaigns
                    campaigns={campaigns}
                    notify={notify}
                    notifyError={notifyError}
                    onSettled={() => refresh("dashboard")}
                  />
                </div>
              </section>

              <section className="card">
                <div className="panel-title">
                  <div>
                    <small>LIQUIDACIONES A BANCOS LOCALES (W6 → SA1)</small>
                    <h2>Solicitudes de Retiro de Autores</h2>
                  </div>
                  <Icon name="wallet" />
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                  {payouts.map((p) => (
                    <div
                      key={p.id}
                      style={{
                        padding: "14px",
                        borderRadius: "12px",
                        background: "var(--surface)",
                        border: "1px solid var(--line)",
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                          marginBottom: "6px",
                        }}
                      >
                        <strong>
                          {p.folio} · {p.penName}
                        </strong>
                        <Badge
                          tone={
                            p.status === "PAID"
                              ? "jade"
                              : p.status === "PENDING_REVIEW"
                                ? "gold"
                                : "danger"
                          }
                        >
                          {PAYOUT_LABEL[p.status] ?? p.status}
                        </Badge>
                      </div>
                      <p style={{ margin: "4px 0", fontSize: "14px" }}>
                        Monto: <b>{usd(p.amountUsd)}</b> ({hnl(p.amountUsd, exchangeRateHnl)})
                      </p>
                      <small style={{ display: "block", color: "var(--ink-2)", marginBottom: "10px" }}>
                        Destino: {p.bankName} · Solicitado: {p.requestedAt}
                      </small>
                      {p.status === "PENDING_REVIEW" && (
                        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                          <Button
                            primary
                            onClick={() => handlePayoutDecision(p.id, "PAID", p.folio)}
                          >
                            <Icon name="check" size={15} /> Aprobar y Liquidar ACH
                          </Button>
                          <Button
                            onClick={() =>
                              handlePayoutDecision(p.id, "REJECTED", p.folio)
                            }
                          >
                            Rechazar
                          </Button>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            </div>
          </>
        )}

        {/* =====================================================================
            SA2 — REGISTRO DE OBRAS POR AUTOR, MODERACIÓN ("EN REVISIÓN" / "PUBLICAR"), #TAGS Y CATEGORÍAS
           ===================================================================== */}
        {activeTab === "SA2" && (
          <>
            <header className="workspace-head">
              <div>
                <button onClick={() => setActiveTab("SA1")}>
                  ← Volver al Dashboard de Ingresos (SA1)
                </button>
                <h1>Registro de Obras por Autor, Moderación Editorial, #Tags y Categorías</h1>
                <Badge>
                  Control de Publicación · Poner en &quot;Revisión&quot; o &quot;Soltar y Publicar&quot; en Vivo
                </Badge>
              </div>
              <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
                <select
                  className="admin-select"
                  value={authorFilter}
                  onChange={(e) => setAuthorFilter(e.target.value)}
                >
                  <option value="ALL">Todos los Autores ({uniqueAuthors.length})</option>
                  {uniqueAuthors.map((a) => (
                    <option key={a} value={a}>
                      Filtrar por {a}
                    </option>
                  ))}
                </select>
                <select
                  className="admin-select"
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                >
                  <option value="ALL">Todos los Estados ({works.length})</option>
                  <option value="IN_REVIEW">En Revisión ({worksInReviewCount})</option>
                  <option value="PUBLISHED">Publicadas</option>
                  <option value="SUSPENDED">Suspendidas</option>
                </select>
              </div>
            </header>

            <ReportsQueue notify={notify} onResolved={() => refresh("catalog", "users")} />

            <section className="card" style={{ marginBottom: "20px" }}>
              <div className="panel-title">
                <div>
                  <small>CATÁLOGO MAESTRO DE OBRAS POR AUTOR (TABLA works)</small>
                  <h2>Modificar Obras, Poner en &quot;Revisión&quot; o Soltar y Publicar</h2>
                </div>
                <Badge>{filteredWorks.length} Obras Listadas</Badge>
              </div>

              <div className="admin-table-wrap">
                <table className="admin-table">
                  <thead>
                    <tr>
                      <th>Obra / Formato</th>
                      <th>Autor Mangala</th>
                      <th>Categoría y #Tags</th>
                      <th>Métricas Torneo</th>
                      <th>Estado Editorial</th>
                      <th>Acciones SuperAdmin (Modificar / Revisión / Publicar)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredWorks.map((w) => (
                      <tr key={w.id}>
                        <td>
                          {editingWorkId === w.id ? (
                            <input
                              className="admin-inline-input"
                              value={editTitle}
                              onChange={(e) => setEditTitle(e.target.value)}
                            />
                          ) : (
                            <b>{w.title}</b>
                          )}
                          <small className="block-muted">
                            {w.format} · Clasificación{" "}
                            {editingWorkId === w.id ? (
                              <select
                                value={editRating}
                                onChange={(e) => setEditRating(e.target.value)}
                              >
                                <option value="ATP">ATP</option>
                                <option value="PLUS_13">+13</option>
                                <option value="PLUS_16">+16 Seinen</option>
                              </select>
                            ) : (
                              w.ageRating
                            )}{" "}
                            · {w.chaptersCount} caps
                          </small>
                        </td>
                        <td>
                          <b>{w.authorPenName}</b>
                          <small className="block-muted">
                            {w.authorName} [{w.country}]
                          </small>
                        </td>
                        <td>
                          {editingWorkId === w.id ? (
                            <select
                              className="admin-select"
                              value={editCategory}
                              onChange={(e) => setEditCategory(e.target.value)}
                            >
                              {categories.map((c) => (
                                <option key={c.id} value={c.name}>
                                  {c.name}
                                </option>
                              ))}
                            </select>
                          ) : (
                            <b>{w.categoryName}</b>
                          )}
                          <div
                            style={{
                              display: "flex",
                              gap: "4px",
                              flexWrap: "wrap",
                              marginTop: "4px",
                            }}
                          >
                            {w.tags.map((t) => (
                              <span key={t} className="mini-tag">
                                {t}
                              </span>
                            ))}
                          </div>
                        </td>
                        <td>
                          <b>{w.verifiedVotes} votos</b>
                          <small className="block-muted">
                            {w.verifiedReaders} lectores Proof-of-Read
                          </small>
                        </td>
                        <td>
                          <Badge
                            tone={
                              w.moderationStatus === "PUBLISHED"
                                ? "success"
                                : w.moderationStatus === "IN_REVIEW"
                                  ? "jade"
                                  : "danger"
                            }
                          >
                            {w.moderationStatus === "IN_REVIEW"
                              ? "EN REVISIÓN"
                              : w.moderationStatus === "PUBLISHED"
                                ? "PUBLICADA"
                                : "SUSPENDIDA"}
                          </Badge>
                          <small className="block-muted">{w.updatedAt}</small>
                        </td>
                        <td>
                          <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                            {editingWorkId === w.id ? (
                              <>
                                <Button
                                  primary
                                  onClick={() => saveEditWork(w.id)}
                                >
                                  <Icon name="check" size={14} /> Guardar
                                </Button>
                                <Button onClick={() => setEditingWorkId(null)}>
                                  Cancelar
                                </Button>
                              </>
                            ) : (
                              <Button onClick={() => startEditWork(w)}>
                                <Icon name="edit" size={14} /> Editar Ficha
                              </Button>
                            )}

                            {w.moderationStatus !== "IN_REVIEW" && (
                              <Button
                                gold
                                onClick={() =>
                                  handleWorkStatusChange(w.id, "IN_REVIEW")
                                }
                              >
                                <Icon name="pause-circle" size={14} /> Poner en Revisión
                              </Button>
                            )}

                            {w.moderationStatus !== "PUBLISHED" && (
                              <Button
                                primary
                                onClick={() =>
                                  handleWorkStatusChange(w.id, "PUBLISHED")
                                }
                              >
                                <Icon name="check" size={14} /> Soltar y Publicar
                              </Button>
                            )}

                            {w.moderationStatus !== "SUSPENDED" && (
                              <Button
                                onClick={() =>
                                  handleWorkStatusChange(w.id, "SUSPENDED")
                                }
                              >
                                <Icon name="ban" size={14} /> Suspender
                              </Button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <div className="analytics-grid">
              {/* Gestor de Categorías Oficiales */}
              <section className="card">
                <div className="panel-title">
                  <div>
                    <small>TABLA categories (3FN)</small>
                    <h2>Categorías y Géneros Oficiales</h2>
                  </div>
                  <Icon name="layers" />
                </div>

                <div className="admin-inline-form">
                  <input
                    className="admin-inline-input"
                    aria-label="Nombre de la nueva categoría"
                    placeholder="Nueva categoría (ej. Historia Maya)…"
                    value={newCategoryName}
                    onChange={(e) => setNewCategoryName(e.target.value)}
                  />
                  <input
                    className="admin-inline-input"
                    aria-label="Descripción de la categoría"
                    placeholder="Descripción breve…"
                    value={newCategoryDesc}
                    onChange={(e) => setNewCategoryDesc(e.target.value)}
                  />
                  <Button primary onClick={handleAddCategory}>
                    <Icon name="plus" size={15} /> Crear Categoría
                  </Button>
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                  {categories.map((c) => (
                    <div
                      key={c.id}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        padding: "10px 12px",
                        borderRadius: "10px",
                        background: "var(--surface)",
                        border: "1px solid var(--line)",
                      }}
                    >
                      <div>
                        <b>{c.name}</b>
                        <small className="block-muted">{c.description}</small>
                      </div>
                      <Badge>Activa</Badge>
                    </div>
                  ))}
                </div>
              </section>

              {/* Gestor de #Tags Oficiales */}
              <section className="card">
                <div className="panel-title">
                  <div>
                    <small>TABLA tags (3FN · W4 / M1 / M7)</small>
                    <h2>Catálogo de #Tags de Búsqueda</h2>
                  </div>
                  <Icon name="tag" />
                </div>

                <div className="admin-inline-form">
                  <input
                    className="admin-inline-input"
                    aria-label="Nuevo #Tag"
                    placeholder="Nuevo #Tag (ej. #LeyendasLencas)…"
                    value={newTagSlug}
                    onChange={(e) => setNewTagSlug(e.target.value)}
                  />
                  <select
                    className="admin-select"
                    value={newTagType}
                    onChange={(e) =>
                      setNewTagType(e.target.value as "THEME" | "REGION" | "MOOD")
                    }
                  >
                    <option value="THEME">THEME (Temática)</option>
                    <option value="REGION">REGION (País/Región)</option>
                    <option value="MOOD">MOOD (Tono/Demografía)</option>
                  </select>
                  <Button primary onClick={handleAddTag}>
                    <Icon name="plus" size={15} /> Crear #Tag
                  </Button>
                </div>

                <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                  {tags.map((t) => (
                    <div
                      key={t.id}
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: "8px",
                        padding: "8px 12px",
                        borderRadius: "999px",
                        background: t.isActive
                          ? "var(--paper)"
                          : "rgba(200, 69, 43, 0.08)",
                        border: `1px solid ${t.isActive ? "var(--line-strong)" : "var(--achiote)"}`,
                      }}
                    >
                      <b>{t.slug}</b>
                      <small style={{ color: "var(--ink-2)" }}>{t.tagType}</small>
                      <button
                        style={{
                          background: "transparent",
                          border: "none",
                          color: t.isActive ? "var(--danger-ink)" : "var(--leaf-ink)",
                          cursor: "pointer",
                          fontSize: "12px",
                          fontWeight: 700,
                        }}
                        onClick={() => handleToggleTag(t.id, t.slug)}
                      >
                        {t.isActive ? "Desactivar" : "Reactivar"}
                      </button>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          </>
        )}

        {/* =====================================================================
            SA3 — CREADOR Y CONTROL DE CONCURSOS / TORNEOS MENSUALES
           ===================================================================== */}
        {activeTab === "SA3" && (
          <>
            <header className="workspace-head">
              <div>
                <button onClick={() => setActiveTab("SA1")}>
                  ← Volver al Dashboard de Ingresos (SA1)
                </button>
                <h1>Creador y Control de Concursos / Torneos Mensuales (Proof-of-Read)</h1>
                <Badge>
                  Configuración de Tiempos, Ligas, Candado Antifraude y Certificación de Ganadores
                </Badge>
              </div>
            </header>

            <div className="analytics-grid">
              <section className="card">
                <div className="panel-title">
                  <div>
                    <small>NUEVA CONVOCATORIA OFICIAL (TABLA tournament_editions)</small>
                    <h2>Crear Concurso con Fechas, Liga y Reglas Proof-of-Read</h2>
                  </div>
                  <Icon name="calendar" />
                </div>

                <div className="work-form">
                  <label className="web-field">
                    <span>Nombre Oficial del Concurso / Torneo</span>
                    <input
                      value={tourName}
                      onChange={(e) => setTourName(e.target.value)}
                    />
                  </label>

                  <div className="two-fields">
                    <label className="web-field">
                      <span>Liga Competitiva</span>
                      <select
                        value={tourLeague}
                        onChange={(e) =>
                          setTourLeague(
                            e.target.value as "NOVATOS" | "SERIALIZADOS" | "ABIERTA",
                          )
                        }
                      >
                        <option value="NOVATOS">
                          Liga Novatos (Autores debutantes · Boost 48h)
                        </option>
                        <option value="SERIALIZADOS">
                          Liga Serializados (Obras con trayectoria)
                        </option>
                        <option value="ABIERTA">
                          Copa Abierta Regional Centroamericana
                        </option>
                      </select>
                    </label>
                    <label className="web-field">
                      <span>Formatos Admitidos</span>
                      <select
                        value={tourFormat}
                        onChange={(e) => setTourFormat(e.target.value)}
                      >
                        <option value="ALL">
                          Todos (Manga / Webtoon Vertical / Novela Ligera)
                        </option>
                        <option value="MANGA_COMIC">Exclusivo Manga / Cómic</option>
                        <option value="WEBTOON_VERTICAL">
                          Exclusivo Webtoon Vertical
                        </option>
                        <option value="NOVELA_LIGERA">
                          Exclusivo Novela Ligera
                        </option>
                      </select>
                    </label>
                  </div>

                  <div
                    style={{
                      display: "grid",
                      gridTemplateColumns: "1fr 1fr 1fr",
                      gap: "12px",
                    }}
                  >
                    <label className="web-field">
                      <span>Fecha de Inicio</span>
                      <input
                        type="date"
                        value={tourStarts}
                        onChange={(e) => setTourStarts(e.target.value)}
                      />
                    </label>
                    <label className="web-field">
                      <span>Congelación de Género (-7d)</span>
                      <input
                        type="date"
                        value={tourFreeze}
                        onChange={(e) => setTourFreeze(e.target.value)}
                      />
                    </label>
                    <label className="web-field">
                      <span>Fecha de Cierre</span>
                      <input
                        type="date"
                        value={tourEnds}
                        onChange={(e) => setTourEnds(e.target.value)}
                      />
                    </label>
                  </div>

                  <div
                    style={{
                      display: "grid",
                      gridTemplateColumns: "1fr 1fr 1fr 1fr",
                      gap: "10px",
                    }}
                  >
                    <label className="web-field">
                      <span>Mín. Scroll (%)</span>
                      <input
                        type="number"
                        value={tourMinScroll}
                        onChange={(e) => setTourMinScroll(Number(e.target.value))}
                      />
                      <small>Proof-of-Read</small>
                    </label>
                    <label className="web-field">
                      <span>Mín. Tiempo (seg)</span>
                      <input
                        type="number"
                        value={tourMinSeconds}
                        onChange={(e) => setTourMinSeconds(Number(e.target.value))}
                      />
                      <small>Lectura activa</small>
                    </label>
                    <label className="web-field">
                      <span>Mín. Lectores</span>
                      <input
                        type="number"
                        value={tourMinReaders}
                        onChange={(e) => setTourMinReaders(Number(e.target.value))}
                      />
                      <small>Para ranking</small>
                    </label>
                    <label className="web-field">
                      <span>Meta Preventa</span>
                      <input
                        type="number"
                        value={tourGoalCopies}
                        onChange={(e) => setTourGoalCopies(Number(e.target.value))}
                      />
                      <small>Copias Escrow</small>
                    </label>
                  </div>

                  <label className="web-field">
                    <span>Premio Editorial y Beneficio de Imprenta</span>
                    <input
                      value={tourPrize}
                      onChange={(e) => setTourPrize(e.target.value)}
                    />
                  </label>

                  <Button primary onClick={handleCreateTournament}>
                    <Icon name="trophy" size={16} /> Publicar y Abrir Convocatoria del Torneo →
                  </Button>
                </div>
              </section>

              <section className="card">
                <div className="panel-title">
                  <div>
                    <small>TORNEOS ACTIVOS E HISTÓRICOS</small>
                    <h2>Control de Ediciones y Certificación de Ganador</h2>
                  </div>
                  <Icon name="trophy" />
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                  {tournaments.map((t) => (
                    <div
                      key={t.id}
                      style={{
                        padding: "16px",
                        borderRadius: "14px",
                        background: "var(--surface)",
                        border: "1px solid var(--line)",
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                          gap: "8px",
                          marginBottom: "8px",
                        }}
                      >
                        <Badge>{t.league}</Badge>
                        <Badge tone={t.status === "ACTIVE" ? "success" : "dark"}>
                          {({ ACTIVE: "Activo", SCHEDULED: "Programado", CLOSED: "Cerrado", CANCELLED: "Cancelado" } as Record<string, string>)[t.status] ?? t.status}
                        </Badge>
                      </div>
                      <h3 style={{ margin: "0 0 6px" }}>{t.name}</h3>
                      <p style={{ margin: "0 0 8px", fontSize: "13px", color: "var(--ink-2)" }}>
                        <b>Vigencia:</b> {t.startsAt} al {t.endsAt} (Freeze:{" "}
                        {t.genreFreezeAt})
                      </p>
                      <p style={{ margin: "0 0 8px", fontSize: "13px", color: "var(--ink-2)" }}>
                        <b>Reglas Proof-of-Read:</b> &gt;={t.proofMinScrollPct}% recorrido · &gt;=
                        {t.proofMinSeconds}s activos · Mín. {t.minVerifiedReaders} lectores · Meta{" "}
                        {t.presaleGoalCopies} copias
                      </p>
                      <p style={{ margin: "0 0 12px", fontSize: "13px" }}>
                        <b>Premio:</b> {t.prizeDescription}
                      </p>
                      <TournamentEnrollments
                        tournament={t}
                        notify={notify}
                        notifyError={notifyError}
                        onChanged={() => refresh("tournaments", "users")}
                      />
                      <QuarantineReview
                        tournament={t}
                        notify={notify}
                        notifyError={notifyError}
                        onChanged={() => refresh("tournaments", "users")}
                      />
                      {t.winnerWorkTitle ? (
                        <div
                          style={{
                            padding: "8px 12px",
                            borderRadius: "10px",
                            background: "var(--amber-soft)",
                            border: "1px solid var(--amber)",
                            fontSize: "13px",
                          }}
                        >
                          Campeón Certificado: <b>{t.winnerWorkTitle}</b> · Preventa Física Activa
                        </div>
                      ) : t.leaderWorkId ? (
                        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "10px" }}>
                          <Button gold onClick={() => void handleCertifyWinner(t)}>
                            <Icon name="award" size={15} /> Certificar Ganador
                          </Button>
                          <small style={{ color: "var(--ink-2)" }}>
                            Líder en votos verificados: <b>{t.leaderLabel}</b>
                          </small>
                        </div>
                      ) : (
                        <small style={{ color: "var(--ink-2)" }}>
                          Aún no hay obras inscritas con votos para certificar.
                        </small>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            </div>
          </>
        )}

        {/* =====================================================================
            SA4 — CONFIGURACIÓN DE PRECIOS DE TOKENS, PAQUETES Y COMISIONES
           ===================================================================== */}
        {activeTab === "SA4" && (
          <>
            <header className="workspace-head">
              <div>
                <button onClick={() => setActiveTab("SA1")}>
                  ← Volver al Dashboard de Ingresos (SA1)
                </button>
                <h1>Motor de Precios por Tokens, Paquetes de Recarga y Comisiones</h1>
                <Badge>
                  Tabla platform_pricing_configs y token_packages · Impacto inmediato en M4, M10 y W6
                </Badge>
              </div>
              <Button primary onClick={handleSavePricing}>
                <Icon name="check" size={16} /> Guardar y Publicar Tarifas en Vivo →
              </Button>
            </header>

            <div className="analytics-grid">
              <section className="card">
                <div className="panel-title">
                  <div>
                    <small>COSTOS UNITARIOS EN TOKENS Y SPLIT DE REGALÍAS</small>
                    <h2>Parámetros Económicos Globales (platform_pricing_configs)</h2>
                  </div>
                  <Icon name="coins" />
                </div>

                <div className="work-form">
                  <div className="two-fields">
                    <label className="web-field">
                      <span>Desbloqueo de Capítulo de Estreno (Tokens)</span>
                      <input
                        type="number"
                        value={chapterTokensCost}
                        onChange={(e) =>
                          setChapterTokensCost(Number(e.target.value))
                        }
                      />
                      <small>Capítulos 1 al 3 siempre son gratuitos</small>
                    </label>
                    <label className="web-field">
                      <span>Tomo Digital Compilado (Tokens)</span>
                      <input
                        type="number"
                        value={volumeTokensCost}
                        onChange={(e) =>
                          setVolumeTokensCost(Number(e.target.value))
                        }
                      />
                      <small>Equivalente a $4.99 USD en M11</small>
                    </label>
                  </div>

                  <div className="two-fields">
                    <label className="web-field">
                      <span>Propina Sugerida en Voto del Torneo (Tokens)</span>
                      <input
                        type="number"
                        value={suggestedTipTokens}
                        onChange={(e) =>
                          setSuggestedTipTokens(Number(e.target.value))
                        }
                      />
                      <small>Mostrada al lector en M6</small>
                    </label>
                    <label className="web-field">
                      <span>Tasa de Cambio Referencial (HNL por 1 USD)</span>
                      <input
                        type="number"
                        step="0.05"
                        value={exchangeRateHnl}
                        onChange={(e) =>
                          setExchangeRateHnl(Number(e.target.value))
                        }
                      />
                      <small>Conversión automática en checkout M10 y W6</small>
                    </label>
                  </div>

                  <div className="two-fields">
                    <label className="web-field">
                      <span>Comisión Plataforma en Capítulos (%)</span>
                      <input
                        type="number"
                        value={platformChapterFeePct}
                        onChange={(e) =>
                          setPlatformChapterFeePct(Number(e.target.value))
                        }
                      />
                      <small>
                        El Mangala recibe el{" "}
                        <b>{100 - platformChapterFeePct}% neto</b>
                      </small>
                    </label>
                    <label className="web-field">
                      <span>Comisión Plataforma en Propinas y Preventa (%)</span>
                      <input
                        type="number"
                        value={platformTipFeePct}
                        onChange={(e) =>
                          setPlatformTipFeePct(Number(e.target.value))
                        }
                      />
                      <small>
                        El Mangala recibe el{" "}
                        <b>{100 - platformTipFeePct}% neto</b>
                      </small>
                    </label>
                  </div>

                  <div className="two-fields">
                    <label className="web-field">
                      <span>Suscripción Mensual MangaLa Pass (USD)</span>
                      <input
                        type="number"
                        step="0.10"
                        value={mangalaPassUsd}
                        onChange={(e) =>
                          setMangalaPassUsd(Number(e.target.value))
                        }
                      />
                      <small>
                        L. {(mangalaPassUsd * exchangeRateHnl).toFixed(2)} HNL / mes
                      </small>
                    </label>
                    <label className="web-field">
                      <span>Precio Unitario Tomo Físico Preventa (USD)</span>
                      <input
                        type="number"
                        step="0.50"
                        value={presaleUnitUsd}
                        onChange={(e) =>
                          setPresaleUnitUsd(Number(e.target.value))
                        }
                      />
                      <small>
                        L. {(presaleUnitUsd * exchangeRateHnl).toFixed(2)} HNL en Balam Escrow
                      </small>
                    </label>
                  </div>
                </div>
              </section>

              <section className="card">
                <div className="panel-title">
                  <div>
                    <small>PAQUETES DE RECARGA EN LA TIENDA MÓVIL (M10)</small>
                    <h2>Configuración de Paquetes de Tokens (token_packages)</h2>
                  </div>
                  <Badge>Conversión automática a HNL</Badge>
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                  {tokenPacks.map((pkg, idx) => (
                    <div
                      key={pkg.id}
                      style={{
                        padding: "14px",
                        borderRadius: "12px",
                        background: "var(--surface)",
                        border: "1px solid var(--line)",
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          marginBottom: "8px",
                        }}
                      >
                        <strong>{pkg.name}</strong>
                        <span className="mini-tag pkg-code">{pkg.code}</span>
                      </div>
                      <div
                        style={{
                          display: "grid",
                          gridTemplateColumns: "1fr 1fr 1fr",
                          gap: "10px",
                        }}
                      >
                        <label className="web-field">
                          <span>Tokens Base</span>
                          <input
                            type="number"
                            value={pkg.baseTokens}
                            onChange={(e) => {
                              const val = Number(e.target.value);
                              setTokenPacks((prev) =>
                                prev.map((item, i) =>
                                  i === idx ? { ...item, baseTokens: val } : item,
                                ),
                              );
                            }}
                          />
                        </label>
                        <label className="web-field">
                          <span>Tokens Bono</span>
                          <input
                            type="number"
                            value={pkg.bonusTokens}
                            onChange={(e) => {
                              const val = Number(e.target.value);
                              setTokenPacks((prev) =>
                                prev.map((item, i) =>
                                  i === idx ? { ...item, bonusTokens: val } : item,
                                ),
                              );
                            }}
                          />
                        </label>
                        <label className="web-field">
                          <span>Precio (USD)</span>
                          <input
                            type="number"
                            step="0.10"
                            value={pkg.priceUsd}
                            onChange={(e) => {
                              const val = Number(e.target.value);
                              setTokenPacks((prev) =>
                                prev.map((item, i) =>
                                  i === idx ? { ...item, priceUsd: val } : item,
                                ),
                              );
                            }}
                          />
                          <small>
                            L. {(pkg.priceUsd * exchangeRateHnl).toFixed(2)} HNL
                          </small>
                        </label>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            </div>
          </>
        )}

        {/* =====================================================================
            SA5 — SEGURIDAD, GESTIÓN DE USUARIOS (LECTORES Y AUTORES), KYC Y BITÁCORA
           ===================================================================== */}
        {activeTab === "SA5" && (
          <>
            <header className="workspace-head">
              <div>
                <button onClick={() => setActiveTab("SA1")}>
                  ← Volver al Dashboard de Ingresos (SA1)
                </button>
                <h1>Seguridad de Usuarios (Lectores y Autores), KYC y Auditoría</h1>
                <Badge>
                  Crear, Suspender o Eliminar Cuentas · Bitácora Inmutable security_audit_logs
                </Badge>
              </div>
            </header>

            {tempPassword && (
              <section className="card temp-password-card" role="status">
                <div className="panel-title">
                  <div>
                    <small>CONTRASEÑA TEMPORAL · SOLO SE MUESTRA ESTA VEZ</small>
                    <h2>@{tempPassword.username}</h2>
                  </div>
                  <Icon name="key" />
                </div>
                <code className="temp-password">{tempPassword.password}</code>
                <p className="mod-meta">
                  Entrégala por un canal privado (nunca en el grupo). Al entrar, @{tempPassword.username} tendrá que
                  elegir su propia contraseña. Sus sesiones abiertas ya se cerraron.
                </p>
                <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                  <Button
                    primary
                    onClick={() => {
                      void navigator.clipboard?.writeText(tempPassword.password);
                      notify("Contraseña temporal copiada.", "COPY", `@${tempPassword.username}`);
                    }}
                  >
                    Copiar
                  </Button>
                  <Button onClick={() => setTempPassword(null)}>Ya la entregué · Ocultar</Button>
                </div>
              </section>
            )}

            <section className="card" style={{ marginBottom: "20px" }}>
              <ChangePasswordForm
                username={sessionUser.username}
                onChanged={(message) => notify(message, "PASSWORD_CHANGED", `@${sessionUser.username}`)}
              />
            </section>

            <div className="analytics-grid" style={{ marginBottom: "20px" }}>
              <section className="card">
                <div className="panel-title">
                  <div>
                    <small>ALTA DIRECTA DE CUENTAS (TABLAS users + token_ledger)</small>
                    <h2>Crear Nuevo Usuario (Lector o SuperAdmin)</h2>
                  </div>
                  <Icon name="user" />
                </div>

                <div className="work-form">
                  <div className="two-fields">
                    <label className="web-field">
                      <span>Username (@identificador)</span>
                      <input
                        placeholder="ej. daniel_hn"
                        value={newUsername}
                        onChange={(e) => setNewUsername(e.target.value)}
                      />
                    </label>
                    <label className="web-field">
                      <span>Correo Electrónico</span>
                      <input
                        placeholder="daniel@mangala.lat"
                        value={newEmail}
                        onChange={(e) => setNewEmail(e.target.value)}
                      />
                    </label>
                  </div>

                  <div className="two-fields">
                    <label className="web-field">
                      <span>Nombre Completo / Nombre Editorial</span>
                      <input
                        placeholder="Daniel Flores"
                        value={newFullName}
                        onChange={(e) => setNewFullName(e.target.value)}
                      />
                    </label>
                    <label className="web-field">
                      <span>Rol del Usuario</span>
                      <select
                        value={newRole}
                        onChange={(e) => setNewRole(e.target.value as "READER" | "SUPERADMIN")}
                      >
                        <option value="READER">READER (Lector App Móvil)</option>
                        <option value="SUPERADMIN">SUPERADMIN (Administrador Global)</option>
                      </select>
                      <small className="admin-hint">
                        Para autores: crea la cuenta como lector; la persona activa su Estudio Mangala en W2
                        (teléfono con código y cuenta bancaria) y apruebas su KYC abajo.
                      </small>
                    </label>
                  </div>

                  <div
                    style={{
                      display: "grid",
                      gridTemplateColumns: "1fr 1fr 1fr",
                      gap: "10px",
                    }}
                  >
                    <label className="web-field">
                      <span>País C.A.</span>
                      <select
                        value={newCountry}
                        onChange={(e) => setNewCountry(e.target.value)}
                      >
                        <option value="HN">[HN] Honduras</option>
                        <option value="GT">[GT] Guatemala</option>
                        <option value="SV">[SV] El Salvador</option>
                        <option value="CR">[CR] Costa Rica</option>
                        <option value="NI">[NI] Nicaragua</option>
                        <option value="PA">[PA] Panamá</option>
                      </select>
                    </label>
                    <label className="web-field">
                      <span>Fecha de Nacimiento</span>
                      <input
                        type="date"
                        value={newBirthDate}
                        onChange={(e) => setNewBirthDate(e.target.value)}
                      />
                    </label>
                    <label className="web-field">
                      <span>Tokens de Regalo (0–1000)</span>
                      <input
                        type="number"
                        min={0}
                        max={1000}
                        value={newTokens}
                        onChange={(e) => setNewTokens(Math.max(0, Math.min(1000, Number(e.target.value) || 0)))}
                      />
                    </label>
                  </div>

                  <label className="web-field">
                    <span>Contraseña Inicial</span>
                    <div className="admin-inline-row">
                      <input
                        value={newPassword}
                        placeholder="8+ caracteres con letras y números"
                        autoComplete="new-password"
                        onChange={(e) => setNewPassword(e.target.value)}
                      />
                      <Button onClick={generatePassword}>
                        <Icon name="key" size={14} /> Generar
                      </Button>
                    </div>
                    <small className="admin-hint">
                      Cópiala antes de crear la cuenta y compártela en privado: no se vuelve a mostrar.
                    </small>
                  </label>

                  <Button primary onClick={handleCreateUser}>
                    <Icon name="plus" size={16} /> Crear Cuenta en PostgreSQL →
                  </Button>
                </div>
              </section>

              <section className="card">
                <div className="panel-title">
                  <div>
                    <small>TRAZABILIDAD EN TIEMPO REAL (TABLA security_audit_logs)</small>
                    <h2>Bitácora de Seguridad Append-Only</h2>
                  </div>
                  <Icon name="shield" />
                </div>

                <div
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    gap: "10px",
                    maxHeight: "340px",
                    overflowY: "auto",
                  }}
                >
                  {auditLogs.map((log) => (
                    <div
                      key={log.id}
                      style={{
                        padding: "10px 12px",
                        borderRadius: "10px",
                        background: "var(--surface)",
                        border: "1px solid var(--line)",
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          marginBottom: "4px",
                        }}
                      >
                        <Badge>{log.action}</Badge>
                        <small style={{ color: "var(--ink-2)" }}>{log.timestamp}</small>
                      </div>
                      <p style={{ margin: "2px 0", fontSize: "13px" }}>
                        {log.details}
                      </p>
                      <small style={{ color: "var(--leaf-ink)" }}>
                        Actor: {log.actor} → Objetivo: {log.target}
                      </small>
                    </div>
                  ))}
                </div>
              </section>
            </div>

            <KycQueue notify={notify} onDecided={() => refresh("users", "dashboard")} />

            <section className="card">
              <div className="panel-title">
                <div>
                  <small>DIRECTORIO DE USUARIOS Y CREADORES (TABLA users)</small>
                  <h2>Control de Accesos, Verificación KYC y Baja de Usuarios</h2>
                </div>
                <Badge>{users.length} Cuentas Registradas</Badge>
              </div>

              <div className="admin-table-wrap">
                <table className="admin-table">
                  <thead>
                    <tr>
                      <th>Usuario / Correo</th>
                      <th>Nombre y País</th>
                      <th>Rol</th>
                      <th>KYC Mangala</th>
                      <th>Saldo Tokens / Obras</th>
                      <th>Estado</th>
                      <th>Acciones de Seguridad</th>
                    </tr>
                  </thead>
                  <tbody>
                    {users.map((u) => (
                      <tr key={u.id}>
                        <td>
                          <b>@{u.username}</b>
                          <small className="block-muted">{u.email}</small>
                        </td>
                        <td>
                          <b>{u.fullName}</b>
                          <small className="block-muted">
                            [{u.countryCode}] {u.penName ? `· ${u.penName}` : ""}
                          </small>
                        </td>
                        <td>
                          <Badge
                            tone={
                              u.role === "SUPERADMIN"
                                ? "gold"
                                : u.role === "MANGALA"
                                  ? "jade"
                                  : "dark"
                            }
                          >
                            {u.role}
                          </Badge>
                        </td>
                        <td>
                          {u.kycStatus === "VERIFIED" ? (
                            <Badge tone="success">VERIFICADO ✓</Badge>
                          ) : u.kycStatus === "PENDING" ? (
                            <Badge tone="gold">PENDIENTE KYC</Badge>
                          ) : u.kycStatus === "REJECTED" ? (
                            <Badge tone="danger">KYC RECHAZADO</Badge>
                          ) : (
                            <small className="block-muted">Lector</small>
                          )}
                        </td>
                        <td>
                          <b>{u.tokenBalance} Tokens</b>
                          <small className="block-muted">
                            {u.worksCount} obras publicadas
                          </small>
                        </td>
                        <td>
                          <Badge
                            tone={
                              u.status === "ACTIVE"
                                ? "success"
                                : u.status === "SUSPENDED"
                                  ? "gold"
                                  : "danger"
                            }
                          >
                            {u.status === "ACTIVE" ? "Activa" : u.status === "SUSPENDED" ? "Suspendida" : u.status}
                          </Badge>
                        </td>
                        <td>
                          {u.isProtected ? (
                            <small className="block-muted">
                              {u.isSelf ? "Tu cuenta (protegida)" : "Cuenta SUPERADMIN protegida"}
                            </small>
                          ) : (
                            <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                              <Button onClick={() => handleToggleUserStatus(u)}>
                                {u.status === "ACTIVE"
                                  ? "Suspender"
                                  : "Reactivar"}
                              </Button>
                              {u.status !== "DELETED" && (
                                <Button onClick={() => handleResetPassword(u)}>
                                  <Icon name="key" size={14} /> Contraseña temporal
                                </Button>
                              )}
                              {u.status !== "DELETED" && (
                                <Button onClick={() => handleDeleteUser(u)}>
                                  <Icon name="trash" size={14} /> Borrar
                                </Button>
                              )}
                            </div>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  );
}
