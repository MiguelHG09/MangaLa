/**
 * FRONTEND WEB EXCLUSIVO — MANGALA WEB STUDIO (VISTAS W1, W3, W4, W5A, W6, W7)
 * Desplegado en Cloudflare Workers (https://mangala.miguelhg09.workers.dev).
 * - W1: Landing pública → src/web/Landing.tsx
 * - W2: Login Unificado (en src/admin/SuperAdmin.tsx)
 * - W3: Dashboard de Analítica y Embudo de Retención Página por Página (01-18)
 * - W4: Creación de Ficha de Obra Original, Categorías y #Tags
 * - W5A: Subida de Capítulo WebP (Cero PDF), Sello SHA-256 y Simulador Móvil
 * - W6: Centro Financiero del Mangala (Plumas 70%, Propinas 90%, Balam Escrow y Retiros)
 * - W7: Contratos Smart Split de Dupla Creativa, Glosario sin Spoilers y Pausa Ética
 */
import { createContext, useContext, useEffect, useRef, useState } from "react";
import { Badge, Balam, Button, Cover, Icon, Logo, Toast } from "../components/ui";
import { hnlRate, lempiras, rememberHnlRate, usdFromLempiras } from "../components/money";
import type { SessionUser, SuperAdminTab } from "../admin/SuperAdmin";
import {
  ApiError,
  createWork,
  fetchMyWorks,
  fetchRetention,
  saveCollab,
  type RetentionPage,
  fetchStudioFinance,
  type PublishMode,
  uploadChapter,
  type StudioWorkEntry,
  type UploadChapterResult,
  fetchAuthOptions,
  uploadWorkCover,
  requestWithdrawal,
  setFastPass,
  type StudioFinance,
  type AgeRating,
  type CreatedWork,
  type ReadingDirection,
  type WorkFormat,
} from "../api/client";
import { TournamentScoreCard } from "./TournamentScore";
import { ReviewsPanel } from "./studio/ReviewsPanel";
import { ReaderComments } from "./studio/ReaderComments";
import { NovelEditor, NovelPreview } from "./studio/NovelEditor";
import {
  NovelStats,
  type PreviewTheme,
  PreviewThemeSwitch,
  PublishOptions,
  UnreleasedChapters,
  countWords,
  formatRelease,
  localToIso,
  pollProblem,
  scheduleProblem,
} from "./studio/ChapterPublishing";
import { MyWorks } from "./studio/MyWorks";
import { GlossaryEditor } from "./studio/GlossaryEditor";

/** W2P = "Mi perfil Mangala" (HU-04: editar los campos editables del autor). */
export type WebView = "W1" | "W2" | "W2P" | "W3" | "W4" | "W5A" | "W6" | "W7" | SuperAdminTab;

/** Sesión iniciada en W2, compartida con la barra lateral del Estudio. */
export const StudioSession = createContext<{
  user: SessionUser | null;
  logout: () => void;
  /** Actualiza la sesión en pantalla (p. ej. al cambiar el pseudónimo). */
  updateUser?: (patch: Partial<SessionUser>) => void;
}>({
  user: null,
  logout: () => {},
});

function initials(name: string) {
  const parts = name.replace(/^@/, "").split(/[\s_.-]+/).filter(Boolean);
  return (parts[0]?.[0] ?? "M").concat(parts[1]?.[0] ?? "").toUpperCase();
}

export function StudioSidebar({
  active,
  go,
}: {
  active: "analytics" | "works" | "upload" | "finance" | "collab" | "profile";
  go: (v: WebView) => void;
}) {
  const { user, logout } = useContext(StudioSession);
  const handle = user?.penName || (user ? `@${user.username}` : "@mangala");
  const isAdmin = user?.role === "SUPERADMIN";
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
        <span>{initials(handle)}</span>
        <div>
          <b>
            {handle} [{user?.countryCode || "HN"}]
          </b>
          <small>
            <Icon name="check" size={12} /> {isAdmin ? "SuperAdmin en el Estudio" : "Mangala"}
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
            Subir Capítulo{" "}
            <br />y Simulador
          </span>
        </button>
        <button className={active === "finance" ? "active" : ""} onClick={() => go("W6")}>
          <Icon name="wallet" />
          <span>Plumas, Merch y Billetera</span>
        </button>
        <button className={active === "collab" ? "active" : ""} onClick={() => go("W7")}>
          <Icon name="users" />
          <span>Duplas, Glosario y Hiatus</span>
        </button>
        <button className={active === "profile" ? "active" : ""} onClick={() => go("W2P")}>
          <Icon name="user" />
          <span>Mi perfil Mangala</span>
        </button>
      </nav>
      <div style={{ marginTop: "auto", display: "flex", flexDirection: "column", gap: "8px" }}>
        {isAdmin && (
          <button className="back-web" onClick={() => go("SA1")}>
            <Icon name="shield" size={14} /> Consola SuperAdmin
          </button>
        )}
        <button className="back-web" onClick={() => go("W1")}>
          ← Volver a la Web Principal
        </button>
        <button className="back-web" onClick={logout}>
          <Icon name="log-out" size={14} /> Cerrar sesión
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
              value="Banco Atlántida / BAC Honduras — Lempiras (HNL)"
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

// ---------------------------------------------------------------------------
// W4 · HU-12 (Ficha de obra, formato y sentido de lectura) y
//      HU-13 (Clasificación +18 prohibida, categoría, #Tags y torneo)
// ---------------------------------------------------------------------------

const FORMAT_OPTIONS: { value: WorkFormat; label: string }[] = [
  { value: "MANGA_COMIC", label: "Manga / Cómic" },
  { value: "WEBTOON_VERTICAL", label: "Webtoon Vertical" },
  { value: "NOVELA_LIGERA", label: "Novela Ligera" },
  { value: "ONE_SHOT", label: "One-shot" },
];

const DIRECTION_OPTIONS: { value: ReadingDirection; label: string }[] = [
  { value: "RTL", label: "Oriental RTL" },
  { value: "LTR", label: "Occidental LTR" },
];

const RATING_OPTIONS: { value: AgeRating; label: string }[] = [
  { value: "ATP", label: "ATP" },
  { value: "PLUS_13", label: "+13" },
  { value: "PLUS_16", label: "+16 Seinen" },
];

/** W4 → W5A: obra elegida en «Mis obras» para abrir directo su subida de capítulo. */
const PICKED_WORK_KEY = "mangala.studio.pickedWork";

// Respaldo si GET /api/auth/options no responde: categorías y #Tags sembrados en backend/app/database.py.
// Con conexión se usan los activos del catálogo (los que el SuperAdmin mantiene en SA2).
const DEFAULT_CATEGORIES = [
  { slug: "fantasia-mesoamericana", name: "Fantasía Mesoamericana / Acción" },
  { slug: "fantasia-historica", name: "Fantasía Histórica / Misterio" },
  { slug: "accion-sobrenatural", name: "Acción / Sobrenatural" },
  { slug: "cyberpunk-centroamericano", name: "Cyberpunk Centroamericano" },
  { slug: "terror-folclorico", name: "Terror Folclórico Regional" },
  { slug: "novela-ligera-regional", name: "Novela Ligera / Narrativa Ilustrada" },
];

const DEFAULT_TAGS = [
  "#MitologíaMaya",
  "#Nahual",
  "#Acción",
  "#FantasíaOscura",
  "#Honduras",
  "#CyberpunkCA",
  "#NovelaLigera",
  "#FolcloreCA",
  "#Seinen",
  "#Misterio",
];

const TITLE_MIN = 3;
const TITLE_MAX = 120;
const SYNOPSIS_MIN = 20;
const SYNOPSIS_MAX = 1000;
const MAX_TAGS = 10;
const COVER_MAX_BYTES = 8 * 1024 * 1024;
const COVER_TYPES = ["image/jpeg", "image/png", "image/webp"];

/** "mitología maya" → "#MitologíaMaya". Devuelve "" si no queda nada válido. */
function normalizeTag(raw: string) {
  const words = raw
    .replace(/#/g, " ")
    .split(/\s+/)
    .map((word) => word.replace(/[^\p{L}\p{N}]/gu, ""))
    .filter(Boolean);
  if (!words.length) return "";
  const joined = words
    .map((word, i) =>
      i === 0 && raw.trim().split(/\s+/).length === 1
        ? word
        : word.charAt(0).toUpperCase() + word.slice(1),
    )
    .join("");
  return `#${joined.slice(0, 30)}`;
}

function sameTag(a: string, b: string) {
  return a.toLocaleLowerCase("es") === b.toLocaleLowerCase("es");
}

interface WorkDraft {
  title: string;
  synopsis: string;
  format: WorkFormat;
  readingDir: ReadingDirection;
  ageRating: AgeRating;
  categorySlug: string;
  tags: string[];
}

type DraftErrors = Partial<Record<"title" | "synopsis" | "tags" | "categorySlug", string>>;

const EMPTY_DRAFT: WorkDraft = {
  title: "",
  synopsis: "",
  format: "MANGA_COMIC",
  readingDir: "RTL",
  ageRating: "ATP",
  categorySlug: DEFAULT_CATEGORIES[0].slug,
  tags: [],
};

function validateDraft(draft: WorkDraft): DraftErrors {
  const errors: DraftErrors = {};
  const title = draft.title.trim();
  const synopsis = draft.synopsis.trim();
  if (title.length < TITLE_MIN) errors.title = `Escribe un título de al menos ${TITLE_MIN} caracteres.`;
  else if (title.length > TITLE_MAX) errors.title = `El título no puede pasar de ${TITLE_MAX} caracteres.`;
  if (synopsis.length < SYNOPSIS_MIN)
    errors.synopsis = `La sinopsis necesita al menos ${SYNOPSIS_MIN} caracteres para atraer lectores.`;
  else if (synopsis.length > SYNOPSIS_MAX)
    errors.synopsis = `La sinopsis no puede pasar de ${SYNOPSIS_MAX} caracteres.`;
  if (!draft.tags.length) errors.tags = "Elige al menos un #Tag para que los lectores encuentren tu obra.";
  if (!draft.categorySlug) errors.categorySlug = "Elige la categoría principal.";
  return errors;
}

function describeApiError(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 401 || error.status === 403)
      return "Tu sesión expiró o no tiene permisos. Vuelve a iniciar sesión.";
    if (error.status >= 500)
      return `El servidor no pudo crear la obra (HTTP ${error.status}). Si ya tienes una obra con este mismo título, prueba con uno distinto.`;
    return error.message;
  }
  return "Ocurrió un error inesperado al guardar la obra.";
}

