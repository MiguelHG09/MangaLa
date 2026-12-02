/**
 * Acceso a /api/admin/* para la Consola SuperAdmin (SA1–SA5).
 * Todas las llamadas pasan por apiRequest, que adjunta el JWT guardado al iniciar sesión (HU-03).
 * Aquí también se traducen las respuestas del backend a las filas que pintan las tablas.
 */
import { ApiError, apiRequest } from "../api/client";

export interface AdminWorkRow {
  id: number;
  title: string;
  slug: string;
  authorPenName: string;
  authorName: string;
  country: string;
  format: string;
  ageRating: string;
  categoryName: string;
  tags: string[];
  chaptersCount: number;
  verifiedVotes: number;
  verifiedReaders: number;
  moderationStatus: "PUBLISHED" | "IN_REVIEW" | "DRAFT" | "SUSPENDED" | "REJECTED";
  updatedAt: string;
}

export interface AdminCategoryRow {
  id: number;
  slug: string;
  name: string;
  description: string;
  isActive: boolean;
}

export interface AdminTagRow {
  id: number;
  slug: string;
  displayName: string;
  tagType: "THEME" | "REGION" | "MOOD";
  isActive: boolean;
}

export interface AdminTournamentRow {
  id: number;
  name: string;
  league: "NOVATOS" | "SERIALIZADOS" | "ABIERTA";
  format: string;
  startsAt: string;
  endsAt: string;
  genreFreezeAt: string;
  status: "ACTIVE" | "SCHEDULED" | "CLOSED";
  minVerifiedReaders: number;
  proofMinScrollPct: number;
  proofMinSeconds: number;
  presaleGoalCopies: number;
  prizeDescription: string;
  winnerWorkTitle?: string;
  /** Obra con más votos verificados: candidata a certificar como ganadora. */
  leaderWorkId?: number;
  leaderLabel?: string;
  /** Obras inscritas con su puntaje (SA3: evaluación editorial y descalificación). */
  enrollments: AdminEnrollmentRow[];
  /** HU-36: votos en cuarentena que esperan revisión. */
  quarantinePending: number;
}

export interface AdminEnrollmentRow {
  workId: number;
  title: string;
  penName: string;
  verifiedVotes: number;
  verifiedReaders: number;
  retentionRate: number;
  ratingAvg: number;
  editorialScore: number;
  finalScore: number;
  isDisqualified: boolean;
  isWinner: boolean;
}

export interface AdminUserRow {
  id: number;
  username: string;
  email: string;
  fullName: string;
  countryCode: string;
  role: "SUPERADMIN" | "MANGALA" | "READER";
  status: "ACTIVE" | "SUSPENDED" | "DELETED";
  penName?: string;
  kycStatus?: "VERIFIED" | "PENDING" | "REJECTED" | "N/A";
  tokenBalance: number;
  worksCount: number;
  /** Tu propia cuenta: no puedes suspenderla, borrarla ni cambiarle el rol. */
  isSelf?: boolean;
  /** Tu cuenta u otra SUPERADMIN: el backend rechaza cualquier cambio desde SA5. */
  isProtected?: boolean;
}

export interface AuditLogRow {
  id: number;
  action: string;
  actor: string;
  target: string;
  severity: "INFO" | "WARN" | "CRITICAL";
  details: string;
  timestamp: string;
}

export interface PayoutRow {
  id: number;
  folio: string;
  penName: string;
  authorName: string;
  amountUsd: number;
  amountLocal: number;
  bankName: string;
  status: "PENDING_REVIEW" | "APPROVED" | "PAID" | "REJECTED";
  requestedAt: string;
}

export interface RevenueRow {
  title: string;
  rule: string;
  grossUsd: number;
  platformFeeUsd: number;
  creatorNetUsd: number;
}

export interface DashboardKpis {
  gmvUsd: number;
  netRevenueUsd: number;
  escrowHeldUsd: number;
  activeUsers: number;
  worksInReview: number;
}

export interface EscrowCampaign {
  /** null si el dato viene del modo sin conexión. */
  id: number | null;
  closesAt: string | null;
  title: string;
  reservedCopies: number;
  goalCopies: number;
  unitPriceUsd: number;
  status: string;
  partner: string;
}

export interface TokenPackRow {
  id: number;
  code: string;
  name: string;
  baseTokens: number;
  bonusTokens: number;
  priceUsd: number;
  isActive: boolean;
}

export type PricingValues = Record<string, number>;

/* eslint-disable @typescript-eslint/no-explicit-any */
type Json = any;

