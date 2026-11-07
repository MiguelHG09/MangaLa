/**
 * Cliente HTTP oficial de MangaLa (Frontend React -> Backend FastAPI en Raspberry Pi / Local)
 */
export const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://localhost:8000";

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
