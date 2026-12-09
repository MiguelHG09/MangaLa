/**
 * Cliente HTTP oficial de MangaLa
 * Conecta el Mangala Web Studio (Cloudflare Workers) y la App Móvil (React Native Expo)
 * con el Backend FastAPI + PostgreSQL 16 alojado en el Raspberry Pi 8GB.
 */
const SESSION_TOKEN_KEY = "mangala_jwt";

/**
 * Por defecto las peticiones van a `/api/...` en el MISMO dominio del Web Studio:
 *  - En producción, el Worker de mangala.miguelhg09.workers.dev las reenvía al Raspberry Pi
 *    (Workers VPC), sin CORS y sin URLs de túnel que cambien.
 *  - En `npm run dev`, Vite las reenvía al Worker público (o a tu Docker local si defines
 *    `MANGALA_API_PROXY=http://localhost:8090` en `.env`; ver vite.config.ts).
 * Solo define `VITE_API_URL` si necesitas forzar otro servidor completo.
 */
export const API_BASE_URL =
  import.meta.env.VITE_API_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  "";

/** Error de la API con el código HTTP (0 = sin conexión con el servidor). */
export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function getSessionToken(): string | null {
  try {
    return localStorage.getItem(SESSION_TOKEN_KEY);
  } catch {
    return null;
  }
}

/** Guarda el JWT devuelto por POST /api/auth/login (HU-03) para las siguientes peticiones. */
export function saveSessionToken(token: string) {
  try {
    localStorage.setItem(SESSION_TOKEN_KEY, token);
  } catch {
    // Almacenamiento bloqueado (modo privado): la sesión dura solo esta pestaña.
  }
}

export function clearSessionToken() {
  try {
    localStorage.removeItem(SESSION_TOKEN_KEY);
  } catch {
    // Nada que limpiar.
  }
}

function readErrorDetail(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  // FastAPI devuelve una lista de errores de validación (HTTP 422).
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => (item as { msg?: string })?.msg)
      .filter(Boolean);
    if (messages.length) return messages.join(" · ");
  }
  return `Error HTTP ${status}`;
}

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getSessionToken();
  const headers: Record<string, string> = {
    ...(options.body instanceof FormData
      ? {}
      : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers as Record<string, string>),
  };

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
    });
  } catch {
    throw new ApiError(
      "No pudimos conectar con el servidor de MangaLa. Revisa tu conexión e inténtalo de nuevo.",
      0,
    );
  }

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new ApiError(readErrorDetail(errorBody, response.status), response.status);
  }

  return response.json() as Promise<T>;
}

// ---------------------------------------------------------------------------
// Contraseñas (HU-03): cambiar con sesión y recuperar con código
// ---------------------------------------------------------------------------

export interface PasswordChangedResponse {
  status: string;
  access_token: string;
  user: { username: string; must_change_password: boolean };
}

/** Cambia la contraseña con sesión: cierra las demás sesiones y devuelve un token nuevo (se guarda aquí). */
export async function changeMyPassword(currentPassword: string, newPassword: string) {
  const data = await apiRequest<PasswordChangedResponse>("/api/auth/me/password", {
    method: "POST",
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });
  saveSessionToken(data.access_token);
  return data;
}

/** Pide el código de 6 dígitos. La respuesta es la misma exista o no la cuenta. */
export function requestPasswordReset(identifier: string) {
  return apiRequest<{ status: string; detail: string; ttl_minutes: number }>("/api/auth/password/forgot", {
    method: "POST",
    body: JSON.stringify({ identifier }),
  });
}

export function resetPasswordWithCode(identifier: string, code: string, newPassword: string) {
  return apiRequest<{ status: string; detail: string }>("/api/auth/password/reset", {
    method: "POST",
    body: JSON.stringify({ identifier, code, new_password: newPassword }),
  });
}

// ---------------------------------------------------------------------------
// W6 (HU-08): desglose del puntaje del torneo
// ---------------------------------------------------------------------------

