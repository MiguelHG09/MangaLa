/**
 * Cliente HTTP de la App Móvil MangaLa.
 *
 * Todas las peticiones van al Worker de Cloudflare (https://mangala.miguelhg09.workers.dev),
 * que las reenvía al backend del Raspberry Pi por el túnel privado: una URL fija que funciona
 * desde cualquier red (universidad, datos móviles, casa).
 *
 * Para probar contra tu backend local, crea mobile/.env con:
 *   EXPO_PUBLIC_API_URL=http://<IP-de-tu-laptop>:8090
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
  ReviewsResponse,
  TournamentResponse,
  WorkDetail,
} from "./types";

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

export function getWorkReviews(workId: number, limit = 30) {
  return apiRequest<ReviewsResponse>(`/api/works/${workId}/reviews?limit=${limit}`);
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

export function castVerifiedVote(payload: {
  work_id: number;
  chapter_id: number;
  stars: number;
  review_text: string;
  has_spoilers: boolean;
  tip_tokens: number;
}) {
  return apiRequest<{ status: string; work_verified_votes: number; new_token_balance: number }>(
    "/api/reader/vote",
    { method: "POST", body: payload },
  );
}

// ---------------------------------------------------------------------------
// Tokens (payments_router.py) — M4, M10, M11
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