const dateFmt = new Intl.DateTimeFormat("es-HN", {
  day: "2-digit",
  month: "short",
  year: "numeric",
});
const dateTimeFmt = new Intl.DateTimeFormat("es-HN", {
  day: "2-digit",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
});

export function formatDate(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? String(iso) : dateFmt.format(d);
}

function formatDateTime(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? String(iso) : dateTimeFmt.format(d);
}

/** "2026-11-01T00:00:00" → "2026-11-01" (para inputs y tablas compactas). */
function isoDay(iso?: string | null): string {
  return iso ? String(iso).slice(0, 10) : "—";
}

/** Mensaje legible para el SuperAdmin a partir de un error de la API. */
export function describeApiError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 401 || error.status === 403) {
      return "Tu sesión de SuperAdmin no es válida o expiró. Cierra sesión y vuelve a entrar.";
    }
    return error.message;
  }
  return "Ocurrió un error inesperado al hablar con el servidor.";
}

// ---------------------------------------------------------------------------
// SA1 — Dashboard
// ---------------------------------------------------------------------------
export interface DashboardSnapshot {
  kpis: DashboardKpis;
  revenue: RevenueRow[];
  payouts: PayoutRow[];
  escrow: EscrowCampaign | null;
  /** Todas las preventas (abiertas primero) para la lista de SA1. */
  campaigns: EscrowCampaign[];
}

function toEscrow(presale: Json): EscrowCampaign {
  return {
    id: presale.id != null ? Number(presale.id) : null,
    closesAt: presale.closes_at ? String(presale.closes_at) : null,
    title: String(presale.edition_title ?? "Preventa física"),
    reservedCopies: Number(presale.reserved_copies ?? 0),
    goalCopies: Number(presale.goal_copies ?? 100),
    unitPriceUsd: Number(presale.unit_price_usd ?? 12),
    status: String(presale.escrow_status ?? "COLLECTING_IN_ESCROW"),
    partner: String(presale.printing_partner ?? "Imprenta aliada"),
  };
}

function splitStream(stream: string): { title: string; rule: string } {
  const open = stream.indexOf(" (");
  if (open === -1 || !stream.endsWith(")")) return { title: stream, rule: "" };
  return { title: stream.slice(0, open), rule: stream.slice(open + 2, -1) };
}

export async function fetchDashboard(): Promise<DashboardSnapshot> {
  const data: Json = await apiRequest("/api/admin/dashboard");
  const k = data?.kpis ?? {};
  const presale = Array.isArray(data?.presale_campaigns) ? data.presale_campaigns[0] : null;
  return {
    kpis: {
      gmvUsd: Number(k.total_gmv_usd ?? 0),
      netRevenueUsd: Number(k.platform_net_revenue_usd ?? 0),
      escrowHeldUsd: Number(k.balam_escrow_held_usd ?? 0),
      activeUsers: Number(k.active_users_count ?? 0),
      worksInReview: Number(k.works_in_review_count ?? 0),
    },
    revenue: (data?.revenue_breakdown ?? []).map((r: Json) => ({
      ...splitStream(String(r.stream ?? "")),
      grossUsd: Number(r.gross_usd ?? 0),
      platformFeeUsd: Number(r.platform_fee_usd ?? 0),
      creatorNetUsd: Number(r.creator_net_usd ?? 0),
    })),
    payouts: (data?.payout_withdrawals ?? []).map((item: Json) => {
      const w = item.withdrawal ?? {};
      const a = item.author ?? {};
      const account = w.bank_account_masked ? ` (${w.bank_account_masked})` : "";
      return {
        id: Number(w.id),
        folio: String(w.withdrawal_folio ?? `#${w.id}`),
        penName: String(a.pen_name ?? "Autor sin perfil"),
        authorName: String(a.display_name ?? ""),
        amountUsd: Number(w.amount_usd ?? 0),
        amountLocal: Number(w.amount_local ?? 0),
        bankName: `${w.bank_name ?? "Banco local"}${account}`,
        status: (w.status ?? "PENDING_REVIEW") as PayoutRow["status"],
        requestedAt: formatDateTime(w.requested_at),
      };
    }),
    escrow: presale ? toEscrow(presale) : null,
    campaigns: Array.isArray(data?.presale_campaigns) ? data.presale_campaigns.map(toEscrow) : [],
  };
}

/**
 * HU-07: cierra una preventa de Balam Escrow. Meta alcanzada → IN_PRINTING; meta no alcanzada al vencer
 * el plazo → REFUNDED (reembolso del 100 % a los compradores). No se puede deshacer.
 */
