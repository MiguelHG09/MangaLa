/**
 * Tipos de las respuestas del backend FastAPI que usa la App Móvil.
 * Reflejan los modelos de backend/app/models.py y las rutas de lectura (works_router / reader_router).
 */
export type WorkFormat = "MANGA_COMIC" | "WEBTOON_VERTICAL" | "NOVELA_LIGERA" | "ONE_SHOT";
export type ReadingDirection = "RTL" | "LTR";
export type AgeRating = "ATP" | "PLUS_13" | "PLUS_16";
export type UserRole = "READER" | "MANGALA" | "SUPERADMIN";

export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  birth_date: string;
  is_over_16: boolean;
  country_code: string;
  role: UserRole;
  status: string;
  token_balance: number;
  has_mangala_pass: boolean;
  reader_theme_pref: ReaderThemePref;
  reader_font_size: number;
  reader_font_family?: ReaderFontFamily;
  reader_line_height?: number;
  avatar_url?: string | null;
  banner_url?: string | null;
  bio?: string;
  /** HU-03: entró con una contraseña temporal del SuperAdmin; debe cambiarla antes de seguir. */
  must_change_password?: boolean;
}

export type ReaderThemePref = "OLED" | "SEPIA" | "PAPEL";
export type ReaderFontFamily = "SANS" | "SERIF";

export interface LoginResponse {
  access_token: string;
  token_type: string;
  role: UserRole;
  landing_view: string;
  user: User;
}

/** M8: insignia ganada (p. ej. CAZATALENTOS cuando la obra por la que votaste gana su liga). */
export interface UserBadge {
  id: number;
  badge_code: string;
  badge_title: string;
  badge_description: string;
  awarded_at: string;
}

/** M8: una de las 4 obras favoritas del Pasaporte (rank_slot 1–4). */
export interface PassportTopWork {
  rank_slot: number;
  work: Pick<Work, "id" | "title" | "slug" | "cover_url"> | null;
}

export interface MeResponse {
  user: User;
  favorite_tags: string[];
  passport_top_4_works?: PassportTopWork[];
  badges?: UserBadge[];
}

export interface PublicAuthor {
  id: number;
  pen_name: string;
  display_name: string;
  creator_role: string;
  bio: string;
  open_to_collab: boolean;
  verification_status: string;
}

export interface Work {
  id: number;
  title: string;
  slug: string;
  format: WorkFormat;
  reading_dir: ReadingDirection;
  age_rating: AgeRating;
  synopsis: string;
  cover_url: string;
  moderation_status: string;
  is_tournament_winner: boolean;
  boost_48h_active: boolean;
  hiatus_active: boolean;
  hiatus_return_note: string | null;
  verified_votes_count: number;
  verified_readers_count: number;
  published_at: string | null;
}

export interface Category {
  id: number;
  slug: string;
  name: string;
}

export interface PresaleCampaign {
  id: number;
  work_id?: number;
  edition_title: string;
  unit_price_usd: number;
  goal_copies: number;
  reserved_copies: number;
  escrow_status: string;
  closes_at: string | null;
}

export interface GlossaryTerm {
  id: number;
  min_chapter_number: number;
  term: string;
  definition: string;
  image_url?: string | null;
}

/** Elemento de GET /api/works (catálogo). */
export interface CatalogEntry {
  work: Work;
  category: Category | null;
  tags: string[];
  author: PublicAuthor | null;
  presale_campaign: PresaleCampaign | null;
}

export interface RatingSummary {
  average: number | null;
  count: number;
  /** Claves "0.5" … "5.0". */
  histogram: Record<string, number>;
}

export interface ChapterListItem {
  id: number;
  chapter_number: number;
  title: string;
  is_free: boolean;
  token_cost: number;
  is_unlocked: boolean;
  pages_count: number;
  published_at: string;
  /** Fast-Pass: fecha en que este estreno pasa a ser gratis. null si ya es gratis o no tiene Fast-Pass. */
  fast_pass_until?: string | null;
}

