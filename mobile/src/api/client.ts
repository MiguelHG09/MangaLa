/**
 * Cliente HTTP de la App Móvil MangaLa.
 *
 * Todas las peticiones van al Worker de Cloudflare (https://mangala.miguelhg09.workers.dev),
 * que las reenvía al backend del Raspberry Pi por el túnel privado: una URL fija que funciona
 * desde cualquier red (universidad, datos móviles, casa).
 *
 * Para probar contra tu backend local (solo escucha en 127.0.0.1): con Android por USB,
 *   adb reverse tcp:8090 tcp:8090   y en mobile/.env:   EXPO_PUBLIC_API_URL=http://localhost:8090
 */
import type {
  ChapterContent,
  CatalogEntry,
  AuthOptions,
  CheckoutRequest,
  CheckoutResponse,
  RegisterRequest,
  RegisterResponse,
  Subscription,
  WalletResponse,
  ContinueReadingItem,
  LoginResponse,
  MeResponse,
  PageComment,
  PageCommentsResponse,
  ReviewsResponse,
  TournamentResponse,
  ChapterPage,
  ChapterPoll,
  MangalaPublicProfile,
  WorkDetail,
  ReportReasonsResponse,
  ReportRequest,
  ReportResponse,
  UpdateMeRequest,
  UploadedImage,
  User,
} from "./types";
import { deviceFingerprint } from "./device";

export const API_BASE_URL = (
  process.env.EXPO_PUBLIC_API_URL || "https://mangala.miguelhg09.workers.dev"
).replace(/\/+$/, "");

/** Error de la API con el código HTTP (0 = sin conexión con el servidor). */
export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type TokenGetter = () => string | null;
let getToken: TokenGetter = () => null;
let onUnauthorized: () => void = () => {};

/** Lo llama SessionProvider para que el cliente use el JWT y cierre sesión si el servidor lo rechaza. */
export function configureApiAuth(options: { getToken: TokenGetter; onUnauthorized: () => void }) {
  getToken = options.getToken;
  onUnauthorized = options.onUnauthorized;
}

/** Convierte rutas relativas del backend (/media/...) en URL completas para <Image>. */
export function mediaUrl(path?: string | null): string | undefined {
  if (!path) return undefined;
  return /^https?:\/\//.test(path) ? path : `${API_BASE_URL}${path.startsWith("/") ? "" : "/"}${path}`;
}

function readErrorDetail(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  // FastAPI devuelve una lista de errores de validación (HTTP 422).
  if (Array.isArray(detail)) {
    const messages = detail.map((item) => (item as { msg?: string })?.msg).filter(Boolean);
    if (messages.length) return messages.join(" · ");
  }
  if (status === 503) return "El servidor de MangaLa no está disponible en este momento. Inténtalo en unos minutos.";
  return `Error del servidor (HTTP ${status}).`;
}

export async function apiRequest<T>(
  path: string,
  options: { method?: string; body?: unknown; auth?: boolean } = {},
): Promise<T> {
  const { method = "GET", body, auth = true } = options;
  const token = auth ? getToken() : null;
  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError("No pudimos conectar con el servidor de MangaLa. Revisa tu conexión e inténtalo de nuevo.", 0);
  }

  if (!response.ok) {
    const errorBody = await response.json().catch(() => null);
    // Sesión vencida o inválida: cerrar sesión para volver al login (M1).
    if (response.status === 401 && token) onUnauthorized();
    throw new ApiError(readErrorDetail(errorBody, response.status), response.status);
  }
  return (await response.json()) as T;
}

// ---------------------------------------------------------------------------
// Autenticación (auth_router.py) — HU-01, HU-02, HU-03
// ---------------------------------------------------------------------------

export function login(identifier: string, password: string) {
  return apiRequest<LoginResponse>("/api/auth/login", {
    method: "POST",
    body: { identifier: identifier.trim(), password },
    auth: false,
  });
}

export function getMe() {
  return apiRequest<MeResponse>("/api/auth/me");
}

/** HU-03: cambia la contraseña con sesión; cierra las demás sesiones y devuelve un token nuevo. */
export function changeMyPassword(currentPassword: string, newPassword: string) {
  return apiRequest<{ status: string; access_token: string; user: User }>("/api/auth/me/password", {
    method: "POST",
    body: { current_password: currentPassword, new_password: newPassword },
  });
}

/** HU-03: pide un código de 6 dígitos. La respuesta es la misma exista o no la cuenta. */
export function requestPasswordReset(identifier: string) {
  return apiRequest<{ status: string; detail: string; ttl_minutes: number }>("/api/auth/password/forgot", {
    method: "POST",
    body: { identifier: identifier.trim() },
    auth: false,
  });
}

/** HU-03: restablece la contraseña con el código; después hay que iniciar sesión. */
export function resetPasswordWithCode(identifier: string, code: string, newPassword: string) {
  return apiRequest<{ status: string; detail: string }>("/api/auth/password/reset", {
    method: "POST",
    body: { identifier: identifier.trim(), code: code.trim(), new_password: newPassword },
    auth: false,
  });
}

