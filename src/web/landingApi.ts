/**
 * Datos públicos de la landing W1 (HU-10): /api/public/* del backend (sin sesión).
 */
import { apiRequest } from "../api/client";

export interface PublicAuthor {
  pen_name: string | null;
  display_name: string | null;
  country_code: string | null;
}

export interface PublicWorkCard {
  id: number;
  title: string;
  slug: string;
  cover_url: string | null;
  format: "MANGA_COMIC" | "WEBTOON_VERTICAL" | "NOVELA_LIGERA" | "ONE_SHOT" | string;
  age_rating: "ATP" | "PLUS_13" | "PLUS_16" | string;
  is_plus16: boolean;
  author: PublicAuthor;
}

export interface TopRow {
  rank: number;
  work: PublicWorkCard;
  final_score: number;
  verified_votes: number;
  verified_readers: number;
  rating_avg: number | null;
  retention_rate: number;
}

export interface LeagueTop {
  tournament_id: number;
  name: string;
  league: "NOVATOS" | "SERIALIZADOS" | "ABIERTA" | string;
  format: string;
  ends_at: string;
  prize_description: string;
  total_works: number;
  top: TopRow[];
}

export interface TournamentTop {
  server_time: string;
  phase: { code: string; label: string };
  leagues: LeagueTop[];
}

export interface PublicPresale {
  id: number;
  work: PublicWorkCard;
  edition_title: string;
  reserved_copies: number;
  goal_copies: number;
  progress_pct: number;
  unit_price_usd: number;
  escrow_status: "COLLECTING_IN_ESCROW" | "IN_PRINTING" | string;
  closes_at: string | null;
}

export interface WorkPreview {
  work: PublicWorkCard & { synopsis: string; publication_status: string };
  age_gate: boolean;
  chapter: { id: number; number: number; title: string } | null;
  pages: { number: number; url: string; width: number; height: number }[];
  paragraphs: string[];
  app_deep_link: string;
  download_url: string;
}

/** HU-01.2: Top 5 por liga del Torneo Mensual (con hora del servidor para la cuenta regresiva). */
export function fetchTournamentTop() {
  return apiRequest<TournamentTop>("/api/public/tournament/top?limit=5");
}

/** HU-01.2 / HU-07: preventas físicas abiertas en Balam Escrow. */
export function fetchPublicPresales() {
  return apiRequest<{ server_time: string; presales: PublicPresale[]; hnl_rate?: number }>("/api/public/presales");
}

/** HU-01.2 DoD-3: primeras páginas o párrafos gratis de una obra. */
export function fetchWorkPreview(workId: number) {
  return apiRequest<WorkPreview>(`/api/public/works/${workId}/preview`);
}

/** El backend envía fechas UTC sin zona horaria: se marcan como UTC antes de convertirlas. */
export function parseUtc(iso: string | null | undefined): number {
  if (!iso) return NaN;
  return new Date(/(?:[zZ]|[+-]\d\d:?\d\d)$/.test(iso) ? iso : `${iso}Z`).getTime();
}