/** GET /api/works/{id} (M4). */
/** M4 · HU-19: artículo de la tienda oficial de la obra (el pago es simulado). */
export interface MerchItem {
  id: number;
  sku: string;
  name: string;
  item_type: "APPAREL" | "POSTER" | "COLLECTIBLE" | "DIGITAL_VOLUME" | string;
  price_usd: number;
  stock_available: number;
  is_active: boolean;
}

export interface WorkDetail {
  work: Work;
  merch_items?: MerchItem[];
  category: Category | null;
  tags: string[];
  author: PublicAuthor | null;
  content_warning: boolean;
  chapters: ChapterListItem[];
  presale_campaign: PresaleCampaign | null;
  glossary_terms: GlossaryTerm[];
  rating: RatingSummary;
  progress: {
    chapter_id: number;
    chapter_number: number | null;
    last_page_read: number;
    total_pages: number;
    progress_pct: number;
  } | null;
}

export interface ChapterPage {
  page_number: number;
  /** Ruta relativa (/media/...); conviértela con mediaUrl(). */
  image_url: string;
  width_px: number;
  height_px: number;
  is_double_spread: boolean;
  /** HU-03.2: la misma página en 360, 720 y 1080 px de ancho (vacío en páginas antiguas). */
  image_variants?: Record<string, string>;
}

/** Mini-encuesta al final del capítulo (HU-03.2). counts/total_votes llegan después de responder. */
export interface ChapterPoll {
  id: number;
  question: string;
  options: string[];
  my_vote: number | null;
  total_votes: number | null;
  counts: number[] | null;
}

/** GET /api/works/{workId}/chapters/{chapterId} (M5A/M5B). */
export interface ChapterContent {
  work: { id: number; title: string; format: WorkFormat; reading_dir: ReadingDirection; age_rating: AgeRating };
  chapter: { id: number; chapter_number: number; title: string; sha256_authorship_seal: string };
  pages: ChapterPage[];
  novel_content_md: string;
  glossary_terms: GlossaryTerm[];
  prev_chapter_id: number | null;
  next_chapter_id: number | null;
  is_last_chapter: boolean;
  progress: { last_page_read: number; progress_pct: number } | null;
  word_count?: number | null;
  reading_minutes?: number | null;
  poll?: ChapterPoll | null;
}

export interface WorkSummary {
  id: number;
  title: string;
  slug: string;
  cover_url: string;
  format: WorkFormat;
  reading_dir: ReadingDirection;
  age_rating: AgeRating;
  author_pen_name: string | null;
}

/** GET /api/reader/continue (M2 "Seguir leyendo"). */
export interface ContinueReadingItem {
  work: WorkSummary;
  chapter: { id: number; chapter_number: number; title: string };
  last_page_read: number;
  total_pages: number;
  progress_pct: number;
  updated_at: string;
}

/** M5A · HU-20: comentario anclado a una página (has_spoilers → difuminarlo hasta que el lector lo toque). */
export interface PageComment {
  id: number;
  page_number: number;
  text: string;
  has_spoilers: boolean;
  likes_count: number;
  created_at: string;
  author: { username: string | null; avatar_url: string | null };
  is_mine: boolean;
  can_delete: boolean;
}

export interface PageCommentsResponse {
  chapter_id: number;
  total: number;
  /** Clave: número de página como texto ("1", "2", …). */
  counts_by_page: Record<string, number>;
  comments: PageComment[];
}

export interface TournamentRankingRow {
  rank: number;
  work: WorkSummary;
  verified_votes: number;
  verified_readers: number;
  /** HU-21: puntaje oficial 40/35/15/10 (el ranking va ordenado por este valor). */
  final_score: number;
  final_rank: number | null;
  is_winner: boolean;
}

export interface TournamentEdition {
  id: number;
  name: string;
  league: "NOVATOS" | "SERIALIZADOS" | "ABIERTA";
  format: string;
  starts_at: string;
  ends_at: string;
  days_left: number;
  min_verified_readers: number;
  proof_min_scroll_pct: number;
  proof_min_seconds: number;
  prize_description: string;
  ranking: TournamentRankingRow[];
}