function FieldError({ message }: { message?: string }) {
  if (!message) return null;
  return (
    <small className="field-error" role="alert">
      <Icon name="alert-triangle" size={11} /> {message}
    </small>
  );
}

function WorkForm({
  draft,
  update,
  errors,
  categories,
  tagOptions,
  locked,
}: {
  draft: WorkDraft;
  update: (patch: Partial<WorkDraft>) => void;
  errors: DraftErrors;
  categories: { slug: string; name: string }[];
  tagOptions: string[];
  locked: boolean;
}) {
  const [newTag, setNewTag] = useState("");
  const [tagNotice, setTagNotice] = useState("");
  const isManga = draft.format === "MANGA_COMIC" || draft.format === "ONE_SHOT";

  const setFormat = (format: WorkFormat) =>
    // El backend guarda Webtoon y Novela Ligera siempre en LTR (works_router.py).
    update({ format, readingDir: format === "MANGA_COMIC" || format === "ONE_SHOT" ? draft.readingDir : "LTR" });

  const toggleTag = (tag: string) => {
    setTagNotice("");
    if (draft.tags.some((t) => sameTag(t, tag))) {
      update({ tags: draft.tags.filter((t) => !sameTag(t, tag)) });
    } else if (draft.tags.length >= MAX_TAGS) {
      setTagNotice(`Máximo ${MAX_TAGS} #Tags por obra.`);
    } else {
      update({ tags: [...draft.tags, tag] });
    }
  };

  const addCustomTag = () => {
    const tag = normalizeTag(newTag);
    if (!tag) {
      setTagNotice("Escribe una palabra para el #Tag (solo letras y números).");
      return;
    }
    if (draft.tags.some((t) => sameTag(t, tag))) {
      setTagNotice(`${tag} ya está seleccionado.`);
      setNewTag("");
      return;
    }
    if (draft.tags.length >= MAX_TAGS) {
      setTagNotice(`Máximo ${MAX_TAGS} #Tags por obra.`);
      return;
    }
    update({ tags: [...draft.tags, tag] });
    setNewTag("");
    setTagNotice("");
  };

  const visibleTags = [
    ...tagOptions,
    ...draft.tags.filter((t) => !tagOptions.some((o) => sameTag(o, t))),
  ];

  return (
    <fieldset className="work-form" disabled={locked}>
      <label className="web-field">
        <span>Título de la obra *</span>
        <input
          value={draft.title}
          maxLength={TITLE_MAX}
          placeholder="Ej. El Último Nahual…"
          aria-invalid={Boolean(errors.title)}
          onChange={(e) => update({ title: e.target.value })}
        />
        <FieldError message={errors.title} />
      </label>

      <label className="segment-label">FORMATO</label>
      <div className="segments" role="radiogroup" aria-label="Formato">
        {FORMAT_OPTIONS.map((option) => (
          <button
            type="button"
            key={option.value}
            role="radio"
            aria-checked={draft.format === option.value}
            className={draft.format === option.value ? "active" : ""}
            onClick={() => setFormat(option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>

      <div className="form-row">
        <div>
          <label className="segment-label">SENTIDO DE LECTURA</label>
          <div className="segments" role="radiogroup" aria-label="Sentido de lectura">
            {DIRECTION_OPTIONS.map((option) => (
              <button
                type="button"
                key={option.value}
                role="radio"
                aria-checked={draft.readingDir === option.value}
                className={draft.readingDir === option.value ? "active" : ""}
                disabled={!isManga && option.value === "RTL"}
                onClick={() => update({ readingDir: option.value })}
              >
                {option.label}
              </button>
            ))}
          </div>
          {!isManga && (
            <small className="form-hint">Webtoon y Novela Ligera se leen siempre de izquierda a derecha.</small>
          )}
        </div>
        <div>
          <label className="segment-label">CLASIFICACIÓN</label>
          <div className="segments" role="radiogroup" aria-label="Clasificación de edad">
            {RATING_OPTIONS.map((option) => (
              <button
                type="button"
                key={option.value}
                role="radio"
                aria-checked={draft.ageRating === option.value}
                className={draft.ageRating === option.value ? "active" : ""}
                onClick={() => update({ ageRating: option.value })}
              >
                {option.label}
              </button>
            ))}
            <button type="button" className="rating-banned" disabled title="Contenido +18 prohibido en MangaLa">
              <Icon name="ban" size={11} /> +18
            </button>
          </div>
          <small className="warning">Contenido +18 / NSFW prohibido en toda la plataforma</small>
        </div>
      </div>

      <label className="web-field">
        <span>Categoría principal *</span>
        <select
          value={draft.categorySlug}
          aria-invalid={Boolean(errors.categorySlug)}
          onChange={(e) => update({ categorySlug: e.target.value })}
        >
          {categories.map((category) => (
            <option key={category.slug} value={category.slug}>
              {category.name}
            </option>
          ))}
        </select>
        <small>Se congela 7 días antes del cierre del torneo</small>
        <FieldError message={errors.categorySlug} />
      </label>

      <div className="tag-editor">
        <label>
          <Icon name="tag" size={16} /> Etiquetas temáticas (#Tags de búsqueda) *
          <em className="tag-count">
            {draft.tags.length}/{MAX_TAGS}
          </em>
        </label>
        <div className="tag-row">
          {visibleTags.map((tag) => {
            const active = draft.tags.some((t) => sameTag(t, tag));
            return (
              <button
                type="button"
                key={tag}
                aria-pressed={active}
                className={active ? "active" : ""}
                onClick={() => toggleTag(tag)}
              >
                <Icon name={active ? "check" : "tag"} size={12} />
                {tag}
              </button>
            );
          })}
        </div>
        <div className="tag-add">
          <input
            value={newTag}
            maxLength={40}
            placeholder="Nuevo #Tag, ej. LeyendasCA…"
            aria-label="Nuevo #Tag"
            aria-invalid={Boolean(errors.tags)}
            onChange={(e) => setNewTag(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                addCustomTag();
              }
            }}
          />
          <button type="button" onClick={addCustomTag}>
            <Icon name="plus" size={12} /> Añadir #Tag
          </button>
        </div>
        {tagNotice && <small className="form-hint">{tagNotice}</small>}
        <FieldError message={errors.tags} />
      </div>

      <label className="web-field">
        <span>
          Sinopsis *{" "}
          <em className="char-count">
            {draft.synopsis.trim().length}/{SYNOPSIS_MAX}
          </em>
        </span>
        <textarea
          value={draft.synopsis}
          maxLength={SYNOPSIS_MAX}
          placeholder="¿De qué trata tu obra? Cuéntalo en pocas líneas, sin spoilers…"
          aria-invalid={Boolean(errors.synopsis)}
          onChange={(e) => update({ synopsis: e.target.value })}
        />
        <FieldError message={errors.synopsis} />
      </label>

    </fieldset>
  );
}

function W4({ go }: { go: (v: WebView) => void }) {
  const [draft, setDraft] = useState<WorkDraft>(EMPTY_DRAFT);
  const [showErrors, setShowErrors] = useState(false);
  const [saving, setSaving] = useState<"draft" | "review" | null>(null);
  const [apiError, setApiError] = useState("");
  const [created, setCreated] = useState<{ work: CreatedWork; savedAt: string } | null>(null);
  const [categories, setCategories] = useState(DEFAULT_CATEGORIES);
  const [tagOptions, setTagOptions] = useState(DEFAULT_TAGS);
  const [cover, setCover] = useState<{ url: string; name: string; file: File } | null>(null);
  const [coverUploadNote, setCoverUploadNote] = useState("");
  const mine = useMyWorks();
  const [coverError, setCoverError] = useState("");
  const alertRef = useRef<HTMLDivElement>(null);

  // Lleva la vista al aviso (éxito o error de la API) para que no quede fuera de pantalla.
  useEffect(() => {
    if (apiError || created) alertRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [apiError, created]);

  // Categorías y #Tags activos del catálogo (GET /api/auth/options); sin conexión quedan los sembrados.
  useEffect(() => {
    let cancelled = false;
    fetchAuthOptions()
      .then((options) => {
        if (cancelled) return;
        if (options.categories?.length) {
          const list = options.categories;
          setCategories(list);
          setDraft((d) => (list.some((c) => c.slug === d.categorySlug) ? d : { ...d, categorySlug: list[0].slug }));
        }
        const themeTags = options.tags.filter((t) => t.tag_type !== "REGION").map((t) => t.slug);
        if (themeTags.length) setTagOptions(themeTags.slice(0, 18));
      })
      .catch(() => {
        // Sin conexión: se usan las categorías y #Tags sembrados.
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => () => {
    if (cover) URL.revokeObjectURL(cover.url);
  }, [cover]);

  const errors = showErrors ? validateDraft(draft) : {};
  const locked = Boolean(created) || saving !== null;

  const update = (patch: Partial<WorkDraft>) => {
    setApiError("");
    setDraft((current) => ({ ...current, ...patch }));
  };

  const pickCover = async (file: File | undefined) => {
    setCoverError("");
    if (!file) return;
    if (file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf")) {
      setCoverError("PDF bloqueado: la portada debe ser una imagen JPG, PNG o WebP.");
      return;
    }
    // Un PDF renombrado a .png conserva su contenido "%PDF-": también se bloquea.
    if (await looksLikePdf(file)) {
      setCoverError("PDF bloqueado: el archivo es un PDF con otra extensión.");
      return;
    }
    if (!COVER_TYPES.includes(file.type)) {
      setCoverError("Formato no válido: usa una imagen JPG, PNG o WebP.");
      return;
    }
    if (file.size > COVER_MAX_BYTES) {
      setCoverError("La portada pesa más de 8 MB. Comprímela e inténtalo de nuevo.");
      return;
    }
    const url = URL.createObjectURL(file);
    try {
      await readImageSize(url);
    } catch {
      URL.revokeObjectURL(url);
      setCoverError("La imagen está dañada o no se puede leer. Prueba con otro archivo.");
      return;
    }
    setCover({ url, name: file.name, file });
  };

  const submit = async (toReview: boolean) => {
    setShowErrors(true);
    setApiError("");
    if (Object.keys(validateDraft(draft)).length) {
      // Enfoca el primer campo con error después de pintar los mensajes.
      requestAnimationFrame(() => {
        const first = document.querySelector<HTMLElement>('.work-form [aria-invalid="true"]');
        first?.focus();
        first?.scrollIntoView({ behavior: "smooth", block: "center" });
      });
      return;
    }
    setSaving(toReview ? "review" : "draft");
    try {
      const response = await createWork({
        title: draft.title.trim(),
        synopsis: draft.synopsis.trim(),
        format: draft.format,
        reading_dir: draft.format === "MANGA_COMIC" ? draft.readingDir : "LTR",
        age_rating: draft.ageRating,
        category_slug: draft.categorySlug,
        tags: draft.tags,
        submit_to_review: toReview,
      });
      // HU-12/13: la portada se sube después de crear la ficha (necesita el id de la obra).
      let coverNote = "";
      if (cover) {
        try {
          await uploadWorkCover(response.work.id, cover.file);
          coverNote = "Portada guardada (WebP de 1200 px).";
        } catch (coverErr) {
          coverNote = `La obra se creó, pero la portada no se subió: ${describeApiError(coverErr)} Puedes subirla desde «Mis obras».`;
        }
      }
      setCoverUploadNote(coverNote);
      setCreated({
        work: response.work,
        savedAt: new Date().toLocaleTimeString("es-HN", { hour: "2-digit", minute: "2-digit" }),
      });
      void mine.reload();
    } catch (error) {
      setApiError(describeApiError(error));
    } finally {
      setSaving(null);
    }
  };

  const startAnother = () => {
    setDraft(EMPTY_DRAFT);
    setCreated(null);
    setShowErrors(false);
    setApiError("");
    setCover(null);
    setCoverError("");
    setCoverUploadNote("");
  };

  const openUpload = (workId: number) => {
    sessionStorage.setItem(PICKED_WORK_KEY, String(workId));
    go("W5A");
  };

  const inReview = created?.work.moderation_status === "IN_REVIEW";

  return (
    <div className="web-page studio-layout">
      <StudioSidebar active="works" go={go} />
      <main className="studio-main">
        <header className="workspace-head">
          <div>
            <button onClick={() => go("W2")}>← Volver a Perfil Mangala</button>
            <h1>Mis obras y nueva ficha</h1>
            <Badge>Propiedad Intelectual 100% del Mangala</Badge>
          </div>
        </header>

        <MyWorks
          works={mine.works}
          state={mine.state}
          onChanged={() => void mine.reload()}
          onUpload={openUpload}
        />

        <div className="studio-section-heading">
          <small>NUEVA OBRA</small>
          <h2>Crear ficha de obra original</h2>
        </div>

        <div ref={alertRef} aria-live="polite">
        {created && (
          <div className="form-alert form-alert-ok" role="status">
            <Icon name="check" size={18} />
            <div>
              <b>
                «{created.work.title}» {inReview ? "se envió a revisión" : "se guardó como borrador"}
              </b>
              <span>
                {inReview
                  ? "Estado: En Revisión (IN_REVIEW). El equipo editorial la revisará y la publicará; mientras tanto ya puedes subir tu primer capítulo."
                  : "Estado: Borrador (DRAFT). Solo tú la ves hasta que la envíes a revisión."}
                {coverUploadNote ? ` ${coverUploadNote}` : ""}
              </span>
            </div>
          </div>
        )}
        {apiError && (
          <div className="form-alert form-alert-error" role="alert">
            <Icon name="alert-triangle" size={18} />
            <div>
              <b>No se pudo guardar la obra</b>
              <span>{apiError}</span>
            </div>
          </div>
        )}
        </div>

        <section className="card work-editor">
          <div className="cover-column">
            <div className="editor-cover">
              {cover ? (
                <img className="cover-preview" src={cover.url} alt={`Portada de ${draft.title || "tu obra"}`} />
              ) : (
                <Cover title={draft.title.trim() || "Tu obra"} />
              )}
              <div className={`cover-status ${cover ? "" : "cover-status-empty"}`}>
                <Icon name={cover ? "check" : "upload"} />
                {cover ? cover.name : "Sin portada · Vista previa"}
              </div>
            </div>
            <label className={`btn btn-secondary cover-pick ${locked ? "is-disabled" : ""}`}>
              <Icon name="upload" /> {cover ? "Reemplazar portada" : "Elegir portada"}
              <input
                type="file"
                accept={COVER_TYPES.join(",")}
                disabled={locked}
                onChange={(e) => {
                  pickCover(e.target.files?.[0]);
                  e.target.value = "";
                }}
              />
            </label>
            {coverError ? (
              <FieldError message={coverError} />
            ) : (
              <small>JPG, PNG o WebP · 1600 × 2400 px · Máx. 8 MB</small>
            )}
          </div>
          <WorkForm
            draft={draft}
            update={update}
            errors={errors}
            categories={categories}
            tagOptions={tagOptions}
            locked={locked}
          />
        </section>

        <div className="workspace-actions">
          <span>
            {created
              ? `Guardado hoy a las ${created.savedAt}`
              : saving
                ? "Guardando…"
                : "Los campos con * son obligatorios"}
          </span>
          {created ? (
            <>
              <Button onClick={startAnother}>Crear otra obra</Button>
              <Button primary onClick={() => openUpload(created.work.id)}>
                Subir Capítulo →
              </Button>
            </>
          ) : (
            <>
              <Button disabled={saving !== null} onClick={() => submit(false)}>
                {saving === "draft" ? "Guardando…" : "Guardar Borrador"}
              </Button>
              <Button primary disabled={saving !== null} onClick={() => submit(true)}>
                {saving === "review" ? "Enviando…" : "Enviar a Revisión y Subir Capítulo →"}
              </Button>
            </>
          )}
        </div>
      </main>
    </div>
  );
}

const ALLOWED_PAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];
const MAX_PAGES = 60;
const FREE_CHAPTERS = 3;

interface PageFile {
  id: string;
  file: File;
  url: string;
  width: number;
  height: number;
}

/** Lee los primeros bytes: un PDF siempre empieza con "%PDF-" aunque lo renombren a .png. */
async function looksLikePdf(file: File) {
  const head = new Uint8Array(await file.slice(0, 5).arrayBuffer());
  return String.fromCharCode(...head) === "%PDF-";
}

function readImageSize(url: string) {
  return new Promise<{ width: number; height: number }>((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve({ width: img.naturalWidth, height: img.naturalHeight });
    img.onerror = () => reject(new Error("No es una imagen válida"));
    img.src = url;
  });
}

function formatKb(bytes: number) {
  return bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function describeUploadError(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 0) return error.message;
    if (error.status === 401 || error.status === 403)
      return "Tu sesión expiró o no tiene permisos. Vuelve a iniciar sesión.";
    if (error.status === 400) return `El servidor rechazó el capítulo: ${error.message}`;
    if (error.status >= 500)
      return `El servidor no pudo procesar el capítulo (HTTP ${error.status}). Si ya existe un capítulo con ese número, usa otro.`;
    return error.message;
  }
  return "Ocurrió un error inesperado al subir el capítulo.";
}

function W5({ go, goMobile }: { go: (v: WebView) => void; goMobile: () => void }) {
  const { user } = useContext(StudioSession);
  const [works, setWorks] = useState<StudioWorkEntry[]>([]);
  const [worksState, setWorksState] = useState<"loading" | "ready" | "error">("loading");
  const [worksError, setWorksError] = useState("");
  const [workId, setWorkId] = useState<number | null>(null);
  const [chapterNumber, setChapterNumber] = useState(1);
  const [title, setTitle] = useState("");
  const [novelText, setNovelText] = useState("");
  const [authorNote, setAuthorNote] = useState("");
  const [pages, setPages] = useState<PageFile[]>([]);
  const [rejected, setRejected] = useState<string[]>([]);
  const [dragging, setDragging] = useState(false);
  const [guide, setGuide] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [result, setResult] = useState<UploadChapterResult | null>(null);
  const [publishMode, setPublishMode] = useState<PublishMode>("NOW");
  const [scheduledLocal, setScheduledLocal] = useState("");
  const [pollQuestion, setPollQuestion] = useState("");
  const [pollOptions, setPollOptions] = useState<string[]>(["", ""]);
  const [previewTheme, setPreviewTheme] = useState<PreviewTheme>("PAPEL");
  const [previewPage, setPreviewPage] = useState(0);
  const fileInput = useRef<HTMLInputElement>(null);

  const selected = works.find((w) => w.work.id === workId) ?? null;
  const isNovel = selected?.work.format === "NOVELA_LIGERA";
  const requiresTokens = chapterNumber > FREE_CHAPTERS;
  const usedNumbers = new Set(selected?.chapters.map((c) => c.chapter_number) ?? []);

  const pickWork = (entry: StudioWorkEntry | undefined) => {
    if (!entry) return;
    setWorkId(entry.work.id);
    const next = Math.max(0, ...entry.chapters.map((c) => c.chapter_number)) + 1;
    setChapterNumber(next);
  };

  useEffect(() => {
    let cancelled = false;
    fetchMyWorks(user?.penName, user?.role === "SUPERADMIN")
      .then((list) => {
        if (cancelled) return;
        setWorks(list);
        setWorksState("ready");
        const wanted = Number(sessionStorage.getItem(PICKED_WORK_KEY));
        sessionStorage.removeItem(PICKED_WORK_KEY);
        pickWork(list.find((w) => w.work.id === wanted) ?? list[0]);
      })
      .catch((error) => {
        if (cancelled) return;
        setWorksError(describeUploadError(error));
        setWorksState("error");
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.penName, user?.role]);

  // Libera las vistas previas al salir.
  const pagesRef = useRef(pages);
  pagesRef.current = pages;
  useEffect(() => () => pagesRef.current.forEach((p) => URL.revokeObjectURL(p.url)), []);

  const addFiles = async (list: FileList | File[]) => {
    const problems: string[] = [];
    const accepted: PageFile[] = [];
    for (const file of Array.from(list)) {
      const lower = file.name.toLowerCase();
      if (file.type === "application/pdf" || lower.endsWith(".pdf")) {
        problems.push(`${file.name}: PDF bloqueado. Sube cada página como JPG, PNG o WebP.`);
        continue;
      }
      if (await looksLikePdf(file)) {
        problems.push(`${file.name}: es un PDF con otra extensión. PDF bloqueado.`);
        continue;
      }
      if (!ALLOWED_PAGE_TYPES.includes(file.type)) {
        problems.push(`${file.name}: formato no permitido (${file.type || "desconocido"}).`);
        continue;
      }
      const url = URL.createObjectURL(file);
      try {
        const size = await readImageSize(url);
        accepted.push({ id: `${file.name}-${file.size}-${file.lastModified}-${Math.random()}`, file, url, ...size });
      } catch {
        URL.revokeObjectURL(url);
        problems.push(`${file.name}: la imagen está dañada o no se puede leer.`);
      }
    }
    setPages((prev) => {
      const room = MAX_PAGES - prev.length;
      if (accepted.length > room) {
        problems.push(`Máximo ${MAX_PAGES} páginas por capítulo: se omitieron ${accepted.length - room}.`);
        accepted.slice(room).forEach((p) => URL.revokeObjectURL(p.url));
      }
      return [...prev, ...accepted.slice(0, Math.max(0, room))];
    });
    setRejected(problems);
    setUploadError("");
  };

  const movePage = (index: number, delta: number) =>
    setPages((prev) => {
      const target = index + delta;
      if (target < 0 || target >= prev.length) return prev;
      const next = [...prev];
      [next[index], next[target]] = [next[target], next[index]];
      return next;
    });

  const removePage = (index: number) =>
    setPages((prev) => {
      URL.revokeObjectURL(prev[index].url);
      return prev.filter((_, i) => i !== index);
    });

  const problems: string[] = [];
  if (!selected) problems.push("Elige la obra del capítulo.");
  if (!title.trim()) problems.push("Escribe el título del capítulo.");
  if (usedNumbers.has(chapterNumber)) problems.push(`El capítulo ${chapterNumber} ya existe en esta obra.`);
  if (chapterNumber < 1) problems.push("El número de capítulo debe ser 1 o mayor.");
  if (isNovel ? !novelText.trim() : pages.length === 0)
    problems.push(isNovel ? "Escribe el texto del capítulo." : "Agrega al menos una página.");
  if (publishMode === "SCHEDULED") {
    const p = scheduleProblem(scheduledLocal);
    if (p) problems.push(p);
  }
  const pollIssue = pollProblem(pollQuestion, pollOptions);
  if (pollIssue) problems.push(pollIssue);

  const publish = async () => {
    if (problems.length || submitting || !selected) return;
    setSubmitting(true);
    setUploadError("");
    const form = new FormData();
    form.append("chapter_number", String(chapterNumber));
    form.append("title", title.trim());
    form.append("requires_tokens", String(requiresTokens));
    form.append("token_cost", requiresTokens ? "15" : "0");
    const note = authorNote.trim() ? `\n\n---\n\n*Nota del Mangala:* ${authorNote.trim()}` : "";
    form.append("novel_content_md", isNovel ? `${novelText.trim()}${note}` : note.trim());
    if (!isNovel) pages.forEach((p) => form.append("files", p.file, p.file.name));
    form.append("publish_mode", publishMode);
    if (publishMode === "SCHEDULED") form.append("scheduled_at", localToIso(scheduledLocal) ?? "");
    if (pollQuestion.trim()) {
      form.append("poll_question", pollQuestion.trim());
      form.append("poll_options", JSON.stringify(pollOptions.map((o) => o.trim()).filter(Boolean)));
    }
    try {
      const res = await uploadChapter(selected.work.id, form);
      setResult(res);
      setWorks((prev) =>
        prev.map((w) => (w.work.id === selected.work.id ? { ...w, chapters: [...w.chapters, res.chapter] } : w)),
      );
    } catch (error) {
      setUploadError(describeUploadError(error));
    } finally {
      setSubmitting(false);
    }
  };

  const resetAfterPublish = () => {
    pages.forEach((p) => URL.revokeObjectURL(p.url));
    setPages([]);
    setTitle("");
    setNovelText("");
    setAuthorNote("");
    setPollQuestion("");
    setPollOptions(["", ""]);
    setPreviewPage(0);
    setResult(null);
    setChapterNumber((n) => n + 1);
  };

  const replaceChapter = (chapter: StudioWorkEntry["chapters"][number]) =>
    setWorks((prev) =>
      prev.map((w) => (w.work.id === selected?.work.id ? { ...w, chapters: w.chapters.map((c) => (c.id === chapter.id ? { ...c, ...chapter } : c)) } : w)),
    );
  const dropChapter = (chapterId: number) =>
    setWorks((prev) => prev.map((w) => (w.work.id === selected?.work.id ? { ...w, chapters: w.chapters.filter((c) => c.id !== chapterId) } : w)));

  const words = countWords(novelText);
  const shownPage = Math.min(previewPage, Math.max(0, pages.length - 1));
  const cover = pages[shownPage];

  return (
    <div className="web-page studio-layout">
      <StudioSidebar active="upload" go={go} />
      <main className="studio-main upload-main">
        <header className="workspace-head upload-head">
          <div>
            <button onClick={() => go("W4")}>← Volver a Ficha de Obra</button>
            <h1>{selected ? `Subida del Capítulo ${chapterNumber}` : "Subir capítulo"}</h1>
            <p>{selected ? `${selected.work.title}${title.trim() ? ` · ${title.trim()}` : ""}` : "Elige una de tus obras"}</p>
          </div>
          <div className="upload-head-controls">
            <Badge tone={requiresTokens ? "gold" : "jade"}>
              {requiresTokens ? "Estreno · 15 Plumas" : `Gratis (caps. 1–${FREE_CHAPTERS})`}
            </Badge>
            <Badge>{isNovel ? "Novela Ligera · Texto" : "Manga / Webtoon · Lote WebP"}</Badge>
          </div>
        </header>

        {worksState === "error" && (
          <div className="form-alert form-alert-error" role="alert">
            <Icon name="alert-triangle" size={18} />
            <div>
              <b>No pudimos cargar tus obras</b>
              <span>{worksError}</span>
            </div>
          </div>
        )}
        {worksState === "ready" && works.length === 0 && (
          <div className="form-alert form-alert-info" role="status">
            <Icon name="book" size={18} />
            <div>
              <b>Aún no tienes obras</b>
              <span>Crea la ficha de tu obra en Mis Obras y después sube su primer capítulo aquí.</span>
            </div>
            <button type="button" className="sync-retry" onClick={() => go("W4")}>
              Crear obra
            </button>
          </div>
        )}

        <div className="upload-grid">
          <section className="card upload-panel">
            <div className="panel-title">
              <div>
                <small>CONTENIDO DEL CAPÍTULO</small>
                <h2>{isNovel ? "Editor de novela ligera" : "Páginas y orden de lectura"}</h2>
              </div>
              <span>{isNovel ? `${words} palabras` : `${pages.length} / ${MAX_PAGES} páginas · se guardan en 360, 720 y 1080 px`}</span>
            </div>

            <div className="two-fields chapter-meta">
              <label className="web-field">
                <span>Obra</span>
                <select
                  value={workId ?? ""}
                  disabled={worksState !== "ready" || works.length === 0}
                  onChange={(e) => pickWork(works.find((w) => w.work.id === Number(e.target.value)))}
                >
                  {worksState === "loading" && <option value="">Cargando obras…</option>}
                  {works.map((w) => (
                    <option key={w.work.id} value={w.work.id}>
                      {w.work.title}
                      {user?.role === "SUPERADMIN" && w.author ? ` (${w.author.pen_name})` : ""}
                    </option>
                  ))}
                </select>
              </label>
              <label className="web-field">
                <span>Número de capítulo</span>
                <input
                  type="number"
                  min={1}
                  value={chapterNumber}
                  onChange={(e) => setChapterNumber(Math.max(0, Math.floor(Number(e.target.value) || 0)))}
                  aria-invalid={usedNumbers.has(chapterNumber)}
                />
                <small>
                  {usedNumbers.has(chapterNumber)
                    ? "Ese número ya existe (publicado, programado o en borrador)."
                    : requiresTokens
                      ? "Capítulo de estreno: se desbloquea con 15 Plumas."
                      : "Los capítulos 1 a 3 siempre son gratuitos."}
                </small>
              </label>
            </div>
            <label className="web-field">
              <span>Título del capítulo</span>
              <input
                value={title}
                maxLength={120}
                placeholder="Ej. El Despertar del Jaguar"
                onChange={(e) => setTitle(e.target.value)}
              />
            </label>

            {isNovel ? (
              <>
                <NovelEditor workId={selected?.work.id ?? null} value={novelText} onChange={setNovelText} />
                <NovelStats words={words} />
              </>
            ) : (
              <>
                <div
                  className={`dropzone${dragging ? " dragging" : ""}`}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragging(true);
                  }}
                  onDragLeave={() => setDragging(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragging(false);
                    void addFiles(e.dataTransfer.files);
                  }}
                >
                  <Icon name="upload" size={32} />
                  <h3>Arrastra aquí tus páginas</h3>
                  <p>JPG, PNG o WebP · Hasta {MAX_PAGES} páginas por capítulo</p>
                  <Button onClick={() => fileInput.current?.click()}>Seleccionar archivos</Button>
                  <input
                    ref={fileInput}
                    type="file"
                    multiple
                    accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                    hidden
                    onChange={(e) => {
                      if (e.target.files) void addFiles(e.target.files);
                      e.target.value = "";
                    }}
                  />
                </div>
                <div className={`pdf-warning${rejected.length ? " pdf-warning-active" : ""}`} role={rejected.length ? "alert" : undefined}>
                  <Icon name="alert-triangle" size={18} />
                  <strong>PDF BLOQUEADO</strong>
                  {rejected.length ? (
                    <ul>
                      {rejected.map((msg) => (
                        <li key={msg}>{msg}</li>
                      ))}
                    </ul>
                  ) : (
                    <span>
                      Garantizamos lectura móvil fluida, compresión WebP y telemetría página por página.
                    </span>
                  )}
                </div>
                {pages.length > 0 && (
                  <ol className="page-grid page-grid-real">
                    {pages.map((p, i) => (
                      <li key={p.id}>
                        <div className="page-thumb" style={{ backgroundImage: `url(${p.url})` }}>
                          <span>{String(i + 1).padStart(2, "0")}</span>
                        </div>
                        <b title={p.file.name}>
                          #{String(i + 1).padStart(2, "0")} {p.file.name}
                        </b>
                        <small>
                          {p.width}×{p.height} · {formatKb(p.file.size)}
                          {p.width > p.height ? " · Doble página" : ""}
                        </small>
                        <div className="page-actions">
                          <button type="button" aria-label={`Subir página ${i + 1}`} disabled={i === 0} onClick={() => movePage(i, -1)}>
                            ↑
                          </button>
                          <button
                            type="button"
                            aria-label={`Bajar página ${i + 1}`}
                            disabled={i === pages.length - 1}
                            onClick={() => movePage(i, 1)}
                          >
                            ↓
                          </button>
                          <button type="button" aria-label={`Quitar página ${i + 1}`} onClick={() => removePage(i)}>
                            <Icon name="trash" size={13} />
                          </button>
                        </div>
                      </li>
                    ))}
                  </ol>
                )}
              </>
            )}
            <label className="web-field note-field">
              <span>Nota del Mangala al final del capítulo (opcional)</span>
              <input
                value={authorNote}
                maxLength={200}
                placeholder="Gracias por leer. El jade apenas empieza a despertar."
                onChange={(e) => setAuthorNote(e.target.value)}
              />
            </label>
            <PublishOptions
              mode={publishMode}
              onMode={setPublishMode}
              scheduledLocal={scheduledLocal}
              onScheduled={setScheduledLocal}
              pollQuestion={pollQuestion}
              onPollQuestion={setPollQuestion}
              pollOptions={pollOptions}
              onPollOptions={setPollOptions}
            />
          </section>
          <section className="card simulator-panel">
            <div className="panel-title">
              <div>
                <small>SIMULADOR EN TIEMPO REAL</small>
                <h2>Vista en App Móvil</h2>
              </div>
              <span className="live-dot">● EN VIVO</span>
            </div>
            <div className={`phone-preview${isNovel ? ` preview-theme-${previewTheme.toLowerCase()}` : ""}`}>
              <div className="phone-speaker" />
              <div className="preview-top">
                {selected?.work.title ?? "Tu obra"} <span>{isNovel ? "Cap." : `${pages.length ? shownPage + 1 : 1}/${Math.max(1, pages.length)}`}</span>
              </div>
              {isNovel ? (
                <div className="preview-novel">
                  <small>CAPÍTULO {chapterNumber}</small>
                  <h3>{title.trim() || "Título del capítulo"}</h3>
                  {novelText.trim() ? (
                    <NovelPreview markdown={novelText} />
                  ) : (
                    <p>Tu texto aparecerá aquí mientras escribes…</p>
                  )}
                </div>
              ) : cover ? (
                <div className={`preview-art preview-real${guide ? " with-guide" : ""}`}>
                  <img src={cover.url} alt={`Vista previa de la página ${shownPage + 1}: ${cover.file.name}`} />
                </div>
              ) : (
                <div className="preview-art">
                  <div className="preview-moon" />
                  <div className="preview-jaguar" />
                  <p>Agrega páginas para previsualizarlas</p>
                </div>
              )}
              <div className="preview-bottom">{selected?.work.reading_dir === "RTL" ? "Lectura RTL" : "Lectura vertical"}</div>
            </div>
            {isNovel ? (
              <PreviewThemeSwitch value={previewTheme} onChange={setPreviewTheme} />
            ) : (
              <>
                {pages.length > 1 && (
                  <div className="preview-pager">
                    <button type="button" className="chip-btn" disabled={shownPage === 0} onClick={() => setPreviewPage(shownPage - 1)} aria-label="Página anterior">
                      ‹ Anterior
                    </button>
                    <span>
                      Página {shownPage + 1} de {pages.length}
                    </span>
                    <button
                      type="button"
                      className="chip-btn"
                      disabled={shownPage >= pages.length - 1}
                      onClick={() => setPreviewPage(shownPage + 1)}
                      aria-label="Página siguiente"
                    >
                      Siguiente ›
                    </button>
                  </div>
                )}
                <label className="guide-switch">
                  <input type="checkbox" checked={guide} onChange={(e) => setGuide(e.target.checked)} />
                  <i />
                  <span>Guía de legibilidad de globos</span>
                </label>
              </>
            )}
            <Button onClick={goMobile}>
              <Icon name="phone" size={15} /> Ver en App Móvil
            </Button>
          </section>
        </div>

        {uploadError && (
          <div className="form-alert form-alert-error" role="alert">
            <Icon name="alert-triangle" size={18} />
            <div>
              <b>No se publicó el capítulo</b>
              <span>{uploadError}</span>
            </div>
          </div>
        )}

        <div className="workspace-actions">
          <span>
            <Icon name="shield" />{" "}
            {problems.length
              ? problems[0]
              : isNovel
                ? "Listo: el servidor guardará el texto y generará el sello SHA-256."
                : "Listo: el servidor convertirá las páginas a WebP en 3 tamaños y generará el sello SHA-256."}
          </span>
          <Button primary disabled={problems.length > 0 || submitting} onClick={() => void publish()}>
            {submitting
              ? "Subiendo y certificando…"
              : publishMode === "SCHEDULED"
                ? "Programar estreno →"
                : publishMode === "DRAFT"
                  ? "Guardar borrador →"
                  : "Publicar capítulo en la App Móvil →"}
          </Button>
        </div>
        {result && (
          <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="publish-title">
            <div className="publish-modal">
              <div className="success-ring">
                <Icon name="check" size={40} />
              </div>
              <Badge>{result.status === "draft" ? "BORRADOR GUARDADO" : result.status === "scheduled" ? "ESTRENO PROGRAMADO" : "PUBLICACIÓN CERTIFICADA"}</Badge>
              <h2 id="publish-title">
                {result.status === "draft"
                  ? `Capítulo ${result.chapter.chapter_number} guardado como borrador`
                  : result.status === "scheduled"
                    ? `Capítulo ${result.chapter.chapter_number} programado para el ${formatRelease(result.published_at)}`
                    : `¡Capítulo ${result.chapter.chapter_number} publicado con éxito!`}
              </h2>
              <p>
                {isNovel
                  ? `${result.word_count ?? 0} palabras · ${result.reading_minutes ?? 0} min de lectura${result.counts_for_tournament ? "" : ` · no cuenta para el torneo (menos de 800 palabras)`}.`
                  : `${result.webp_pages_count} páginas convertidas a WebP en ${result.page_sizes.join(", ")} px de ancho.`}{" "}
                {result.status === "draft"
                  ? "Nadie lo ve hasta que lo publiques desde «Borradores y estrenos programados»."
                  : result.status === "scheduled"
                    ? "Aparecerá solo en la App a esa hora."
                    : "Ya está disponible para los lectores."}{" "}
                {result.has_poll ? "Incluye tu mini-encuesta. " : ""}El sello SHA-256 de autoría quedó registrado.
              </p>
              <div className="hash">
                <span>SELLO DE AUTORÍA SHA-256</span>
                <code className="mono">{result.sha256_authorship_seal}</code>
              </div>
              <Button className="full" onClick={resetAfterPublish}>
                Subir otro capítulo
              </Button>
              <Button className="full" onClick={goMobile}>
                Ver en App Móvil →
              </Button>
            </div>
          </div>
        )}
        {selected && (
          <UnreleasedChapters workId={selected.work.id} chapters={selected.chapters} onUpdated={replaceChapter} onDeleted={dropChapter} />
        )}
        {selected && <ReaderComments workId={selected.work.id} workTitle={selected.work.title} />}
      </main>
    </div>
  );
}

/** Obras del autor en sesión (todas si es SuperAdmin), para W3 y W7. */
function useMyWorks() {
  const { user } = useContext(StudioSession);
  const [works, setWorks] = useState<StudioWorkEntry[]>([]);
  const [all, setAll] = useState<StudioWorkEntry[]>([]);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [error, setError] = useState("");
  const [workId, setWorkId] = useState<number | null>(null);

  const load = async () => {
    setState("loading");
    try {
      const list = await fetchMyWorks(undefined, true);
      const mine =
        user?.role === "SUPERADMIN" ? list : list.filter((w) => w.author?.pen_name === user?.penName);
      setAll(list);
      setWorks(mine);
      setWorkId((current) => (current && mine.some((w) => w.work.id === current) ? current : mine[0]?.work.id ?? null));
      setState("ready");
    } catch (e) {
      setError(describeUploadError(e));
      setState("error");
    }
  };

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.penName, user?.role]);

  const selected = works.find((w) => w.work.id === workId) ?? null;
  return { user, works, all, state, error, selected, setWorkId, reload: load };
}

function WorkPicker({
  works,
  selected,
  onPick,
  showAuthor,
}: {
  works: StudioWorkEntry[];
  selected: StudioWorkEntry | null;
  onPick: (id: number) => void;
  showAuthor: boolean;
}) {
  if (works.length <= 1) return null;
  return (
    <label className="web-field work-picker">
      <span>Obra</span>
      <select value={selected?.work.id ?? ""} onChange={(e) => onPick(Number(e.target.value))}>
        {works.map((w) => (
          <option key={w.work.id} value={w.work.id}>
            {w.work.title}
            {showAuthor && w.author ? ` (${w.author.pen_name})` : ""}
          </option>
        ))}
      </select>
    </label>
  );
}

const fmtInt = new Intl.NumberFormat("es-HN");

function W3({ go }: { go: (v: WebView) => void }) {
  const { user, works, state, error, selected, setWorkId } = useMyWorks();
  const [funnel, setFunnel] = useState<RetentionPage[]>([]);
  const [funnelChapter, setFunnelChapter] = useState<number | null>(null);
  const [funnelSource, setFunnelSource] = useState<{ source?: string; readers?: number; min?: number }>({});
  const [funnelState, setFunnelState] = useState<"idle" | "loading" | "ready" | "error">("idle");

  useEffect(() => {
    if (!selected) return;
    let cancelled = false;
    setFunnelState("loading");
    fetchRetention(selected.work.id)
      .then((res) => {
        if (cancelled) return;
        setFunnel([...res.pages_funnel].sort((a, b) => a.page_number - b.page_number));
        setFunnelChapter(res.chapter_number ?? null);
        setFunnelSource({ source: res.source, readers: res.readers_count, min: res.min_readers_for_telemetry });
        setFunnelState("ready");
      })
      .catch(() => {
        if (!cancelled) setFunnelState("error");
      });
    return () => {
      cancelled = true;
    };
  }, [selected?.work.id]);

  const average = funnel.length
    ? funnel.reduce((sum, p) => sum + p.retention_pct, 0) / funnel.length
    : null;
  // Página marcada por el backend con alerta; si no hay, la de mayor caída respecto a la anterior.
  const dropAt = (i: number) => (i > 0 ? funnel[i - 1].retention_pct - funnel[i].retention_pct : 0);
  let dropIndex = funnel.findIndex((p, i) => i > 0 && Boolean(p.drop_alert_note));
  if (dropIndex < 0) {
    funnel.forEach((_, i) => {
      if (dropAt(i) > (dropIndex >= 0 ? dropAt(dropIndex) : 0)) dropIndex = i;
    });
  }
  const dropSize = dropIndex > 0 ? dropAt(dropIndex) : 0;
  const dropPage = dropSize > 0 ? funnel[dropIndex] : null;

  const w = selected?.work;
  const presale = selected?.presale_campaign;
  const lastPage = funnel.length ? String(funnel[funnel.length - 1].page_number).padStart(2, "0") : "—";

  const kpis: [string, string, string, string][] = [
    [
      "Lecturas Verificadas",
      w ? fmtInt.format(w.verified_readers_count ?? 0) : "—",
      w?.boost_48h_active ? "Proof-of-Read · Boost 48h activo" : "Lectores con Proof-of-Read",
      "eye",
    ],
    [
      "Retención Oficial",
      average != null ? `${average.toFixed(1)}%` : "—",
      funnelChapter ? `Promedio del capítulo ${funnelChapter}` : "Sin capítulos con páginas",
      "bar-chart",
    ],
    [
      "Votos Verificados",
      w ? `${fmtInt.format(w.verified_votes_count ?? 0)} votos` : "—",
      (() => {
        const n = selected?.chapters.filter((c) => c.requires_tokens).length ?? 0;
        return `${n} ${n === 1 ? "capítulo" : "capítulos"} de estreno con Plumas`;
      })(),
      "coins",
    ],
    [
      "Pre-orden Ganador",
      presale ? `${presale.reserved_copies} / ${presale.goal_copies}` : "Sin preventa",
      presale
        ? `${lempiras(presale.reserved_copies * presale.unit_price_usd)} en Balam Escrow`
        : "Se abre al ganar el Torneo Mensual",
      "package",
    ],
  ];

  return (
    <div className="web-page studio-layout">
      <StudioSidebar active="analytics" go={go} />
      <main className="studio-main dashboard-main">
        <header className="workspace-head">
          <div>
            <button>Dashboard editorial</button>
            <h1>{w ? `Rendimiento de ${w.title}` : "Rendimiento de tus obras"}</h1>
            <Badge>Datos Proof-of-Read en vivo</Badge>
          </div>
          <WorkPicker
            works={works}
            selected={selected}
            onPick={(id) => setWorkId(id)}
            showAuthor={user?.role === "SUPERADMIN"}
          />
        </header>

        {state === "error" && (
          <div className="form-alert form-alert-error" role="alert">
            <Icon name="alert-triangle" size={18} />
            <div>
              <b>No pudimos cargar tus obras</b>
              <span>{error}</span>
            </div>
          </div>
        )}
        {state === "ready" && works.length === 0 && (
          <div className="form-alert form-alert-info" role="status">
            <Icon name="book" size={18} />
            <div>
              <b>Aún no tienes obras</b>
              <span>Crea tu primera ficha en Mis Obras para empezar a medir lecturas y retención.</span>
            </div>
            <button type="button" className="sync-retry" onClick={() => go("W4")}>
              Crear obra
            </button>
          </div>
        )}

        <div className="kpi-grid" aria-busy={state === "loading"}>
          {kpis.map(([label, value, note, icon], i) => (
            <article className={`card kpi-card kpi-${i}`} key={label}>
              <Icon name={icon} />
              <small>{label}</small>
              <strong>{state === "loading" ? "…" : value}</strong>
              <span>{note}</span>
            </article>
          ))}
        </div>
        <div className="analytics-grid">
          <section className="card retention-panel">
            <div className="panel-title">
              <div>
                <small>
                  {funnelChapter
                    ? funnel.length
                      ? `CAPÍTULO ${funnelChapter} · PÁGINAS 01–${lastPage}`
                      : `CAPÍTULO ${funnelChapter} · SIN PÁGINAS`
                    : "ÚLTIMO CAPÍTULO"}
                </small>
                <h2>Embudo de Retención Página por Página</h2>
              </div>
              {average != null && <Badge>{average.toFixed(1)}% PROMEDIO</Badge>}
            </div>
            {funnelState === "loading" && <p className="block-muted">Cargando embudo…</p>}
            {funnelState === "error" && (
              <p className="block-muted">No se pudo cargar la retención de esta obra.</p>
            )}
            {funnelState === "ready" && funnel.length === 0 && (
              <p className="block-muted">
                Esta obra aún no tiene páginas publicadas. Sube un capítulo para ver su retención.
              </p>
            )}
            {funnel.length > 0 && funnelState === "ready" && (
              <div className="chart-scroll">
                <div
                  className="retention-chart"
                  role="img"
                  aria-label={`Retención por página: ${funnel.map((p) => `página ${p.page_number} ${p.retention_pct}%`).join(", ")}`}
                >
                  {funnel.map((p) => (
                    <div key={p.page_number} className={dropPage?.page_number === p.page_number ? "drop" : ""}>
                      <span>{Math.round(p.retention_pct)}%</span>
                      <i style={{ height: `${Math.max(2, p.retention_pct)}%` }} />
                      <small>{String(p.page_number).padStart(2, "0")}</small>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {funnelState === "ready" && funnel.length > 0 && (
              <p className="funnel-source">
                <Icon name={funnelSource.source === "telemetry" ? "check" : "clock"} size={14} />
                {funnelSource.source === "telemetry"
                  ? `Calculado con ${fmtInt.format(funnelSource.readers ?? 0)} lectores reales del capítulo (telemetría de la App).`
                  : `Datos de referencia: el embudo se calcula con lectores reales a partir de ${funnelSource.min ?? 10} lecturas (hoy ${fmtInt.format(funnelSource.readers ?? 0)}).`}
              </p>
            )}
            {dropPage ? (
              <div className="drop-alert">
                <Icon name="alert-triangle" />
                <span>
                  <b>
                    Alerta de Caída · -{dropSize.toFixed(0)}% en Pág. {String(dropPage.page_number).padStart(2, "0")}
                  </b>
                  {dropPage.drop_alert_note || "La mayor pérdida de lectores del capítulo. Revisa esa página en el Simulador Móvil."}
                </span>
                <Button onClick={() => go("W5A")}>Abrir Simulador</Button>
              </div>
            ) : null}
          </section>
          <ReviewsPanel workId={selected?.work.id ?? null} />
        </div>
        <div className="workspace-actions">
          <span>
            {selected ? `${selected.chapters.length} capítulos publicados · ${selected.tags?.join(" ") ?? ""}` : ""}
          </span>
          <Button onClick={() => go("W5A")}>Subir capítulo</Button>
          <Button primary onClick={() => go("W6")}>
            Ir a Finanzas, Plumas y Merch →
          </Button>
        </div>
      </main>
    </div>
  );
}

const fmtDay = (iso?: string | null) => {
  if (!iso) return "—";
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? iso
    : d.toLocaleDateString("es-HN", { day: "2-digit", month: "short", year: "numeric" });
};
const WITHDRAW_STATUS: Record<string, { label: string; tone: "jade" | "gold" | "danger" | "dark" | "success" }> = {
  PENDING_REVIEW: { label: "En revisión", tone: "jade" },
  APPROVED: { label: "Aprobado", tone: "jade" },
  PAID: { label: "Pagado", tone: "success" },
  REJECTED: { label: "Rechazado", tone: "danger" },
};

function W6({ go }: { go: (v: WebView) => void }) {
  const [finance, setFinance] = useState<StudioFinance | null>(null);
  const [loadState, setLoadState] = useState<"loading" | "ready" | "error">("loading");
  const [loadError, setLoadError] = useState("");
  const [withdrawOpen, setWithdrawOpen] = useState(false);
  const [amount, setAmount] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [withdrawError, setWithdrawError] = useState("");
  const [receipt, setReceipt] = useState<{ folio: string; amountUsd: number; bank: string } | null>(null);

  const load = async () => {
    setLoadState("loading");
    try {
      const data = await fetchStudioFinance();
      rememberHnlRate(data.hnl_rate ?? (data.currency?.code === "HNL" ? data.currency.rate : undefined));
      setFinance(data);
      setLoadState("ready");
    } catch (error) {
      setLoadError(describeFinanceError(error));
      setLoadState("error");
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const profile = finance?.profile ?? null;
  // Todo se muestra en Lempiras con la tasa oficial de SA4 (el backend guarda dólares).
  const rate = finance?.hnl_rate ?? hnlRate();
  const fmtL = (usd: number) => lempiras(usd, rate);
  const minPayout = finance?.min_payout_usd ?? 25;
  const blockedReason = finance?.withdraw_blocked_reason ?? "";
  const breakdown = finance?.breakdown ?? [];
  const fastPass = finance?.fast_pass_chapters ?? [];
  const [fastPassBusy, setFastPassBusy] = useState<number | null>(null);
  const [fastPassMsg, setFastPassMsg] = useState("");
  const available = profile ? finance?.available_usd ?? 0 : 0;
  const bankName = profile?.bank_name || "Banco local";
  const bankAccount = profile?.bank_account_masked ? ` · ${profile.bank_account_masked}` : "";
  const split = profile ? finance?.revenue_split : undefined;
  const escrow = profile ? finance?.presale_campaigns_escrow ?? [] : [];
  const escrowUsd = escrow.reduce((sum, c) => sum + c.reserved_copies * c.unit_price_usd, 0);
  const mainCampaign = escrow[0];
  const history = finance?.withdrawal_history ?? [];
  const pendingCount = history.filter((w) => w.status === "PENDING_REVIEW").length;

  // La persona escribe Lempiras; al backend se manda el equivalente en dólares.
  const parsedAmount = Number(amount);
  const availableL = Math.round(available * rate * 100) / 100;
  const minPayoutL = Math.round(minPayout * rate * 100) / 100;
  const amountError =
    amount.trim() === ""
      ? "Escribe el monto a retirar."
      : !Number.isFinite(parsedAmount) || parsedAmount <= 0
        ? "El monto debe ser mayor que cero."
        : parsedAmount < minPayoutL
          ? `El retiro mínimo es ${fmtL(minPayout)}.`
          : parsedAmount > availableL
            ? `No puedes retirar más de tu saldo disponible (${fmtL(available)}).`
            : "";

  const toggleFastPass = async (chapterId: number, enabled: boolean) => {
    setFastPassBusy(chapterId);
    setFastPassMsg("");
    try {
      await setFastPass(chapterId, enabled);
      setFastPassMsg(enabled ? "Fast-Pass activado." : "Capítulo liberado: ya es gratis para todos.");
      void load();
    } catch (error) {
      setFastPassMsg(describeFinanceError(error));
    } finally {
      setFastPassBusy(null);
    }
  };

  const openWithdraw = () => {
    setAmount(available > 0 ? availableL.toFixed(2) : "");
    setWithdrawError("");
    setWithdrawOpen(true);
  };

  const submitWithdraw = async () => {
    if (amountError || submitting) return;
    setSubmitting(true);
    setWithdrawError("");
    try {
      const amountUsd = Math.min(usdFromLempiras(parsedAmount, rate), available);
      const res = await requestWithdrawal(amountUsd, bankName);
      if (!res.record) {
        // El backend devuelve folio aunque no haya perfil Mangala; sin registro no hay retiro real.
        setWithdrawError("El servidor no registró la solicitud: tu cuenta no tiene un perfil Mangala activo.");
        return;
      }
      setWithdrawOpen(false);
      setReceipt({ folio: res.withdrawal_folio, amountUsd: res.amount_usd, bank: res.bank_name });
      void load();
    } catch (error) {
      setWithdrawError(describeFinanceError(error));
    } finally {
      setSubmitting(false);
    }
  };

  const kpis: [string, string, string, string][] = [
    [
      "Saldo Disponible para Retiro",
      loadState === "ready" ? fmtL(available) : "—",
      loadState === "ready"
        ? finance?.pending_usd
          ? `${fmtL(finance.pending_usd)} por liberar`
          : available > 0
            ? "Listo para retirar a tu banco local"
            : "Aún no tienes saldo para retirar"
        : "Cargando saldo…",
      "wallet",
    ],
    [
      "Ingresos por Plumas (70% neto)",
      split ? fmtL(split.chapter_tokens_70pct_usd) : "—",
      "15 Plumas por capítulo de estreno · Habilita voto del lector",
      "coins",
    ],
    [
      "Pre-orden Ganador en Balam Escrow",
      loadState === "ready" ? fmtL(escrowUsd) : "—",
      mainCampaign
        ? `${mainCampaign.reserved_copies}/${mainCampaign.goal_copies} copias · 90% neto al alcanzar la meta`
        : "Sin campañas de preventa activas",
      "package",
    ],
  ];

  return (
    <div className="web-page studio-layout">
      <StudioSidebar active="finance" go={go} />
      <main className="studio-main finance-main">
        <header className="workspace-head">
          <div>
            <button>Centro financiero</button>
            <h1>Plumas, Merch y Billetera</h1>
            <Badge tone="gold">Liquidación local en Lempiras (HNL)</Badge>
          </div>
          <Button onClick={() => void load()} disabled={loadState === "loading"}>
            <Icon name="refresh" /> {loadState === "loading" ? "Actualizando…" : "Actualizar saldo"}
          </Button>
        </header>

        {loadState === "error" && (
          <div className="form-alert form-alert-error" role="alert">
            <Icon name="alert-triangle" size={18} />
            <div>
              <b>No pudimos cargar tus finanzas</b>
              <span>{loadError}</span>
            </div>
            <button type="button" className="sync-retry" onClick={() => void load()}>
              Reintentar
            </button>
          </div>
        )}

        <div className="finance-kpis" aria-busy={loadState === "loading"}>
          {kpis.map(([label, value, note, icon], i) => (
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
                <small>DESGLOSE DE REGALÍAS</small>
                <h2>De dónde viene tu saldo</h2>
              </div>
              <Icon name="feather" />
            </div>
            {breakdown.length > 0 ? (
              breakdown.map((row) => (
                <div className="chapter-setting" key={row.source_type}>
                  <span>
                    <b>{row.label}</b>
                    <small>
                      Bruto {fmtL(row.gross_usd)} · tienda {fmtL(row.store_fee_usd)} · plataforma{" "}
                      {fmtL(row.platform_fee_usd)}
                    </small>
                  </span>
                  <b>{fmtL(row.net_usd)}</b>
                </div>
              ))
            ) : split ? (
              [
                ["Desbloqueo de capítulos con Plumas", "70% neto al Mangala", split.chapter_tokens_70pct_usd],
                ["Propinas de lectores en votos", "90% neto al Mangala", split.reader_tips_90pct_usd],
                ["Regalías de Merch Oficial", "Ventas de artículos de tu obra", split.official_merch_royalties_usd],
              ].map(([title, note, value]) => (
                <div className="chapter-setting" key={String(title)}>
                  <span>
                    <b>{title}</b>
                    <small>{note}</small>
                  </span>
                  <b>{fmtL(Number(value))}</b>
                </div>
              ))
            ) : (
              <p className="block-muted">
                {loadState === "loading" ? "Cargando desglose…" : "Sin datos de regalías."}
              </p>
            )}
            {escrow.length > 0 && (
              <div className="merch-sales">
                <h3>
                  <Icon name="package" /> Preventa física en Balam Escrow
                </h3>
                {escrow.map((c) => (
                  <div key={c.id}>
                    <span>{c.edition_title}</span>
                    <b>
                      {c.reserved_copies}/{c.goal_copies} copias · {fmtL(c.reserved_copies * c.unit_price_usd)}
                      {c.your_expected_net_usd != null ? ` · tu parte: ${fmtL(c.your_expected_net_usd)}` : ""}
                    </b>
                  </div>
                ))}
              </div>
            )}
          </section>
          <section className="card pro-bank">
            <div className="panel-title">
              <div>
                <small>RETIRO A BANCO LOCAL</small>
                <h2>Cuenta destino e historial</h2>
              </div>
              <Icon name="wallet" />
            </div>
            <div className="bank-account">
              <small>CUENTA BANCARIA DESTINO</small>
              <h3>{profile ? `${bankName}${bankAccount}` : "Sin cuenta registrada"}</h3>
              <p>
                {profile
                  ? `A nombre de ${profile.display_name} (${profile.pen_name}) · ${profile.bank_currency || "HNL"}`
                  : "Activa tu perfil Mangala para registrar una cuenta bancaria."}
              </p>
              {profile && (
                <Badge
                  tone={
                    profile.verification_status === "VERIFIED"
                      ? "jade"
                      : profile.verification_status === "REJECTED"
                        ? "danger"
                        : "gold"
                  }
                >
                  {profile.verification_status === "VERIFIED"
                    ? "Cuenta verificada"
                    : profile.verification_status === "REJECTED"
                      ? "Verificación rechazada"
                      : "Verificación pendiente"}
                </Badge>
              )}
            </div>
            <div className="withdraw-summary">
              <span>Disponible ahora</span>
              <strong>{loadState === "ready" ? fmtL(available) : "—"}</strong>
              <small>
                {loadState === "ready" ? `Retiro mínimo ${fmtL(minPayout)}` : "Cargando…"}
              </small>
            </div>
            <div className="merch-sales withdraw-history">
              <h3>
                <Icon name="clock" /> Solicitudes de retiro
                {pendingCount ? <Badge tone="gold">{pendingCount} en revisión</Badge> : null}
              </h3>
              {history.length === 0 ? (
                <p className="block-muted">
                  {loadState === "loading" ? "Cargando…" : "Aún no has solicitado retiros."}
                </p>
              ) : (
                history.map((w) => {
                  const st = WITHDRAW_STATUS[w.status] ?? { label: w.status, tone: "dark" as const };
                  return (
                    <div key={w.id}>
                      <span>
                        <b className="mono">{w.withdrawal_folio}</b> · {fmtDay(w.requested_at)}
                      </span>
                      <b>
                        {fmtL(w.amount_usd)} <Badge tone={st.tone}>{st.label}</Badge>
                      </b>
                    </div>
                  );
                })
              )}
            </div>
          </section>
        </div>
        <TournamentScoreCard />
        {fastPass.length > 0 && (
          <section className="card token-config">
            <div className="panel-title">
              <div>
                <small>FAST-PASS · ACCESO ANTICIPADO</small>
                <h2>Tus últimos 3 capítulos por obra</h2>
              </div>
              <Icon name="clock" />
            </div>
            <p className="block-muted">
              Un capítulo con Fast-Pass cuesta {fastPass[0]?.token_cost || 15} Plumas durante sus primeros 7 días y luego se
              libera gratis para todos. Recibes el 70 % del neto de cada desbloqueo. Los capítulos 1 a 3 siempre son gratis.
            </p>
            {fastPassMsg && <p className="block-muted">{fastPassMsg}</p>}
            {fastPass.map((ch) => (
              <div className="chapter-setting" key={ch.chapter_id}>
                <span>
                  <b>
                    {ch.work_title} · Cap. {ch.chapter_number}
                  </b>
                  <small>
                    {ch.is_free
                      ? "Gratis para todos"
                      : ch.fast_pass_until
                        ? `Fast-Pass hasta el ${fmtDay(ch.fast_pass_until)}`
                        : `De pago (${ch.token_cost} Plumas)`}
                  </small>
                </span>
                {ch.can_release ? (
                  <Button onClick={() => void toggleFastPass(ch.chapter_id, false)} disabled={fastPassBusy !== null}>
                    {fastPassBusy === ch.chapter_id ? "Guardando…" : "Liberar ya"}
                  </Button>
                ) : ch.can_enable ? (
                  <Button primary onClick={() => void toggleFastPass(ch.chapter_id, true)} disabled={fastPassBusy !== null}>
                    {fastPassBusy === ch.chapter_id ? "Guardando…" : "Activar Fast-Pass"}
                  </Button>
                ) : (
                  <small className="block-muted">
                    {ch.chapter_number <= 3 ? "Siempre gratis (caps. 1–3)" : "Ya pasó su semana de estreno"}
                  </small>
                )}
              </div>
            ))}
          </section>
        )}
        <div className="workspace-actions">
          <span>
            <Icon name="shield" />{" "}
            {blockedReason && profile
              ? blockedReason
              : "Cada retiro queda pendiente de aprobación del equipo de MangaLa"}
          </span>
          <Button onClick={() => go("W7")}>Configurar Split Pay de Dupla Creativa</Button>
          <Button
            primary
            onClick={openWithdraw}
            disabled={loadState !== "ready" || !profile || available <= 0 || finance?.can_withdraw === false}
          >
            Solicitar Retiro a Banco Local →
          </Button>
        </div>

        {withdrawOpen && (
          <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="withdraw-title">
            <div className="publish-modal">
              <Badge tone="gold">RETIRO A BANCO LOCAL</Badge>
              <h2 id="withdraw-title">¿Cuánto quieres retirar?</h2>
              <p>
                Destino: {bankName}
                {bankAccount}. Saldo disponible: <b>{fmtL(available)}</b>.
              </p>
              <label className="web-field">
                <span>Monto en Lempiras (L)</span>
                <input
                  type="number"
                  inputMode="decimal"
                  min="0.01"
                  step="0.01"
                  max={availableL}
                  value={amount}
                  autoFocus
                  aria-invalid={Boolean(amountError)}
                  aria-describedby="withdraw-help"
                  onChange={(e) => setAmount(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") void submitWithdraw();
                    if (e.key === "Escape") setWithdrawOpen(false);
                  }}
                />
                <small id="withdraw-help">
                  {amountError || "Llega en 1–2 días hábiles tras la aprobación."}
                </small>
              </label>
              {withdrawError && (
                <div className="form-alert form-alert-error" role="alert">
                  <Icon name="alert-triangle" size={18} />
                  <div>
                    <b>No se pudo solicitar el retiro</b>
                    <span>{withdrawError}</span>
                  </div>
                </div>
              )}
              <div style={{ display: "flex", gap: 10, justifyContent: "flex-end", flexWrap: "wrap" }}>
                <Button onClick={() => setWithdrawOpen(false)} disabled={submitting}>
                  Cancelar
                </Button>
                <Button primary onClick={() => void submitWithdraw()} disabled={Boolean(amountError) || submitting}>
                  {submitting ? "Enviando…" : "Confirmar retiro"}
                </Button>
              </div>
            </div>
          </div>
        )}

        {receipt && (
          <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="receipt-title">
            <div className="publish-modal">
              <div className="success-ring">
                <Icon name="check" size={38} />
              </div>
              <Badge>SOLICITUD REGISTRADA</Badge>
              <h2 id="receipt-title">Retiro enviado a revisión</h2>
              <p>
                Folio <b className="mono">{receipt.folio}</b> · {fmtL(receipt.amountUsd)} a {receipt.bank}.
                El equipo de MangaLa lo revisará para aprobarlo.
              </p>
              <Button className="full" onClick={() => setReceipt(null)}>
                Cerrar comprobante
              </Button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function describeFinanceError(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 401 || error.status === 403)
      return "Tu sesión expiró o no tiene permisos. Vuelve a iniciar sesión.";
    if (error.status === 0) return error.message;
    return error.message || `Error HTTP ${error.status}`;
  }
  return "Ocurrió un error inesperado con tus finanzas.";
}

function W7({ go, goMobile }: { go: (v: WebView) => void; goMobile: () => void }) {
  const { user, works, all, state, error, selected, setWorkId, reload } = useMyWorks();
  const [confirmEnd, setConfirmEnd] = useState(false);
  const [split, setSplit] = useState<"50" | "60">("50");
  const [partner, setPartner] = useState("");
  const [hiatus, setHiatus] = useState(false);
  const [returnNote, setReturnNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");
  const [savedMsg, setSavedMsg] = useState("");

  // Autores registrados (perfiles Mangala con obras), para elegir la dupla.
  const authors = Array.from(
    new Map(
      all
        .filter((w) => w.author)
        .map((w) => [w.author!.id, w.author!] as const),
    ).values(),
  );
  const owner = selected?.author ?? null;
  const contract = selected?.smart_split_contract ?? null;
  const partnerOptions = authors.filter((a) => a.id !== owner?.id);

  // Al cambiar de obra, carga su contrato y su estado de pausa.
  useEffect(() => {
    if (!selected) return;
    const c = selected.smart_split_contract;
    setSplit(c && c.primary_share_pct === 60 ? "60" : "50");
    const current = c ? authors.find((a) => a.id === c.collaborator_author_id) : undefined;
    setPartner(current?.pen_name ?? "");
    setConfirmEnd(false);
    setHiatus(Boolean(selected.work.hiatus_active));
    setReturnNote(selected.work.hiatus_return_note ?? "");
    setSaveError("");
    setSavedMsg("");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected?.work.id, all.length]);

  const primaryPct = split === "60" ? 60 : 50;
  const returnError = hiatus && !returnNote.trim() ? "Indica la fecha de regreso que verán tus lectores." : "";

  const partnerName = partner.trim();
  const partnerIsSelf = Boolean(
    owner && partnerName.replace(/^@/, "").toLowerCase() === owner.pen_name.replace(/^@/, "").toLowerCase(),
  );

  const save = async (endContract = false) => {
    if (!selected || saving || returnError || partnerIsSelf) return;
    setSaving(true);
    setSaveError("");
    setSavedMsg("");
    try {
      const res = await saveCollab(selected.work.id, {
        partner_pen_name: endContract ? null : partnerName || null,
        primary_share_pct: primaryPct,
        collaborator_share_pct: 100 - primaryPct,
        hiatus_active: hiatus,
        hiatus_return_note: hiatus ? returnNote.trim() : returnNote.trim() || null,
        end_contract: endContract,
      });
      setSavedMsg(
        endContract
          ? "Contrato terminado. Las ganancias ya registradas no cambian."
          : res.smart_split_contract
            ? "Contrato Smart Split y estado de la obra guardados."
            : "Estado de la obra guardado.",
      );
      setConfirmEnd(false);
      if (endContract) setPartner("");
      setTimeout(() => setSavedMsg(""), 5000);
      await reload();
    } catch (e) {
      setSaveError(describeUploadError(e));
    } finally {
      setSaving(false);
    }
  };

  const initialsOf = (name?: string) =>
    (name || "?")
      .replace(/^@/, "")
      .split(/[\s_]+/)
      .map((p) => p[0])
      .join("")
      .slice(0, 2)
      .toUpperCase();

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
          <WorkPicker
            works={works}
            selected={selected}
            onPick={(id) => setWorkId(id)}
            showAuthor={user?.role === "SUPERADMIN"}
          />
        </header>

        {state === "error" && (
          <div className="form-alert form-alert-error" role="alert">
            <Icon name="alert-triangle" size={18} />
            <div>
              <b>No pudimos cargar tus obras</b>
              <span>{error}</span>
            </div>
          </div>
        )}
        {state === "ready" && works.length === 0 && (
          <div className="form-alert form-alert-info" role="status">
            <Icon name="book" size={18} />
            <div>
              <b>Aún no tienes obras</b>
              <span>Crea una ficha en Mis Obras para configurar duplas, glosario y pausas.</span>
            </div>
          </div>
        )}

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
              Asocia un co-autor registrado para dividir automáticamente cada ingreso por Plumas,
              Propinas, Merch Oficial y Pre-orden Física. La suma siempre es 100%.
            </p>
            <label className="segment-label">DISTRIBUCIÓN DE REGALÍAS NETAS</label>
            <div className="segments" role="radiogroup" aria-label="Distribución de regalías">
              <button
                role="radio"
                aria-checked={split === "50"}
                className={split === "50" ? "active" : ""}
                onClick={() => setSplit("50")}
              >
                50% / 50%
              </button>
              <button
                role="radio"
                aria-checked={split === "60"}
                className={split === "60" ? "active" : ""}
                onClick={() => setSplit("60")}
              >
                60% / 40%
              </button>
            </div>
            <div className="split-person">
              <span className="author-avatar-small">{initialsOf(owner?.pen_name)}</span>
              <div>
                <b>Autor Principal</b>
                <small>
                  {owner ? `${owner.display_name ?? ""} · ${owner.pen_name}` : "—"}
                </small>
              </div>
              <strong>{primaryPct}%</strong>
            </div>
            <div className="split-person">
              <span className="author-avatar-small guest">{initialsOf(partner)}</span>
              <div>
                <b>Co-Autor/a</b>
                <input
                  className="partner-select"
                  aria-label="Pseudónimo del co-autor"
                  name="partner-pen-name"
                  list="partner-options"
                  autoComplete="off"
                  spellCheck={false}
                  placeholder="Pseudónimo del Mangala…"
                  value={partner}
                  aria-invalid={partnerIsSelf}
                  onChange={(e) => setPartner(e.target.value)}
                />
                <datalist id="partner-options">
                  {partnerOptions.map((a) => (
                    <option key={a.id} value={a.pen_name}>
                      {a.display_name ?? ""}
                    </option>
                  ))}
                </datalist>
              </div>
              <strong>{100 - primaryPct}%</strong>
            </div>
            {partnerIsSelf && (
              <small className="field-error" role="alert">
                <Icon name="alert-triangle" size={11} /> El co-autor debe ser otra persona.
              </small>
            )}
            <div className={`contract-status ${contract ? "is-active" : ""}`}>
              <Icon name={contract ? "check" : "users"} />
              <span>
                <b>{contract ? "Contrato activo" : "Sin dupla"}</b>
                {contract
                  ? `Con ${authors.find((a) => a.id === contract.collaborator_author_id)?.pen_name ?? "tu co-autor"} · ${contract.primary_share_pct}% / ${contract.collaborator_share_pct}%`
                  : "Escribe el pseudónimo de otro Mangala y guarda para crear el contrato."}
              </span>
              {contract && !confirmEnd && (
                <button type="button" className="chip-btn ghost danger" onClick={() => setConfirmEnd(true)}>
                  Terminar
                </button>
              )}
            </div>
            {contract && confirmEnd && (
              <div className="confirm-inline" role="alertdialog" aria-labelledby="end-contract-title">
                <p id="end-contract-title">
                  ¿Terminar el contrato? Los ingresos nuevos irán 100% al autor principal; lo ya repartido no cambia.
                </p>
                <div>
                  <button type="button" className="chip-btn ghost" onClick={() => setConfirmEnd(false)} disabled={saving}>
                    Cancelar
                  </button>
                  <button type="button" className="chip-btn danger" onClick={() => void save(true)} disabled={saving}>
                    {saving ? "Terminando…" : "Terminar contrato"}
                  </button>
                </div>
              </div>
            )}
          </section>
          <GlossaryEditor
            workId={selected?.work.id ?? null}
            terms={selected?.glossary_terms ?? []}
            chapterCount={selected?.chapters.length ?? 0}
          />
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
                regreso, tu obra muestra un aviso oficial y congela tu métrica de retención sin
                penalización.
              </span>
            </div>
            <label className="web-field">
              <span>Fecha de regreso anunciada</span>
              <input
                value={returnNote}
                maxLength={80}
                placeholder="Ej. 15 de Noviembre · Cap. 6"
                onChange={(e) => setReturnNote(e.target.value)}
                aria-invalid={Boolean(returnError)}
              />
              {returnError && (
                <small className="field-error" role="alert">
                  <Icon name="alert-triangle" size={11} /> {returnError}
                </small>
              )}
            </label>
            <div className={`hiatus-preview ${hiatus ? "active" : ""}`}>
              <Icon name="pause-circle" />
              <span>
                <b>{hiatus ? "Pausa programada activa" : "Publicación regular"}</b>
                {hiatus
                  ? `Regreso anunciado a lectores: ${returnNote.trim() || "—"}`
                  : "Próximo capítulo según calendario editorial"}
              </span>
            </div>
          </section>
        </div>
        {savedMsg && <Toast>{savedMsg}</Toast>}
        {saveError && (
          <div className="form-alert form-alert-error" role="alert">
            <Icon name="alert-triangle" size={18} />
            <div>
              <b>No se guardaron los cambios</b>
              <span>{saveError}</span>
            </div>
          </div>
        )}
        <div className="workspace-actions">
          <span>
            <Icon name="shield" /> Acuerdos auditables en smart_split_contracts
          </span>
          <Button onClick={goMobile}>Previsualizar Perfil Público del Mangala</Button>
          <Button primary disabled={!selected || saving || Boolean(returnError) || partnerIsSelf} onClick={() => void save()}>
            {saving ? "Guardando…" : "Guardar Dupla y Estado de Obra →"}
          </Button>
        </div>
      </main>
    </div>
  );
}

export { QR, W3, W4, W5, W6, W7 };