/** HU-01: países, #Tags activos y reglas del formulario de registro (público). */
export function getAuthOptions() {
  return apiRequest<AuthOptions>("/api/auth/options", { auth: false });
}

/** HU-01 / HU-02: registro nativo. La edad (+16) la calcula el servidor; la fecha no se puede cambiar después. */
export function register(payload: RegisterRequest) {
  return apiRequest<RegisterResponse>("/api/auth/register", { method: "POST", body: payload, auth: false });
}

// ---------------------------------------------------------------------------
// Catálogo y lector (works_router.py) — M2, M4, M5A/M5B, M7
// ---------------------------------------------------------------------------

export function listWorks(params: { format?: string; tag?: string; hiddenGemsOnly?: boolean } = {}) {
  const query = new URLSearchParams({ moderation_status: "PUBLISHED" });
  if (params.format) query.set("format", params.format);
  if (params.tag) query.set("tag", params.tag);
  if (params.hiddenGemsOnly) query.set("hidden_gems_only", "true");
  return apiRequest<CatalogEntry[]>(`/api/works?${query.toString()}`);
}

export function getWork(workId: number) {
  return apiRequest<WorkDetail>(`/api/works/${workId}`);
}

export function getChapter(workId: number, chapterId: number) {
  return apiRequest<ChapterContent>(`/api/works/${workId}/chapters/${chapterId}`);
}

/** M9 · HU-02.2: perfil público del autor (obras publicadas, tienda y cifras). Con sesión aplica el candado +16. */
export function getMangalaProfile(profileId: number) {
  return apiRequest<MangalaPublicProfile>(`/api/public/mangalas/${profileId}`);
}

export function getWorkReviews(workId: number, limit = 30) {
  return apiRequest<ReviewsResponse>(`/api/works/${workId}/reviews?limit=${limit}`);
}

/** HU-03.2: responde la mini-encuesta del capítulo (una vez) y devuelve los resultados. */
export function voteChapterPoll(workId: number, chapterId: number, optionIndex: number) {
  return apiRequest<ChapterPoll>(`/api/works/${workId}/chapters/${chapterId}/poll/vote`, { method: "POST", body: { option_index: optionIndex } });
}

/** HU-03.2: la versión de la página más chica que cubre el ancho pedido (en píxeles reales); si no hay, la original. */
export function pageImageUrl(page: ChapterPage, widthPx: number): string | undefined {
  const sizes = Object.keys(page.image_variants ?? {})
    .map(Number)
    .filter((w) => Number.isFinite(w))
    .sort((a, b) => a - b);
  const pick = sizes.find((w) => w >= widthPx);
  return mediaUrl(pick ? page.image_variants![String(pick)] : page.image_url);
}

/** M5A · HU-20: comentarios del capítulo (o de una página) y cuántos hay por página. */
export function getPageComments(workId: number, chapterId: number, pageNumber?: number) {
  const page = pageNumber ? `?page_number=${pageNumber}` : "";
  return apiRequest<PageCommentsResponse>(`/api/works/${workId}/chapters/${chapterId}/comments${page}`);
}

/** M5A · HU-20: comenta una página (1–500 caracteres; en novela ligera, page_number = pantalla o párrafo). */
export function postPageComment(
  workId: number,
  chapterId: number,
  comment: { page_number: number; text: string; has_spoilers: boolean },
) {
  return apiRequest<{ status: string; comment: PageComment }>(
    `/api/works/${workId}/chapters/${chapterId}/comments`,
    { method: "POST", body: comment },
  );
}

/** M5A · HU-20: borra un comentario propio. */
export function deletePageComment(workId: number, chapterId: number, commentId: number) {
  return apiRequest<{ status: string; comment_id: number }>(
    `/api/works/${workId}/chapters/${chapterId}/comments/${commentId}`,
    { method: "DELETE" },
  );
}

// ---------------------------------------------------------------------------
// Lector, telemetría y torneo (reader_router.py) — M2, M3, M5A, M6
// ---------------------------------------------------------------------------

export function getContinueReading(limit = 10) {
  return apiRequest<ContinueReadingItem[]>(`/api/reader/continue?limit=${limit}`);
}

export function getTournament(params: { league?: string; format?: string } = {}) {
  const query = new URLSearchParams();
  if (params.league) query.set("league", params.league);
  if (params.format) query.set("format", params.format);
  const qs = query.toString();
  return apiRequest<TournamentResponse>(`/api/reader/tournament${qs ? `?${qs}` : ""}`);
}

/** Proof-of-Read: el voto exige >= 75 % recorrido y >= 45 s activos. */
export function sendReadingTelemetry(payload: {
  chapter_id: number;
  last_page_read: number;
  max_page_reached: number;
  total_pages: number;
  scroll_pct: number;
  active_seconds: number;
}) {
  return apiRequest<{ proof_of_read_ok: boolean }>("/api/reader/telemetry", { method: "POST", body: payload });
}