/** GET /api/reader/tournament (M3). */
export interface TournamentResponse {
  phase: { code: "CLASIFICATORIA" | "FINALISTAS" | "AUDITORIA"; label: string };
  editions: TournamentEdition[];
  /** Solo con sesión (HU-21): cupo de votos del mes. */
  user_vote_status?: { monthly_limit: number; monthly_used: number; monthly_remaining: number; has_pass: boolean };
}

export interface Review {
  id: number;
  stars: number;
  review_text: string;
  has_spoilers: boolean;
  likes_count: number;
  created_at: string;
  author_username: string | null;
}

/** GET /api/works/{id}/reviews. */
export interface ReviewsResponse {
  rating: RatingSummary;
  reviews: Review[];
}

// ---------------------------------------------------------------------------
// Billetera y checkout (payments_router.py) — M10, M4
// ---------------------------------------------------------------------------
export type SalesChannel = "WEB" | "APP_STORE" | "PLAY_STORE";
export type PaymentMethod = "CARD_HN" | "TIGO_KASH_HN";
export type SubscriptionPlan = "PASE_LECTOR" | "MANGALA_PRO";

export interface TokenPackageOffer {
  id: number;
  code: string;
  name: string;
  base_tokens: number;
  bonus_tokens: number;
  price_usd: number;
  price_local: number;
  tokens_in_app: number;
  tokens_on_web: number;
  web_bonus_tokens: number;
}

export interface Subscription {
  id: number;
  plan: SubscriptionPlan;
  status: "ACTIVE" | "CANCELLED" | "EXPIRED" | "PAST_DUE";
  price_usd: number;
  sales_channel: SalesChannel;
  started_at: string;
  current_period_end: string;
  cancelled_at: string | null;
}

export interface PlanOffer {
  plan: SubscriptionPlan;
  label: string;
  price_usd: number;
  price_local: number;
  active_subscription: Subscription | null;
}

export interface PresaleOffer {
  campaign: PresaleCampaign;
  work_title: string;
  your_unit_price_usd: number;
  your_unit_price_local: number;
  pass_discount_pct: number;
}

export interface LedgerEntry {
  id: number;
  tx_type: string;
  tokens_delta: number;
  balance_after: number;
  description: string;
  created_at: string;
}

export interface OrderItem {
  id: number;
  item_type: string;
  description: string;
  quantity: number;
  unit_price_usd: number;
}

export interface Order {
  id: number;
  receipt_folio: string;
  order_category: string;
  payment_method: PaymentMethod;
  total_usd: number;
  total_local: number;
  currency_code: string;
  tokens_added: number;
  escrow_status: "HELD_ESCROW" | "COMPLETED" | "REFUNDED";
  sales_channel: SalesChannel;
  store_fee_usd: number;
  delivery_city: string | null;
  created_at: string;
  refunded_at: string | null;
}

export interface OrderView {
  order: Order;
  items: OrderItem[];
}

/** GET /api/payments/wallet (M10). */
export interface WalletResponse {
  token_balance: number;
  has_mangala_pass: boolean;
  currency: { code: string; rate: number };
  token_value_usd: number;
  pricing: {
    chapter_unlock_tokens: number;
    suggested_tip_tokens: number;
    web_topup_bonus_pct: number;
    pass_presale_discount_pct: number;
  };
  payment_methods: PaymentMethod[];
  packages: TokenPackageOffer[];
  plans: PlanOffer[];
  presales: PresaleOffer[];
  subscriptions: Subscription[];
  ledger: LedgerEntry[];
  orders: OrderView[];
  simulated_payments: boolean;
}

/** POST /api/payments/checkout: el cliente dice QUÉ compra, nunca el precio. */
export interface CheckoutRequest {
  item_type: "TOKEN_PACK" | "SUBSCRIPTION" | "PRESALE" | "MERCH" | "DIGITAL_VOLUME";
  token_package_id?: number;
  plan?: SubscriptionPlan;
  presale_campaign_id?: number;
  merch_item_id?: number;
  volume_id?: number;
  quantity?: number;
  payment_method: PaymentMethod;
  sales_channel: SalesChannel;
  delivery_city?: string;
}