export interface TournamentScoreEntry {
  tournament: { id: number; name: string; league: string; status: string; ends_at: string; min_verified_readers: number };
  work: { id: number; title: string };
  components: {
    verified_votes: number;
    leader_votes: number;
    votes_pct_of_leader: number;
    retention_rate: number;
    /** HU-21: retención que entra al puntaje (promedio bayesiano con el mínimo de lectores del torneo). */
    retention_adjusted: number;
    rating_avg: number;
    editorial_score: number;
  };
  verified_readers: number;
  meets_min_readers: boolean;
  final_score: number;
  position: number | null;
  competitors: number;
  is_disqualified: boolean;
  is_winner: boolean;
  final_rank: number | null;
}

export function fetchTournamentScore() {
  return apiRequest<{ weights: Record<"votes" | "retention" | "rating" | "editorial", number>; entries: TournamentScoreEntry[] }>(
    "/api/payments/studio/tournament",
  );
}

// ---------------------------------------------------------------------------
// Catálogo editorial (works_router.py)
// ---------------------------------------------------------------------------

export type WorkFormat = "MANGA_COMIC" | "WEBTOON_VERTICAL" | "NOVELA_LIGERA" | "ONE_SHOT";
export type ReadingDirection = "RTL" | "LTR";
export type AgeRating = "ATP" | "PLUS_13" | "PLUS_16";

export interface CreateWorkPayload {
  title: string;
  synopsis: string;
  format: WorkFormat;
  reading_dir: ReadingDirection;
  age_rating: AgeRating;
  category_slug: string;
  tags: string[];
  submit_to_review: boolean;
}

export interface CreatedWork {
  id: number;
  title: string;
  slug: string;
  moderation_status: "DRAFT" | "IN_REVIEW" | string;
}

export interface CatalogEntry {
  work: { id: number; title: string };
  category: { slug: string; name: string } | null;
  tags: string[];
}