export function settlePresale(campaignId: number) {
  return apiRequest<{ status: string; orders_affected: number; refunded_usd: number }>(
    `/api/admin/presales/${campaignId}/settle`,
    { method: "POST" },
  );
}

export function reviewPayout(id: number, decision: "PAID" | "REJECTED", note: string) {
  return apiRequest(`/api/admin/payouts/${id}/review`, {
    method: "POST",
    body: JSON.stringify({ decision, review_note: note }),
  });
}

// ---------------------------------------------------------------------------
// SA2 — Catálogo editorial, categorías y #Tags
// ---------------------------------------------------------------------------
export interface CatalogSnapshot {
  works: AdminWorkRow[];
  categories: AdminCategoryRow[];
  tags: AdminTagRow[];
}

export async function fetchCatalog(): Promise<CatalogSnapshot> {
  const data: Json = await apiRequest("/api/admin/catalog");
  return {
    works: (data?.works ?? []).map((item: Json) => ({
      id: Number(item.work.id),
      title: String(item.work.title),
      slug: String(item.work.slug),
      authorPenName: String(item.author?.pen_name ?? "Sin autor"),
      authorName: String(item.author?.display_name ?? ""),
      country: String(item.author_user?.country_code ?? "HN"),
      format: String(item.work.format),
      ageRating: String(item.work.age_rating),
      categoryName: String(item.category?.name ?? "Sin categoría"),
      tags: Array.isArray(item.tags) ? item.tags : [],
      chaptersCount: Array.isArray(item.chapters) ? item.chapters.length : 0,
      verifiedVotes: Number(item.work.verified_votes_count ?? 0),
      verifiedReaders: Number(item.work.verified_readers_count ?? 0),
      moderationStatus: (item.work.moderation_status ?? "DRAFT") as AdminWorkRow["moderationStatus"],
      updatedAt: formatDate(item.work.published_at ?? item.work.created_at),
    })),
    categories: (data?.categories ?? []).map((c: Json) => ({
      id: Number(c.id),
      slug: String(c.slug),
      name: String(c.name),
      description: String(c.description ?? ""),
      isActive: Boolean(c.is_active ?? true),
    })),
    tags: (data?.tags ?? []).map((t: Json) => ({
      id: Number(t.id),
      slug: String(t.slug),
      displayName: String(t.display_name ?? t.slug),
      tagType: (t.tag_type ?? "THEME") as AdminTagRow["tagType"],
      isActive: Boolean(t.is_active ?? true),
    })),
  };
}