export interface CheckoutResponse {
  status: "approved";
  simulated_payment: boolean;
  receipt_folio: string;
  escrow_status: Order["escrow_status"];
  tokens_added: number;
  new_token_balance: number;
  has_mangala_pass: boolean;
  subscription: Subscription | null;
  order: Order;
  items: OrderItem[];
}

// ---------------------------------------------------------------------------
// Registro con candado de edad (auth_router.py) — M1, HU-01 / HU-02
// ---------------------------------------------------------------------------
export interface AuthOptions {
  countries: { code: string; name: string; currency_code: string; phone_prefix: string | null }[];
  tags: { slug: string; display_name: string; tag_type: "THEME" | "REGION" | "MOOD" }[];
  rules: {
    min_favorite_tags: number;
    max_favorite_tags: number;
    password_min_length: number;
    min_age: number;
    plus16_age: number;
  };
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
  full_name: string;
  /** AAAA-MM-DD. Inmutable después del registro. */
  birth_date: string;
  country_code: string;
  favorite_tags: string[];
}

export interface RegisterResponse extends LoginResponse {
  is_over_16: boolean;
}

// ---------------------------------------------------------------------------
// Cuenta y preferencias del lector (PATCH /api/auth/me) — M5A/M5B (HU-22) y M8
// ---------------------------------------------------------------------------
/** Solo se envían los campos que cambian. Fecha de nacimiento, correo, usuario y saldo NO se pueden cambiar. */
export interface UpdateMeRequest {
  full_name?: string;
  bio?: string; // hasta 280 caracteres
  avatar_url?: string | null; // solo /media/... (usa uploadMyImage); null = quitar
  banner_url?: string | null;
  reader_theme_pref?: ReaderThemePref;
  reader_font_size?: number; // 14 a 24
  reader_font_family?: ReaderFontFamily;
  reader_line_height?: number; // 1.2 a 2.0
}

export interface UploadedImage {
  status: "uploaded";
  url: string;
  width: number;
  height: number;
  user?: User;
}

// ---------------------------------------------------------------------------
// Reportes de contenido (POST /api/reports) — M7 / M5A → cola de moderación SA2
// ---------------------------------------------------------------------------
export type ReportTargetType = "REVIEW" | "PAGE_COMMENT" | "WORK" | "CURATED_LIST";
export type ReportReason = "SPOILER_SIN_MARCAR" | "ACOSO" | "PLAGIO" | "CONTENIDO_PROHIBIDO" | "OTRO";

export interface ReportReasonsResponse {
  reasons: Record<ReportReason, string>; // texto en español para mostrar
  target_types: Record<ReportTargetType, string>;
}

export interface ReportRequest {
  target_type: ReportTargetType;
  target_id: number;
  reason: ReportReason;
  details?: string; // obligatorio (10+ caracteres) si reason = "OTRO"; máximo 500
}

export interface ReportResponse {
  status: "received";
  report_id: number;
  message: string;
}

/** GET /api/public/mangalas/{id} (M9 · perfil público del autor). Sin teléfono, banco ni saldos. */
export interface MangalaPublicProfile {
  profile: {
    id: number;
    pen_name: string;
    display_name: string;
    creator_role: string;
    bio: string;
    open_to_collab: boolean;
    verification_status: string;
    collab_status: string;
    avatar_url: string | null;
    banner_url: string | null;
    social_links: Record<string, string>;
    country_code: string;
    member_since: string;
  };
  stats: { published_works: number; verified_reads: number; tournament_wins: number; rating_average: number | null; rating_count: number };
  works: {
    id: number;
    title: string;
    slug: string;
    cover_url: string | null;
    format: WorkFormat;
    age_rating: AgeRating;
    is_tournament_winner: boolean;
    verified_readers_count: number;
    rating_average: number | null;
    rating_count: number;
  }[];
  merch: { id: number; work_id: number; work_title: string | null; name: string; item_type: string; price_usd: number; stock_available: number }[];
}