/**
 * M6 · HU-23: voto verificado. Manda la huella del dispositivo (1 voto por obra al mes por teléfono).
 * status "vote_quarantined": el voto quedó en revisión antifraude y cuenta cuando SA3 lo acepte; `detail` lo explica.
 */
export async function castVerifiedVote(payload: {
  work_id: number;
  chapter_id: number;
  stars: number;
  review_text: string;
  has_spoilers: boolean;
  tip_tokens: number;
}) {
  const device_fingerprint = await deviceFingerprint();
  return apiRequest<{
    status: "vote_recorded" | "vote_quarantined";
    detail: string;
    work_verified_votes: number;
    new_token_balance: number;
    monthly_votes_remaining: number;
    tournament_id: number | null;
  }>("/api/reader/vote", { method: "POST", body: { ...payload, device_fingerprint } });
}

// ---------------------------------------------------------------------------
// Plumas (payments_router.py) — M4, M10, M11
// ---------------------------------------------------------------------------

export function unlockChapter(chapterId: number) {
  return apiRequest<{ status: string; new_token_balance?: number; token_balance?: number }>(
    `/api/payments/chapters/${chapterId}/unlock`,
    { method: "POST" },
  );
}

/** M10 (HU-05, HU-11): saldo, paquetes, planes, preventas abiertas, movimientos y recibos. */
export function getWallet() {
  return apiRequest<WalletResponse>("/api/payments/wallet");
}

/** M10 / M4: compra. Solo se envía QUÉ se compra; el precio lo calcula el servidor (pago simulado). */
export function checkout(payload: CheckoutRequest) {
  return apiRequest<CheckoutResponse>("/api/payments/checkout", { method: "POST", body: payload });
}

/** M10 (HU-11): cancela la renovación; los beneficios siguen hasta el fin del periodo pagado. */
export function cancelSubscription(subscriptionId: number) {
  return apiRequest<{ status: string; subscription: Subscription; benefits_until: string }>(
    `/api/payments/subscriptions/${subscriptionId}/cancel`,
    { method: "POST" },
  );
}

// ---------------------------------------------------------------------------
// Cuenta del lector (auth_router.py) — M8 y ajustes del lector M5A/M5B (HU-22)
// ---------------------------------------------------------------------------

/**
 * Guarda cambios de la cuenta: nombre, bio y preferencias del lector (tema OLED/Sepia/Papel,
 * tamaño de letra 14–24, tipografía SANS/SERIF, interlineado 1.2–2.0). Envía solo lo que cambia.
 * Errores 400 traen el motivo en español (ApiError.message).
 */
export function updateMe(changes: UpdateMeRequest) {
  return apiRequest<{ status: string; user: User }>("/api/auth/me", { method: "PATCH", body: changes });
}

/**
 * Sube el avatar o el banner del lector (M8). `uri` es la imagen elegida con expo-image-picker.
 * El servidor acepta JPG, PNG o WebP (avatar hasta 5 MB, banner hasta 8 MB), borra los metadatos
 * (GPS, modelo del teléfono), la guarda como WebP y reemplaza la anterior.
 */
export async function uploadMyImage(uri: string, kind: "avatar" | "banner", mimeType = "image/jpeg") {
  const form = new FormData();
  const extension = mimeType === "image/png" ? "png" : mimeType === "image/webp" ? "webp" : "jpg";
  // En React Native un archivo se adjunta como { uri, name, type }.
  form.append("file", { uri, name: `${kind}.${extension}`, type: mimeType } as unknown as Blob);
  form.append("kind", kind);
  form.append("target", "account");
  const token = getToken();
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/auth/me/media`, {
      method: "POST",
      headers: { Accept: "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: form,
    });
  } catch {
    throw new ApiError("No pudimos conectar con el servidor de MangaLa. Revisa tu conexión e inténtalo de nuevo.", 0);
  }
  if (!response.ok) {
    const errorBody = await response.json().catch(() => null);
    if (response.status === 401 && token) onUnauthorized();
    throw new ApiError(readErrorDetail(errorBody, response.status), response.status);
  }
  return (await response.json()) as UploadedImage;
}

// ---------------------------------------------------------------------------
// Reportes de contenido (reports_router.py) — M7 y M5A → cola de moderación SA2
// ---------------------------------------------------------------------------

/** Motivos y tipos de contenido con su texto en español, para armar el menú "Reportar" (público). */
export function getReportReasons() {
  return apiRequest<ReportReasonsResponse>("/api/reports/reasons", { auth: false });
}

/**
 * Reporta una reseña, un comentario en página, una obra o una lista curada.
 * Errores esperados (ApiError.status): 400 propio contenido o datos inválidos · 404 ya no existe
 * · 409 ya lo reportaste y sigue en revisión · 429 demasiados reportes hoy.
 */
export function reportContent(report: ReportRequest) {
  return apiRequest<ReportResponse>("/api/reports", { method: "POST", body: report });
}
