/**
 * Cliente HTTP oficial de MangaLa
 * Conecta el Mangala Web Studio (Cloudflare Workers) y la App Móvil (React Native Expo)
 * con el Backend FastAPI + PostgreSQL 16 alojado en el Raspberry Pi 8GB.
 */
const DEFAULT_RPI_TUNNEL_URL = "https://minolta-casinos-could-activated.trycloudflare.com";
const SESSION_TOKEN_KEY = "mangala_jwt";

export const API_BASE_URL =
  import.meta.env.VITE_API_URL ||
  import.meta.env.VITE_API_BASE_URL ||
  (typeof window !== "undefined" && window.location.hostname === "localhost"
    ? "http://localhost:8090"
    : DEFAULT_RPI_TUNNEL_URL);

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
// Catálogo editorial (works_router.py)
// ---------------------------------------------------------------------------

export type WorkFormat = "MANGA_COMIC" | "WEBTOON_VERTICAL" | "NOVELA_LIGERA";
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