export function updateWorkModeration(
  workId: number,
  payload: {
    moderation_status: string;
    title?: string;
    category_id?: number;
    age_rating?: string;
    reason: string;
  },
) {
  return apiRequest(`/api/admin/works/${workId}/moderation`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function createCategory(name: string, description: string) {
  return apiRequest("/api/admin/categories", {
    method: "POST",
    body: JSON.stringify({ name, description }),
  });
}

export function createTag(slug: string, displayName: string, tagType: string) {
  return apiRequest("/api/admin/tags", {
    method: "POST",
    body: JSON.stringify({ slug, display_name: displayName, tag_type: tagType }),
  });
}

export function toggleTag(tagId: number) {
  return apiRequest(`/api/admin/tags/${tagId}`, { method: "DELETE" });
}

// ---------------------------------------------------------------------------
// SA3 — Torneos
// ---------------------------------------------------------------------------
export async function fetchTournaments(): Promise<AdminTournamentRow[]> {
  const data: Json = await apiRequest("/api/admin/tournaments");
  return (Array.isArray(data) ? data : []).map((item: Json) => {
    const t = item.tournament ?? {};
    const enrollments: Json[] = Array.isArray(item.enrollments) ? item.enrollments : [];
    const leader = [...enrollments].sort(
      (a, b) => Number(b.enrollment?.verified_votes ?? 0) - Number(a.enrollment?.verified_votes ?? 0),
    )[0];
    const labelOf = (e: Json) =>
      e?.work ? `${e.work.title}${e.author?.pen_name ? ` (${e.author.pen_name})` : ""}` : undefined;
    const winner = t.winner_work_id
      ? enrollments.find((e) => Number(e.work?.id) === Number(t.winner_work_id))
      : undefined;
    return {
      id: Number(t.id),
      name: String(t.name),
      league: (t.league ?? "ABIERTA") as AdminTournamentRow["league"],
      format: String(t.format ?? "ALL"),
      startsAt: isoDay(t.starts_at),
      endsAt: isoDay(t.ends_at),
      genreFreezeAt: isoDay(t.genre_freeze_at),
      status: (t.status ?? "ACTIVE") as AdminTournamentRow["status"],
      minVerifiedReaders: Number(t.min_verified_readers ?? 30),
      proofMinScrollPct: Number(t.proof_min_scroll_pct ?? 75),
      proofMinSeconds: Number(t.proof_min_seconds ?? 45),
      presaleGoalCopies: Number(t.presale_goal_copies ?? 100),
      prizeDescription: String(t.prize_description ?? ""),
      winnerWorkTitle: t.winner_work_id ? (labelOf(winner) ?? `Obra #${t.winner_work_id}`) : undefined,
      leaderWorkId: leader?.work?.id ? Number(leader.work.id) : undefined,
      leaderLabel: labelOf(leader),
      quarantinePending: Number(item.quarantine_pending ?? 0),
      enrollments: enrollments.map((e) => ({
        workId: Number(e.work?.id ?? e.enrollment?.work_id),
        title: String(e.work?.title ?? `Obra #${e.enrollment?.work_id}`),
        penName: String(e.author?.pen_name ?? ""),
        verifiedVotes: Number(e.enrollment?.verified_votes ?? 0),
        verifiedReaders: Number(e.enrollment?.verified_readers ?? 0),
        retentionRate: Number(e.enrollment?.retention_rate ?? 0),
        ratingAvg: Number(e.enrollment?.rating_avg ?? 0),
        editorialScore: Number(e.enrollment?.editorial_score ?? 0),
        finalScore: Number(e.enrollment?.final_score ?? 0),
        isDisqualified: Boolean(e.enrollment?.is_disqualified),
        isWinner: Boolean(e.enrollment?.is_winner),
      })),
    };
  });
}

export function createTournament(payload: Record<string, unknown>) {
  return apiRequest("/api/admin/tournaments", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** forceEarlyClose: el torneo aún no llega a su fecha de cierre y el SuperAdmin confirmó cerrarlo hoy. */
export function declareWinner(tournamentId: number, winnerWorkId: number, forceEarlyClose = false) {
  return apiRequest(`/api/admin/tournaments/${tournamentId}/declare-winner`, {
    method: "POST",
    body: JSON.stringify({ winner_work_id: winnerWorkId, force_early_close: forceEarlyClose }),
  });
}

/** SA3: evaluación editorial (0–100, el 10 % del puntaje oficial) y descalificación, con motivo. */
export function reviewEnrollment(
  tournamentId: number,
  workId: number,
  payload: { editorial_score?: number; disqualified?: boolean; reason: string },
) {
  return apiRequest(`/api/admin/tournaments/${tournamentId}/enrollments/${workId}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

// ---------------------------------------------------------------------------
// SA4 — Precios y paquetes
// ---------------------------------------------------------------------------
export interface PricingSnapshot {
  values: PricingValues;
  packages: TokenPackRow[];
}

export async function fetchPricing(): Promise<PricingSnapshot> {
  const data: Json = await apiRequest("/api/admin/pricing");
  const values: PricingValues = {};
  for (const cfg of data?.pricing_configs ?? []) {
    values[String(cfg.config_key)] = Number(cfg.numeric_value);
  }
  return {
    values,
    packages: (data?.token_packages ?? []).map((p: Json) => ({
      id: Number(p.id),
      code: String(p.code),
      name: String(p.name),
      baseTokens: Number(p.base_tokens ?? 0),
      bonusTokens: Number(p.bonus_tokens ?? 0),
      priceUsd: Number(p.price_usd ?? 0),
      isActive: Boolean(p.is_active ?? true),
    })),
  };
}

export function savePricing(values: PricingValues) {
  return apiRequest("/api/admin/pricing", {
    method: "PUT",
    body: JSON.stringify({
      items: Object.entries(values).map(([config_key, numeric_value]) => ({
        config_key,
        numeric_value,
      })),
    }),
  });
}

export function saveTokenPackage(pkg: TokenPackRow) {
  return apiRequest(`/api/admin/token-packages/${pkg.id}`, {
    method: "PUT",
    body: JSON.stringify({
      name: pkg.name,
      base_tokens: pkg.baseTokens,
      bonus_tokens: pkg.bonusTokens,
      price_usd: pkg.priceUsd,
      is_active: pkg.isActive,
    }),
  });
}

// ---------------------------------------------------------------------------
// SA5 — Usuarios y bitácora
// ---------------------------------------------------------------------------
export interface UsersSnapshot {
  users: AdminUserRow[];
  auditLogs: AuditLogRow[];
}

export async function fetchUsers(): Promise<UsersSnapshot> {
  const data: Json = await apiRequest("/api/admin/users");
  const handles = new Map<number, string>();
  const users: AdminUserRow[] = (data?.users ?? []).map((item: Json) => {
    const u = item.user ?? {};
    const p = item.mangala_profile;
    handles.set(Number(u.id), `@${u.username}`);
    return {
      id: Number(u.id),
      username: String(u.username),
      email: String(u.email ?? ""),
      fullName: String(u.full_name ?? u.username),
      countryCode: String(u.country_code ?? "HN"),
      role: (u.role ?? "READER") as AdminUserRow["role"],
      status: (u.status ?? "ACTIVE") as AdminUserRow["status"],
      penName: p?.pen_name ? String(p.pen_name) : undefined,
      kycStatus: p ? ((p.verification_status ?? "PENDING") as AdminUserRow["kycStatus"]) : "N/A",
      tokenBalance: Number(u.token_balance ?? 0),
      worksCount: Number(item.works_count ?? 0),
      isSelf: Boolean(item.is_self),
      isProtected: Boolean(item.is_protected ?? (u.role === "SUPERADMIN")),
    };
  });
  const auditLogs: AuditLogRow[] = (data?.security_audit_logs ?? []).map((log: Json) => ({
    id: Number(log.id),
    action: String(log.action),
    actor: log.actor_user_id ? (handles.get(Number(log.actor_user_id)) ?? `#${log.actor_user_id}`) : "Sistema",
    target: log.target_user_id ? (handles.get(Number(log.target_user_id)) ?? `#${log.target_user_id}`) : "—",
    severity: (log.severity ?? "INFO") as AuditLogRow["severity"],
    details: String(log.details ?? ""),
    timestamp: formatDateTime(log.created_at),
  }));
  return { users, auditLogs };
}

export function createUser(payload: Record<string, unknown>) {
  return apiRequest("/api/admin/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateUserStatus(
  userId: number,
  payload: { status: "ACTIVE" | "SUSPENDED"; role?: string; reason: string },
) {
  return apiRequest(`/api/admin/users/${userId}/status`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

/** SA5 (HU-03): contraseña temporal para una cuenta que no puede entrar. Se muestra una sola vez. */
export function resetUserPassword(userId: number) {
  return apiRequest<{ username: string; temporary_password: string; detail: string }>(
    `/api/admin/users/${userId}/reset-password`,
    { method: "POST" },
  );
}

// ---------------------------------------------------------------------------
// SA3 (HU-36): votos en cuarentena
// ---------------------------------------------------------------------------
export interface QuarantinedVote {
  vote_id: number;
  status: "PENDING" | "REJECTED";
  voter: string | null;
  voter_created_at: string | null;
  work_title: string | null;
  chapter_number: number | null;
  stars: number;
  review_text: string;
  ip_address: string | null;
  device_fingerprint: string | null;
  votes_from_same_ip: number;
  created_at: string;
}

export function fetchQuarantine(tournamentId: number) {
  return apiRequest<{ pending: number; votes: QuarantinedVote[] }>(`/api/admin/tournaments/${tournamentId}/quarantine`);
}

export function reviewQuarantinedVote(voteId: number, decision: "ACCEPT" | "REJECT", reason: string) {
  return apiRequest<{ status: string }>(`/api/admin/votes/${voteId}/quarantine`, {
    method: "POST",
    body: JSON.stringify({ decision, reason }),
  });
}

export function deleteUser(userId: number) {
  return apiRequest(`/api/admin/users/${userId}`, { method: "DELETE" });
}

// ---------------------------------------------------------------------------
// SA2 (HU-35) — Cola de reportes de la comunidad
// ---------------------------------------------------------------------------
export interface ContentReportRow {
  id: number;
  targetType: "REVIEW" | "PAGE_COMMENT" | "WORK" | "CURATED_LIST";
  targetLabel: string;
  targetId: number;
  reason: string;
  reasonLabel: string;
  details: string;
  status: "OPEN" | "RESOLVED_HIDDEN" | "RESOLVED_KEPT";
  reporter: string;
  createdAt: string;
  resolvedBy: string | null;
  resolutionNote: string | null;
  /** Reportes abiertos sobre el mismo contenido (se cierran juntos). */
  sameTargetOpen: number;
  target: {
    exists: boolean;
    text: string;
    author: string | null;
    workTitle: string | null;
    context: string | null;
    hasSpoilers: boolean;
    isHidden: boolean;
  };
}

export interface ReportsSnapshot {
  reports: ContentReportRow[];
  openCount: number;
}

export async function fetchReports(status: "OPEN" | "RESOLVED" | "ALL" = "OPEN"): Promise<ReportsSnapshot> {
  const data: Json = await apiRequest(`/api/admin/reports?status=${status}`);
  return {
    openCount: Number(data?.open_count ?? 0),
    reports: (data?.reports ?? []).map((item: Json) => {
      const r = item.report ?? {};
      const t = item.target ?? {};
      return {
        id: Number(r.id),
        targetType: r.target_type,
        targetLabel: String(item.target_label ?? r.target_type),
        targetId: Number(r.target_id),
        reason: String(r.reason),
        reasonLabel: String(item.reason_label ?? r.reason),
        details: String(r.details ?? ""),
        status: r.status,
        reporter: String(item.reporter ?? "Cuenta eliminada"),
        createdAt: formatDateTime(r.created_at),
        resolvedBy: item.resolved_by ?? null,
        resolutionNote: r.resolution_note ?? null,
        sameTargetOpen: Number(item.open_reports_same_target ?? 0),
        target: {
          exists: Boolean(t.exists),
          text: String(t.text ?? ""),
          author: t.author ?? null,
          workTitle: t.work_title ?? null,
          context: t.context ?? null,
          hasSpoilers: Boolean(t.has_spoilers),
          isHidden: Boolean(t.is_hidden),
        },
      } as ContentReportRow;
    }),
  };
}

export function resolveReport(reportId: number, decision: "HIDE" | "KEEP", note: string) {
  return apiRequest(`/api/admin/reports/${reportId}/resolve`, {
    method: "POST",
    body: JSON.stringify({ decision, note }),
  });
}

// ---------------------------------------------------------------------------
// SA5 (HU-38) — Cola de verificación KYC
// ---------------------------------------------------------------------------
export interface KycRow {
  userId: number;
  username: string;
  email: string;
  userStatus: string;
  countryCode: string;
  penName: string;
  displayName: string;
  creatorRole: string;
  status: "PENDING" | "VERIFIED" | "REJECTED";
  note: string | null;
  reviewedBy: string | null;
  reviewedAt: string;
  activatedAt: string;
  worksCount: number;
  canVerify: boolean;
  checklist: {
    phoneVerified: boolean;
    phoneMasked: string | null;
    bankRegistered: boolean;
    bankLabel: string;
    swornOriginality: boolean;
    missing: string[];
  };
}

export async function fetchKycQueue(status: "PENDING" | "VERIFIED" | "REJECTED" | "ALL" = "PENDING"): Promise<KycRow[]> {
  const data: Json = await apiRequest(`/api/admin/kyc?status=${status}`);
  return (data?.profiles ?? []).map((p: Json) => {
    const c = p.checklist ?? {};
    return {
      userId: Number(p.user_id),
      username: String(p.username ?? ""),
      email: String(p.email ?? ""),
      userStatus: String(p.user_status ?? ""),
      countryCode: String(p.country_code ?? ""),
      penName: String(p.pen_name ?? ""),
      displayName: String(p.display_name ?? ""),
      creatorRole: String(p.creator_role ?? ""),
      status: p.verification_status,
      note: p.kyc_review_note ?? null,
      reviewedBy: p.reviewed_by ?? null,
      reviewedAt: formatDateTime(p.reviewed_at),
      activatedAt: formatDate(p.activated_at),
      worksCount: Number(p.works_count ?? 0),
      canVerify: Boolean(p.can_verify),
      checklist: {
        phoneVerified: Boolean(c.phone_verified),
        phoneMasked: c.phone_masked ?? null,
        bankRegistered: Boolean(c.bank_registered),
        bankLabel: `${c.bank_name ?? ""} ${c.bank_account_masked ?? ""} (${c.bank_currency ?? ""})`.trim(),
        swornOriginality: Boolean(c.sworn_originality),
        missing: Array.isArray(c.missing) ? c.missing : [],
      },
    } as KycRow;
  });
}

export function decideKyc(userId: number, decision: "VERIFIED" | "REJECTED", note: string) {
  return apiRequest(`/api/admin/users/${userId}/kyc`, {
    method: "POST",
    body: JSON.stringify({ decision, note }),
  });
}
