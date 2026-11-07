/**
 * Cliente HTTP oficial de MangaLa
 * Conecta el Mangala Web Studio (Cloudflare Workers) y la App Móvil (React Native Expo)
 * con el Backend FastAPI + PostgreSQL 16 alojado en el Raspberry Pi 8GB.
 */
const DEFAULT_RPI_TUNNEL_URL = "https://minolta-casinos-could-activated.trycloudflare.com";

export const API_BASE_URL =
  import.meta.env.VITE_API_URL ||
  (typeof window !== "undefined" && window.location.hostname === "localhost"
    ? "http://localhost:8090"
    : DEFAULT_RPI_TUNNEL_URL);

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = localStorage.getItem("mangala_jwt");
  const headers: Record<string, string> = {
    ...(options.body instanceof FormData
      ? {}
      : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers as Record<string, string>),
  };

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new Error(errorBody.detail || `Error HTTP ${response.status}`);
  }

  return response.json() as Promise<T>;
}
