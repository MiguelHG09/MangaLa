/**
 * Cliente API Oficial para la App Móvil Lector (React Native / Expo).
 * Conecta con el Backend FastAPI + PostgreSQL 16 (33 Tablas en 3FN) del Raspberry Pi
 * a través del Worker de Cloudflare (Workers VPC): una URL fija que funciona desde
 * cualquier red (universidad, datos móviles, casa).
 *
 * Para probar contra tu backend local, crea mobile/.env con:
 *   EXPO_PUBLIC_API_URL=http://<IP-de-tu-laptop>:8090
 */
export const API_BASE_URL =
  process.env.EXPO_PUBLIC_API_URL || "https://mangala.miguelhg09.workers.dev";

export interface MobileWorkItem {
  id: number;
  title: string;
  slug: string;
  authorPenName: string;
  country: string;
  format: "MANGA_COMIC" | "WEBTOON_VERTICAL" | "NOVELA_LIGERA";
  readingDir: "RTL" | "LTR";
  ageRating: "ATP" | "PLUS_13" | "PLUS_16";
  categoryName: string;
  tags: string[];
  synopsis: string;
  verifiedVotes: number;
  verifiedReaders: number;
  presaleReserved: number;
  presaleGoal: number;
}

export async function loginMobileReader(identifier: string, password: string) {
  const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ identifier, password }),
  });
  if (!response.ok) {
    throw new Error("Credenciales inválidas");
  }
  return response.json();
}

export async function fetchPublishedWorks(): Promise<MobileWorkItem[] | null> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/api/works?moderation_status=PUBLISHED`,
    );
    if (!response.ok) return null;
    const raw = await response.json();
    return raw.map((item: Record<string, Record<string, unknown>>) => ({
      id: Number(item.work.id),
      title: String(item.work.title),
      slug: String(item.work.slug),
      authorPenName: String(item.author?.pen_name || "@prueba_hn"),
      country: "HN",
      format: (item.work.format || "MANGA_COMIC") as MobileWorkItem["format"],
      readingDir: (item.work.reading_dir || "RTL") as "RTL" | "LTR",
      ageRating: (item.work.age_rating || "PLUS_16") as MobileWorkItem["ageRating"],
      categoryName: String(
        item.category?.name || "Fantasía Mesoamericana / Acción",
      ),
      tags: Array.isArray(item.tags) ? (item.tags as string[]) : [],
      synopsis: String(item.work.synopsis || ""),
      verifiedVotes: Number(item.work.verified_votes_count || 0),
      verifiedReaders: Number(item.work.verified_readers_count || 0),
      presaleReserved: Number(item.presale_campaign?.reserved_copies || 86),
      presaleGoal: Number(item.presale_campaign?.goal_copies || 100),
    }));
  } catch {
    return null;
  }
}

export async function sendProofOfReadTelemetry(
  chapterId: number,
  scrollPct: number,
  activeSeconds: number,
  token?: string,
) {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_BASE_URL}/api/reader/telemetry`, {
    method: "POST",
    headers,
    body: JSON.stringify({
      chapter_id: chapterId,
      last_page_read: 18,
      max_page_reached: 18,
      total_pages: 18,
      scroll_pct: scrollPct,
      active_seconds: activeSeconds,
    }),
  });
  return res.json();
}