/** HU-12 / HU-13 · W4: POST /api/works */
export function createWork(payload: CreateWorkPayload) {
  return apiRequest<{ status: string; work: CreatedWork; tags: string[] }>("/api/works", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** GET /api/works (por defecto solo PUBLISHED; "ALL" incluye todas). */
export function fetchWorks(moderationStatus: "PUBLISHED" | "ALL" = "PUBLISHED") {
  return apiRequest<CatalogEntry[]>(
    `/api/works?moderation_status=${encodeURIComponent(moderationStatus)}`,
  );
}

// ---------------------------------------------------------------------------
// Finanzas del Mangala (payments_router.py) — W6
// ---------------------------------------------------------------------------

export interface WithdrawalRecord {
  id: number;
  withdrawal_folio: string;
  amount_usd: number;
  amount_local: number;
  bank_name: string;
  bank_account_masked?: string | null;
  status: "PENDING_REVIEW" | "APPROVED" | "PAID" | "REJECTED" | string;
  requested_at?: string | null;
  review_note?: string | null;
}

export interface StudioFinance {
  profile: {
    pen_name: string;
    display_name: string;
    bank_name?: string | null;
    bank_account_masked?: string | null;
    bank_currency?: string | null;
    verification_status?: string;
    available_earnings_usd: number;
    pending_escrow_usd: number;
  } | null;
  available_usd: number;
  available_hnl: number;
  revenue_split: {
    chapter_tokens_70pct_usd: number;
    reader_tips_90pct_usd: number;
    official_merch_royalties_usd: number;
  };
  presale_campaigns_escrow: {
    id: number;
    edition_title: string;
    reserved_copies: number;
    goal_copies: number;
    unit_price_usd: number;
    escrow_status: string;
    work_title?: string;
    closes_at?: string | null;
    /** Lo que te tocaría a ti (90 % del neto, con tu parte del Smart Split) si la campaña llega a la meta. */
    your_expected_net_usd?: number;
  }[];
  withdrawal_history: WithdrawalRecord[];
  /** Ganancias que aún no se liberan (preventas en escrow hasta su fecha de cierre). */
  pending_usd?: number;
  /** Desglose real por fuente desde creator_earnings. */
  breakdown?: FinanceBreakdownRow[];
  fast_pass_chapters?: FastPassChapter[];
  min_payout_usd?: number;
  can_withdraw?: boolean;
  /** Por qué no puedes retirar todavía (KYC pendiente, saldo menor al mínimo…). */
  withdraw_blocked_reason?: string;
  currency?: { code: string; rate: number };
  /** Lempiras por dólar (SA4). La web muestra todos los montos en Lempiras. */
  hnl_rate?: number;
}

export interface FinanceBreakdownRow {
  source_type: string;
  label: string;
  gross_usd: number;
  store_fee_usd: number;
  platform_fee_usd: number;
  net_usd: number;
}

export interface FastPassChapter {
  work_id: number;
  work_title: string;
  publication_status: string;
  chapter_id: number;
  chapter_number: number;
  title: string;
  published_at: string;
  token_cost: number;
  fast_pass_until: string | null;
  is_free: boolean;
  can_enable: boolean;
  can_release: boolean;
}

/** HU-08 · W6: activa el Fast-Pass de un capítulo reciente o lo libera antes de tiempo. */
export function setFastPass(chapterId: number, enabled: boolean) {
  return apiRequest<{ status: string; chapter_id: number; is_free: boolean; fast_pass_until: string | null }>(
    `/api/payments/studio/chapters/${chapterId}/fast-pass`,
    { method: "PUT", body: JSON.stringify({ enabled }) },
  );
}

/** HU-08 · W6: GET /api/payments/studio/finance */
export function fetchStudioFinance() {
  return apiRequest<StudioFinance>("/api/payments/studio/finance");
}

/** HU-09 · W6: POST /api/payments/studio/withdraw (queda PENDING_REVIEW para SA1). */
export function requestWithdrawal(amountUsd: number, bankName: string) {
  return apiRequest<{
    status: string;
    withdrawal_folio: string;
    amount_usd: number;
    amount_local: number;
    bank_name: string;
    record: WithdrawalRecord | null;
  }>("/api/payments/studio/withdraw", {
    method: "POST",
    body: JSON.stringify({ amount_usd: amountUsd, bank_name: bankName }),
  });
}

// ---------------------------------------------------------------------------
// Sesión (auth_router.py)
// ---------------------------------------------------------------------------

export interface MeResponse {
  user: {
    username: string;
    email: string;
    full_name?: string | null;
    role: "SUPERADMIN" | "MANGALA" | "READER";
    country_code?: string | null;
  };
  mangala_profile: { pen_name?: string | null } | null;
}

/** HU-03: GET /api/auth/me — recupera la sesión guardada al recargar la página. */
export function fetchCurrentUser() {
  return apiRequest<MeResponse>("/api/auth/me");
}

export type CreatorRole = "INTEGRAL" | "ILUSTRADOR" | "ESCRITOR";
export type CollabStatus = "ABIERTO_GUIONISTA" | "ABIERTO_ILUSTRADOR" | "CERRADO";

export interface MangalaProfileData {
  id: number;
  pen_name: string;
  display_name: string;
  creator_role: CreatorRole;
  bio: string;
  phone_sms_verified: string;
  bank_name: string;
  bank_account_masked: string;
  bank_currency: string;
  verification_status: "PENDING" | "VERIFIED" | "REJECTED";
  /** Motivo que dejó el SuperAdmin al decidir el KYC (SA5); se muestra si fue rechazado. */
  kyc_review_note?: string | null;
  collab_status: CollabStatus;
  open_to_collab: boolean;
  avatar_url?: string | null;
  banner_url?: string | null;
  social_links: Record<string, string>;
  phone_verified_at?: string | null;
}

export interface ActivateMangalaPayload {
  pen_name: string;
  display_name: string;
  creator_role: CreatorRole;
  /** Teléfono ya verificado con OTP (POST /api/auth/phone/verify), p. ej. +50499001122. */
  phone_e164: string;
  bank_name: string;
  /** Solo los últimos 4 dígitos: MangaLa guarda la cuenta enmascarada. */
  bank_account_last4: string;
  bank_currency: string;
  bio?: string;
  collab_status?: CollabStatus;
  social_links?: Record<string, string>;
  sworn_originality: boolean;
}

/** HU-04 · W2: POST /api/auth/activate-mangala (exige OTP verificado; el KYC queda en revisión). */
export function activateMangala(payload: ActivateMangalaPayload) {
  return apiRequest<{ status: string; mangala_profile: MangalaProfileData }>("/api/auth/activate-mangala", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** HU-04 · W2: edita SOLO campos editables; verificación, saldos y estadísticas se rechazan con 400. */
export function updateMangalaProfile(payload: Partial<Omit<ActivateMangalaPayload, "sworn_originality">> & {
  avatar_url?: string | null;
  banner_url?: string | null;
}) {
  return apiRequest<{ status: string; mangala_profile: MangalaProfileData; kyc_reset: boolean }>(
    "/api/auth/mangala-profile",
    { method: "PATCH", body: JSON.stringify(payload) },
  );
}

/** GET /api/auth/me completo (perfil Mangala con sus campos editables). */
export function fetchMyProfile() {
  return apiRequest<{ user: MeResponse["user"]; mangala_profile: MangalaProfileData | null }>("/api/auth/me");
}

export interface AuthOptions {
  countries: { code: string; name: string; currency_code: string; phone_prefix: string | null }[];
  tags: { slug: string; display_name: string; tag_type: "THEME" | "REGION" | "MOOD" }[];
  /** Categorías activas del catálogo (W4 · HU-12). */
  categories?: { slug: string; name: string }[];
  creator_roles: CreatorRole[];
  collab_statuses: CollabStatus[];
  social_keys: string[];
  rules: { min_favorite_tags: number; max_favorite_tags: number; password_min_length: number; min_age: number; plus16_age: number };
  otp: { delivery: "demo" | "log" | string; ttl_seconds: number };
}

/** HU-01: países, #Tags y reglas para los formularios (público). */
export function fetchAuthOptions() {
  return apiRequest<AuthOptions>("/api/auth/options");
}

export interface RegisterPayload {
  username: string;
  email: string;
  password: string;
  full_name: string;
  birth_date: string; // AAAA-MM-DD (inmutable después del registro)
  country_code: string;
  favorite_tags: string[];
}

/** HU-01 / HU-02: POST /api/auth/register — la edad (+16) la calcula el servidor. */
export function registerAccount(payload: RegisterPayload) {
  return apiRequest<{
    access_token: string;
    role: MeResponse["user"]["role"];
    is_over_16: boolean;
    user: MeResponse["user"];
  }>("/api/auth/register", { method: "POST", body: JSON.stringify(payload) });
}

/** HU-04: envía un código OTP de 6 dígitos. En modo de prueba (sin SMS) el código viene en demo_code. */
export function requestPhoneOtp(phoneE164: string) {
  return apiRequest<{ status: string; phone_e164: string; expires_in_seconds: number; delivery: string; demo_code?: string }>(
    "/api/auth/phone/request-otp",
    { method: "POST", body: JSON.stringify({ phone_e164: phoneE164 }) },
  );
}

/** HU-04: confirma el código OTP. */
export function verifyPhoneOtp(phoneE164: string, code: string) {
  return apiRequest<{ status: string; phone_e164: string }>("/api/auth/phone/verify", {
    method: "POST",
    body: JSON.stringify({ phone_e164: phoneE164, code }),
  });
}

// ---------------------------------------------------------------------------
// Subida de capítulos (works_router.py) — W5A
// ---------------------------------------------------------------------------

export interface StudioWorkEntry {
  work: {
    id: number;
    title: string;
    format: WorkFormat;
    reading_dir: ReadingDirection;
    moderation_status: string;
    verified_readers_count?: number;
    verified_votes_count?: number;
    boost_48h_active?: boolean;
    hiatus_active?: boolean;
    hiatus_return_note?: string | null;
    is_tournament_winner?: boolean;
    cover_url?: string;
    synopsis?: string;
    age_rating?: AgeRating;
  };
  category?: { slug: string; name: string } | null;
  author: { id: number; pen_name: string; display_name?: string; creator_role?: string } | null;
  chapters: {
    id: number;
    chapter_number: number;
    title: string;
    requires_tokens?: boolean;
    published_at?: string;
    /** Solo para el autor: PUBLISHED (ya visible), SCHEDULED (estreno programado) o DRAFT (borrador). */
    publication?: ChapterPublication;
    word_count?: number;
    has_poll?: boolean;
  }[];
  tags?: string[];
  presale_campaign?: {
    reserved_copies: number;
    goal_copies: number;
    unit_price_usd: number;
    escrow_status: string;
  } | null;
  glossary_terms?: { id: number; term: string; definition: string; min_chapter_number: number }[];
  smart_split_contract?: {
    primary_share_pct: number;
    collaborator_share_pct: number;
    primary_author_id: number;
    collaborator_author_id: number;
    active: boolean;
  } | null;
  tournament_enrollments?: {
    tournament_id?: number;
    verified_votes: number;
    verified_readers: number;
    final_rank: number | null;
    is_disqualified?: boolean;
  }[];
}

/**
 * Obras del autor en sesión. El backend aún no tiene un endpoint "mis obras",
 * así que se filtra GET /api/works?moderation_status=ALL por pseudónimo.
 */
export async function fetchMyWorks(penName: string | undefined, includeAll = false) {
  const all = await apiRequest<StudioWorkEntry[]>("/api/works?moderation_status=ALL");
  return includeAll ? all : all.filter((entry) => entry.author?.pen_name === penName);
}

export type ChapterPublication = "PUBLISHED" | "SCHEDULED" | "DRAFT";
export type PublishMode = "NOW" | "SCHEDULED" | "DRAFT";

export interface UploadChapterResult {
  status: "published" | "scheduled" | "draft";
  publication: ChapterPublication;
  published_at: string;
  sha256_authorship_seal: string;
  webp_pages_count: number;
  page_sizes: number[];
  word_count: number | null;
  reading_minutes: number | null;
  counts_for_tournament: boolean;
  has_poll: boolean;
  chapter: StudioWorkEntry["chapters"][number];
}

/** HU-14 / HU-15 · W5A: POST /api/works/{work_id}/chapters (multipart; el servidor rechaza PDF con HTTP 400). */
export interface UploadedImage {
  status: "uploaded";
  url: string;
  width: number;
  height: number;
}

/**
 * HU-04: sube avatar o banner (JPG, PNG o WebP; avatar hasta 5 MB, banner hasta 8 MB).
 * El servidor la limpia (sin EXIF), la reescala y la guarda como WebP; borra la anterior.
 * target "mangala" = perfil público de autor (W2P / M9); "account" = perfil de lector (M8).
 */
export function uploadMyMedia(file: File, kind: "avatar" | "banner", target: "mangala" | "account") {
  const form = new FormData();
  form.append("file", file);
  form.append("kind", kind);
  form.append("target", target);
  return apiRequest<UploadedImage>("/api/auth/me/media", { method: "POST", body: form });
}

export function uploadChapter(workId: number, form: FormData) {
  return apiRequest<UploadChapterResult>(`/api/works/${workId}/chapters`, {
    method: "POST",
    body: form,
  });
}

/** HU-03.2 DoD-4: publica ya, reprograma o vuelve a borrador un capítulo que los lectores aún no ven. */
export function updateChapterPublication(workId: number, chapterId: number, mode: PublishMode, scheduledAt?: string) {
  return apiRequest<{ publication: ChapterPublication; chapter: StudioWorkEntry["chapters"][number] }>(
    `/api/works/${workId}/chapters/${chapterId}/publication`,
    { method: "PUT", body: JSON.stringify({ mode, scheduled_at: scheduledAt ?? null }) },
  );
}

/** Borra un borrador o un capítulo programado (con sus páginas y su encuesta). Uno publicado no se puede borrar. */
export function deleteUnreleasedChapter(workId: number, chapterId: number) {
  return apiRequest<{ status: "deleted"; chapter_number: number }>(`/api/works/${workId}/chapters/${chapterId}`, { method: "DELETE" });
}

/** W4 · HU-12/13: sube o cambia la portada (JPG/PNG/WebP, máx. 8 MB; se guarda como WebP de 1200 px). */
export function uploadWorkCover(workId: number, file: File) {
  const form = new FormData();
  form.append("file", file, file.name);
  return apiRequest<{ status: string; cover_url: string; width: number; height: number }>(
    `/api/works/${workId}/cover`,
    { method: "POST", body: form },
  );
}

/** W5B · HU-16: ilustración para una novela ligera; `markdown` se pega en el texto del capítulo. */
export function uploadNovelIllustration(workId: number, file: File) {
  const form = new FormData();
  form.append("file", file, file.name);
  return apiRequest<{ url: string; width: number; height: number; markdown: string }>(
    `/api/works/${workId}/illustrations`,
    { method: "POST", body: form },
  );
}

/** W5 · HU-20: comentario de un lector en una página (lo devuelve el panel del autor). */
export interface ReaderPageComment {
  id: number;
  page_number: number;
  text: string;
  has_spoilers: boolean;
  likes_count: number;
  created_at: string;
  author: { username: string | null; avatar_url: string | null };
  is_mine: boolean;
  can_delete: boolean;
  chapter_id: number;
  chapter_number: number;
  chapter_title: string;
}

/** W5 · HU-20: comentarios recientes de los lectores en la obra del autor (para reportarlos con POST /api/reports). */
export function fetchAuthorWorkComments(workId: number, limit = 50, offset = 0) {
  return apiRequest<{ work_id: number; comments: ReaderPageComment[] }>(
    `/api/works/${workId}/comments?limit=${limit}&offset=${offset}`,
  );
}

// ---------------------------------------------------------------------------
// Analítica y co-autoría (reader_router.py / works_router.py) — W3 y W7
// ---------------------------------------------------------------------------

export interface RetentionPage {
  page_number: number;
  retention_pct: number;
  drop_alert_note?: string | null;
  has_double_spread_warning?: boolean;
}

/** HU-24 / HU-25 · W3: GET /api/reader/retention/{work_id} (último capítulo, página por página). */
export interface RetentionResponse {
  work_id: number;
  chapter_id?: number;
  chapter_number?: number;
  /** Lectores con telemetría en el capítulo. */
  readers_count?: number;
  min_readers_for_telemetry?: number;
  /** "telemetry" = calculado con lectores reales; "stored" = datos guardados (pocos lectores aún). */
  source?: "telemetry" | "stored";
  pages_funnel: RetentionPage[];
}

export function fetchRetention(workId: number) {
  return apiRequest<RetentionResponse>(`/api/reader/retention/${workId}`);
}

export interface CollabPayload {
  /** Pseudónimo del co-autor: crea o actualiza el Smart Split. Vacío = no tocar el contrato. */
  partner_pen_name?: string | null;
  primary_share_pct: number;
  collaborator_share_pct: number;
  hiatus_active: boolean;
  hiatus_return_note: string | null;
  /** true termina el contrato Smart Split vigente. */
  end_contract?: boolean;
}

/** HU-26 · W7: PUT /api/works/{work_id}/collab (Smart Split + Pausa Ética). */
export function saveCollab(workId: number, payload: CollabPayload) {
  return apiRequest<{ status: string; smart_split_contract: unknown | null }>(
    `/api/works/${workId}/collab`,
    { method: "PUT", body: JSON.stringify(payload) },
  );
}

// ---------------------------------------------------------------------------
// Glosario sin spoilers (W7 · HU-26)
// ---------------------------------------------------------------------------

export interface GlossaryTerm {
  id: number;
  term: string;
  definition: string;
  min_chapter_number: number;
}

export interface GlossaryPayload {
  term: string;
  definition: string;
  min_chapter_number: number;
}

export function createGlossaryTerm(workId: number, payload: GlossaryPayload) {
  return apiRequest<{ status: string; term: GlossaryTerm }>(`/api/works/${workId}/glossary`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateGlossaryTerm(workId: number, termId: number, payload: GlossaryPayload) {
  return apiRequest<{ status: string; term: GlossaryTerm }>(`/api/works/${workId}/glossary/${termId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function deleteGlossaryTerm(workId: number, termId: number) {
  return apiRequest<{ status: string; term_id: number }>(`/api/works/${workId}/glossary/${termId}`, {
    method: "DELETE",
  });
}

// ---------------------------------------------------------------------------
// Torneo: inscripción de la obra (W4 · HU-21)
// ---------------------------------------------------------------------------

export interface EnrollmentOption {
  id: number;
  name: string;
  league: string;
  format: string;
  status: "ACTIVE" | "SCHEDULED" | string;
  starts_at: string;
  ends_at: string;
  genre_freeze_at: string;
  enrolled: boolean;
  is_disqualified: boolean;
  can_enroll: boolean;
  /** Por qué no se puede inscribir (null si se puede o ya está inscrita). */
  reason: string | null;
}

export function fetchEnrollmentOptions(workId: number) {
  return apiRequest<{ work_id: number; moderation_status: string; tournaments: EnrollmentOption[] }>(
    `/api/works/${workId}/tournaments`,
  );
}

export function enrollWork(workId: number, tournamentId: number) {
  return apiRequest<{ status: string }>(`/api/works/${workId}/enroll`, {
    method: "POST",
    body: JSON.stringify({ tournament_id: tournamentId }),
  });
}

// ---------------------------------------------------------------------------
// Reseñas de la obra y reportes (W3 · HU-24, W5 · HU-20)
// ---------------------------------------------------------------------------

export interface WorkReview {
  id: number;
  stars: number;
  review_text: string;
  has_spoilers: boolean;
  likes_count: number;
  created_at: string;
  author_username: string | null;
  reviewer_country: string | null;
  is_featured: boolean;
}

export interface RatingSummary {
  average?: number | null;
  count?: number;
  [key: string]: unknown;
}

export function fetchWorkReviews(workId: number, limit = 30) {
  return apiRequest<{ rating: RatingSummary; reviews: WorkReview[] }>(
    `/api/works/${workId}/reviews?limit=${limit}`,
  );
}

/** Destaca (máx. 3) o quita el destacado de una reseña. */
export function featureReview(workId: number, reviewId: number, featured: boolean) {
  return apiRequest<{ status: string }>(`/api/works/${workId}/reviews/${reviewId}/feature`, {
    method: "PUT",
    body: JSON.stringify({ featured }),
  });
}

export type ReportReason = "SPOILER_SIN_MARCAR" | "ACOSO" | "PLAGIO" | "CONTENIDO_PROHIBIDO" | "OTRO";

export function reportContent(
  targetType: "REVIEW" | "PAGE_COMMENT" | "WORK" | "CURATED_LIST",
  targetId: number,
  reason: ReportReason,
  details = "",
) {
  return apiRequest<{ status: string }>("/api/reports", {
    method: "POST",
    body: JSON.stringify({ target_type: targetType, target_id: targetId, reason, details }),
  });
}
