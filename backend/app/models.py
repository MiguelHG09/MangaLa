"""
Esquema relacional oficial de MangaLa — PostgreSQL 16, Tercera Forma Normal (3FN).

33 tablas agrupadas en 8 módulos. Este archivo es la FUENTE DE VERDAD del esquema:
- Cualquier cambio de columnas/tablas DEBE subir SCHEMA_VERSION en database.py
  (eso reconstruye la base en el Raspberry Pi y vuelve a sembrar los datos de prueba).
- Las vistas SQL, funciones y triggers viven en backend/sql/*.sql.

Convenciones:
- Nombres de tablas en snake_case plural; PK entera `id` (salvo countries.code).
- Valores enumerados se guardan como VARCHAR en MAYÚSCULAS (ver comentarios por columna).
- Dinero en USD como FLOAT con su equivalente HNL calculado con countries.exchange_rate_usd.
"""

from datetime import date, datetime
from typing import Optional

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


# ==============================================================================
# MÓDULO 1 — CATÁLOGOS BASE (3FN: evita repetir monedas, géneros y etiquetas)
# ==============================================================================
class Country(SQLModel, table=True):
    """Países centroamericanos, moneda local y tasa de cambio contra USD."""

    __tablename__ = "countries"

    code: str = Field(primary_key=True, max_length=2)  # HN | GT | SV | CR | NI | PA
    name: str
    currency_code: str = Field(default="HNL")
    exchange_rate_usd: float = Field(default=24.75)  # 1 USD = X moneda local


class Category(SQLModel, table=True):
    """SA2 / W4 / M2: Categorías (géneros oficiales) administradas por el SuperAdmin."""

    __tablename__ = "categories"

    id: Optional[int] = Field(default=None, primary_key=True)
    slug: str = Field(index=True, unique=True)  # fantasia-mesoamericana
    name: str  # Fantasía Mesoamericana
    description: str = Field(default="")
    is_active: bool = Field(default=True)
    sort_order: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Tag(SQLModel, table=True):
    """SA2 / W4 / M1 / M7: #Tags libres de búsqueda (complementan a la categoría)."""

    __tablename__ = "tags"

    id: Optional[int] = Field(default=None, primary_key=True)
    slug: str = Field(index=True, unique=True)  # #MitologíaMaya
    display_name: str
    tag_type: str = Field(default="THEME")  # THEME | REGION | MOOD
    is_active: bool = Field(default=True)


# ==============================================================================
# MÓDULO 2 — IDENTIDAD, ROLES Y PERFILES (M1, W2, M8, M9, SA5) — sin OAuth2
# ==============================================================================
class User(SQLModel, table=True):
    """Cuenta nativa (correo/usuario + contraseña bcrypt). Roles: lector, Mangala o SuperAdmin."""

    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)  # prueba | admin | carlos_hn
    email: str = Field(index=True, unique=True)
    # exclude=True: el hash bcrypt nunca se incluye en las respuestas JSON de la API.
    password_hash: str = Field(exclude=True)
    full_name: str = Field(default="Usuario MangaLa")
    birth_date: date  # INMUTABLE (trigger trg_users_guard)
    is_over_16: bool = Field(default=True)  # Calculado por trigger
    country_code: str = Field(default="HN", foreign_key="countries.code")
    role: str = Field(default="READER", index=True)  # READER | MANGALA | SUPERADMIN
    status: str = Field(default="ACTIVE", index=True)  # ACTIVE | SUSPENDED | DELETED
    token_balance: int = Field(default=0)
    has_mangala_pass: bool = Field(default=False)
    reader_theme_pref: str = Field(default="OLED")  # OLED | SEPIA | PAPEL
    reader_font_size: int = Field(default=18)  # 16 | 18 | 21
    last_login_at: Optional[datetime] = Field(default=None)
    deleted_at: Optional[datetime] = Field(default=None)  # Borrado lógico (SA5)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MangalaProfile(SQLModel, table=True):
    """W2 / W6 / M9: Perfil público + datos de regalías del creador (1:1 con users)."""

    __tablename__ = "mangala_profiles"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", unique=True, index=True)
    pen_name: str = Field(index=True, unique=True)  # @prueba_hn
    display_name: str
    creator_role: str = Field(default="INTEGRAL")  # INTEGRAL | ILUSTRADOR | ESCRITOR
    bio: str = Field(default="")
    phone_sms_verified: str = Field(unique=True)  # Regla: 1 teléfono = 1 cuenta
    bank_name: str = Field(default="Banco Atlántida (HN)")
    bank_account_masked: str = Field(default="****-0000")
    bank_currency: str = Field(default="HNL")  # HNL | USD | GTQ ...
    sworn_originality: bool = Field(default=True)  # Declaración jurada obra original
    verification_status: str = Field(default="PENDING")  # PENDING | VERIFIED | REJECTED
    verified_by_admin_id: Optional[int] = Field(default=None, foreign_key="users.id")
    verified_at: Optional[datetime] = Field(default=None)
    open_to_collab: bool = Field(default=False)  # M9: "Abierto a Dupla Creativa"
    available_earnings_usd: float = Field(default=0.0)  # Saldo retirable (W6)
    pending_escrow_usd: float = Field(default=0.0)  # Retenido en Balam Escrow
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserFavoriteTag(SQLModel, table=True):
    """M1: #Tags elegidos en el onboarding (N:M users-tags)."""

    __tablename__ = "user_favorite_tags"
    __table_args__ = (UniqueConstraint("user_id", "tag_id", name="uq_user_favorite_tag"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    tag_id: int = Field(foreign_key="tags.id", index=True)


# ==============================================================================
# MÓDULO 3 — CATÁLOGO EDITORIAL Y MODERACIÓN (W4, W5A, W7, M2, M4, M5A, SA2)
# ==============================================================================
class Work(SQLModel, table=True):
    """Ficha maestra de obra. Solo moderation_status=PUBLISHED aparece en la App Móvil."""

    __tablename__ = "works"

    id: Optional[int] = Field(default=None, primary_key=True)
    author_profile_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    category_id: int = Field(foreign_key="categories.id", index=True)
    title: str = Field(index=True)
    slug: str = Field(index=True, unique=True)
    format: str = Field(default="MANGA_COMIC")  # MANGA_COMIC | WEBTOON_VERTICAL | NOVELA_LIGERA
    reading_dir: str = Field(default="RTL")  # RTL | LTR (Webtoon/Novela siempre LTR)
    age_rating: str = Field(default="ATP")  # ATP | PLUS_13 | PLUS_16 (+18 prohibido)
    synopsis: str = Field(default="")
    cover_url: str = Field(default="")
    moderation_status: str = Field(default="IN_REVIEW", index=True)
    # DRAFT | IN_REVIEW | PUBLISHED | REJECTED | SUSPENDED
    is_tournament_winner: bool = Field(default=False)  # Habilita preventa + merch
    boost_48h_active: bool = Field(default=True)  # Carrusel "Nuevos Talentos" (M2)
    hiatus_active: bool = Field(default=False)  # Pausa ética (W7)
    hiatus_return_note: Optional[str] = Field(default=None)
    # Contadores cacheados (desnormalización controlada, actualizados por trigger)
    verified_votes_count: int = Field(default=0)
    verified_readers_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    published_at: Optional[datetime] = Field(default=None)


class WorkTag(SQLModel, table=True):
    """N:M works-tags."""

    __tablename__ = "work_tags"
    __table_args__ = (UniqueConstraint("work_id", "tag_id", name="uq_work_tag"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    tag_id: int = Field(foreign_key="tags.id", index=True)


class Chapter(SQLModel, table=True):
    """W5A / M4 / M5A: Capítulo con sello SHA-256. Cap 1-3 gratis; estrenos cuestan Tokens."""

    __tablename__ = "chapters"
    __table_args__ = (UniqueConstraint("work_id", "chapter_number", name="uq_work_chapter_number"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    chapter_number: int
    title: str
    requires_tokens: bool = Field(default=False)
    token_cost: int = Field(default=0)  # Default global: platform_pricing_configs
    novel_content_md: str = Field(default="")  # Solo NOVELA_LIGERA
    sha256_authorship_seal: str = Field(default="")
    moderation_status: str = Field(default="PUBLISHED", index=True)
    # IN_REVIEW | PUBLISHED | REJECTED
    published_at: datetime = Field(default_factory=datetime.utcnow)


class ChapterPage(SQLModel, table=True):
    """W5A / M5A / W3: Una fila por página WebP (1FN) + retención por página."""

    __tablename__ = "chapter_pages"
    __table_args__ = (UniqueConstraint("chapter_id", "page_number", name="uq_chapter_page"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    page_number: int
    image_webp_url: str
    width_px: int = Field(default=800)
    height_px: int = Field(default=1280)
    file_size_kb: int = Field(default=200)
    has_double_spread_warning: bool = Field(default=False)
    retention_pct: int = Field(default=100)
    drop_alert_note: Optional[str] = Field(default=None)


class GlossaryTerm(SQLModel, table=True):
    """W7 / M5A: Glosario sin spoilers (se muestra desde min_chapter_number)."""

    __tablename__ = "glossary_terms"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    min_chapter_number: int = Field(default=1)
    term: str
    definition: str


class SmartSplitContract(SQLModel, table=True):
    """W7 / W6: Dupla creativa con reparto automático de regalías (suma = 100)."""

    __tablename__ = "smart_split_contracts"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", unique=True, index=True)
    primary_author_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    collaborator_author_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    primary_share_pct: int = Field(default=50)
    collaborator_share_pct: int = Field(default=50)
    active: bool = Field(default=True)
    signed_at: datetime = Field(default_factory=datetime.utcnow)


class EditorialModerationLog(SQLModel, table=True):
    """SA2: Bitácora append-only de cambios de estado editorial (revisión/publicación)."""

    __tablename__ = "editorial_moderation_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    admin_user_id: int = Field(foreign_key="users.id", index=True)
    target_type: str  # WORK | CHAPTER | REVIEW
    work_id: Optional[int] = Field(default=None, foreign_key="works.id", index=True)
    chapter_id: Optional[int] = Field(default=None, foreign_key="chapters.id")
    previous_status: str
    new_status: str
    reason: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ==============================================================================
# MÓDULO 4 — MOTOR FINANCIERO: TOKENS, PREVENTA Y MERCH (M10, M4, M11, W6, SA1, SA4)
# ==============================================================================
class PlatformPricingConfig(SQLModel, table=True):
    """SA4: Parámetros económicos editables por el SuperAdmin (clave-valor tipado)."""

    __tablename__ = "platform_pricing_configs"

    id: Optional[int] = Field(default=None, primary_key=True)
    config_key: str = Field(index=True, unique=True)  # CHAPTER_UNLOCK_TOKENS ...
    numeric_value: float
    unit: str  # TOKENS | PCT | USD | COPIES | SECONDS | READERS
    description: str = Field(default="")
    updated_by_admin_id: Optional[int] = Field(default=None, foreign_key="users.id")
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class TokenPackage(SQLModel, table=True):
    """M10 / SA4: Paquetes de recarga de Tokens."""

    __tablename__ = "token_packages"

    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(unique=True, index=True)  # STARTER_60 | POPULAR_200 | PRO_500
    name: str
    base_tokens: int
    bonus_tokens: int = Field(default=0)
    price_usd: float
    is_active: bool = Field(default=True)
    sort_order: int = Field(default=0)


class TokenLedger(SQLModel, table=True):
    """Libro mayor APPEND-ONLY de Tokens (trigger impide UPDATE/DELETE)."""

    __tablename__ = "token_ledger"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    tx_type: str
    # TOPUP_PURCHASE | CHAPTER_UNLOCK | AUTHOR_TIP | DIGITAL_VOLUME | PASS_BONUS | ADMIN_ADJUSTMENT
    tokens_delta: int
    balance_after: int
    related_work_id: Optional[int] = Field(default=None, foreign_key="works.id")
    related_chapter_id: Optional[int] = Field(default=None, foreign_key="chapters.id")
    creator_net_share_pct: int = Field(default=0)  # 70 capítulos | 90 propinas
    description: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ChapterUnlock(SQLModel, table=True):
    """M4: Capítulos desbloqueados con Tokens (requisito para votar)."""

    __tablename__ = "chapter_unlocks"
    __table_args__ = (UniqueConstraint("user_id", "chapter_id", name="uq_user_chapter_unlock"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    tokens_paid: int = Field(default=0)
    unlocked_at: datetime = Field(default_factory=datetime.utcnow)


class PresaleCampaign(SQLModel, table=True):
    """M4 / M10 / W1 / W6: Preventa del tomo físico del ganador (meta 100 copias, Escrow)."""

    __tablename__ = "presale_campaigns"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", unique=True, index=True)
    tournament_id: Optional[int] = Field(default=None, foreign_key="tournament_editions.id")
    edition_title: str
    unit_price_usd: float = Field(default=12.00)
    goal_copies: int = Field(default=100)
    reserved_copies: int = Field(default=0)
    escrow_status: str = Field(default="COLLECTING_IN_ESCROW")
    # COLLECTING_IN_ESCROW | GOAL_REACHED | PRINTING | DELIVERED | REFUNDED
    printing_partner: str = Field(default="Imprenta Editorial Aliada — Tegucigalpa, HN")
    closes_at: Optional[datetime] = Field(default=None)


class MerchItem(SQLModel, table=True):
    """M4 / M10 / M11: Merch oficial y tomos digitales compilados."""

    __tablename__ = "merch_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    sku: str = Field(unique=True, index=True)
    name: str
    item_type: str = Field(default="APPAREL")  # APPAREL | POSTER | COLLECTIBLE | DIGITAL_VOLUME
    price_usd: float
    token_price: Optional[int] = Field(default=None)  # Solo DIGITAL_VOLUME
    stock_available: int = Field(default=50)
    author_royalty_pct: int = Field(default=30)
    is_active: bool = Field(default=True)


class CommerceOrder(SQLModel, table=True):
    """M10: Encabezado de orden/recibo (#ML-XXXXX)."""

    __tablename__ = "commerce_orders"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    receipt_folio: str = Field(index=True, unique=True)
    order_category: str  # TOKENS | WINNER_PRESALE | MERCH | PASS | MIXED
    payment_method: str = Field(default="CARD_HN")  # CARD_HN | TIGO_KASH_HN
    subtotal_usd: float = Field(default=0.0)
    shipping_usd: float = Field(default=0.0)
    total_usd: float = Field(default=0.0)
    total_local: float = Field(default=0.0)  # En moneda del país del usuario
    currency_code: str = Field(default="HNL")
    tokens_added: int = Field(default=0)
    delivery_city: Optional[str] = Field(default=None)
    escrow_status: str = Field(default="COMPLETED")  # HELD_ESCROW | COMPLETED | REFUNDED
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CommerceOrderItem(SQLModel, table=True):
    """M10: Líneas de detalle de cada orden (1FN)."""

    __tablename__ = "commerce_order_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="commerce_orders.id", index=True)
    item_type: str  # TOKEN_PACK | PRESALE_BOOK | MERCH_ITEM | MANGALA_PASS
    token_package_id: Optional[int] = Field(default=None, foreign_key="token_packages.id")
    merch_item_id: Optional[int] = Field(default=None, foreign_key="merch_items.id")
    presale_campaign_id: Optional[int] = Field(default=None, foreign_key="presale_campaigns.id")
    description: str
    quantity: int = Field(default=1)
    unit_price_usd: float


class CreatorPayoutWithdrawal(SQLModel, table=True):
    """W6 / SA1: Retiros a banco local; el SuperAdmin aprueba o rechaza."""

    __tablename__ = "creator_payout_withdrawals"

    id: Optional[int] = Field(default=None, primary_key=True)
    mangala_profile_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    withdrawal_folio: str = Field(unique=True, index=True)  # #ML-HN-42850
    amount_usd: float
    amount_local: float
    bank_name: str
    bank_account_masked: str
    status: str = Field(default="PENDING_REVIEW")  # PENDING_REVIEW | APPROVED | PAID | REJECTED
    reviewed_by_admin_id: Optional[int] = Field(default=None, foreign_key="users.id")
    review_note: str = Field(default="")
    requested_at: datetime = Field(default_factory=datetime.utcnow)
    reviewed_at: Optional[datetime] = Field(default=None)


# ==============================================================================
# MÓDULO 5 — TORNEO MENSUAL Y PROOF-OF-READ (M3, M5A, M6, W3, SA3)
# ==============================================================================
class TournamentEdition(SQLModel, table=True):
    """SA3: Concurso mensual creado por el SuperAdmin con fechas y reglas antifraude."""

    __tablename__ = "tournament_editions"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str  # Torneo Mensual Noviembre 2026 — Liga Serializados
    slug: str = Field(unique=True, index=True)
    league: str = Field(default="NOVATOS")  # NOVATOS | SERIALIZADOS | ABIERTA
    format: str = Field(default="ALL")  # ALL | MANGA_COMIC | WEBTOON_VERTICAL | NOVELA_LIGERA
    starts_at: datetime
    ends_at: datetime
    genre_freeze_at: datetime  # Congela categoría/formato (7 días antes del cierre)
    status: str = Field(default="SCHEDULED", index=True)  # SCHEDULED | ACTIVE | CLOSED | CANCELLED
    min_verified_readers: int = Field(default=30)
    proof_min_scroll_pct: int = Field(default=75)
    proof_min_seconds: int = Field(default=45)
    presale_goal_copies: int = Field(default=100)
    prize_description: str = Field(default="Preventa física de 100 copias + Merch Oficial")
    winner_work_id: Optional[int] = Field(default=None, foreign_key="works.id")
    created_by_admin_id: Optional[int] = Field(default=None, foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TournamentEnrollment(SQLModel, table=True):
    """SA3 / M3: Obras inscritas en un torneo, con puntaje y posición final."""

    __tablename__ = "tournament_enrollments"
    __table_args__ = (UniqueConstraint("tournament_id", "work_id", name="uq_tournament_work"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    tournament_id: int = Field(foreign_key="tournament_editions.id", index=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    verified_votes: int = Field(default=0)
    verified_readers: int = Field(default=0)
    final_rank: Optional[int] = Field(default=None)
    is_winner: bool = Field(default=False)
    is_disqualified: bool = Field(default=False)
    enrolled_at: datetime = Field(default_factory=datetime.utcnow)


class ReadingTelemetry(SQLModel, table=True):
    """M5A / M2 / W3: Progreso + candado Proof-of-Read (>=75% recorrido y >=45 s activos)."""

    __tablename__ = "reading_telemetry"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    last_page_read: int = Field(default=1)
    max_page_reached: int = Field(default=1)
    total_pages: int = Field(default=18)
    scroll_pct: float = Field(default=0.0)
    active_seconds: int = Field(default=0)
    proof_of_read_ok: bool = Field(default=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class TournamentVote(SQLModel, table=True):
    """M6 / M7: Voto verificado + calificación + reseña con Spoiler-Blur."""

    __tablename__ = "tournament_votes_and_reviews"
    __table_args__ = (UniqueConstraint("user_id", "chapter_id", name="uq_user_chapter_vote"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    tournament_id: Optional[int] = Field(default=None, foreign_key="tournament_editions.id")
    stars: float = Field(default=5.0)  # 0.5 a 5.0
    review_text: str = Field(default="")
    has_spoilers: bool = Field(default=False)
    tip_tokens: int = Field(default=0)
    likes_count: int = Field(default=0)
    is_hidden_by_admin: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ==============================================================================
# MÓDULO 6 — COMUNIDAD Y PASAPORTE LECTOR (M5A, M7, M8, M11)
# ==============================================================================
class UserTopFavorite(SQLModel, table=True):
    """M8: Top 4 obras favoritas (estilo Letterboxd)."""

    __tablename__ = "user_top_favorites"
    __table_args__ = (UniqueConstraint("user_id", "rank_slot", name="uq_user_top_slot"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    rank_slot: int  # 1..4


class UserBadge(SQLModel, table=True):
    """M8 / M9: Insignias ganadas."""

    __tablename__ = "user_badges"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    badge_code: str  # CAZATALENTOS | JUEZ_VERIFICADO | MECENAS_FUNDADOR
    badge_title: str
    badge_description: str
    awarded_at: datetime = Field(default_factory=datetime.utcnow)


class CuratedList(SQLModel, table=True):
    """M7 / M8: Listas curadas por lectores."""

    __tablename__ = "curated_lists"

    id: Optional[int] = Field(default=None, primary_key=True)
    owner_user_id: int = Field(foreign_key="users.id", index=True)
    title: str
    description: str = Field(default="")
    is_public: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CuratedListItem(SQLModel, table=True):
    """M7 / M8: Obras dentro de una lista curada (N:M)."""

    __tablename__ = "curated_list_items"
    __table_args__ = (UniqueConstraint("list_id", "work_id", name="uq_list_work"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    list_id: int = Field(foreign_key="curated_lists.id", index=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    position: int = Field(default=1)
    note: str = Field(default="")


class PanelClip(SQLModel, table=True):
    """M5A: Panel Clip / Quote Clip 9:16 con QR para compartir en redes."""

    __tablename__ = "panel_clips"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    page_number: int = Field(default=1)
    clip_type: str = Field(default="PANEL")  # PANEL | QUOTE
    quote_text: Optional[str] = Field(default=None)
    qr_target_url: str
    shares_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class OfflineEncryptedDownload(SQLModel, table=True):
    """M11: Bóveda offline cifrada AES-256 (beneficio de MangaLa Pass)."""

    __tablename__ = "offline_encrypted_downloads"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    aes256_key_fingerprint: str
    file_size_mb: float = Field(default=4.0)
    expires_at: Optional[datetime] = Field(default=None)
    downloaded_at: datetime = Field(default_factory=datetime.utcnow)


# ==============================================================================
# MÓDULO 7 — SEGURIDAD Y AUDITORÍA (SA5)
# ==============================================================================
class SecurityAuditLog(SQLModel, table=True):
    """SA5: Bitácora de seguridad APPEND-ONLY (logins, altas, bajas, cambios de rol/precios)."""

    __tablename__ = "security_audit_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    actor_user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    action: str = Field(index=True)
    # LOGIN_OK | LOGIN_FAILED | USER_CREATED | USER_UPDATED | USER_SUSPENDED | USER_DELETED
    # ROLE_CHANGED | MANGALA_VERIFIED | PRICING_UPDATED | TOURNAMENT_CREATED | PAYOUT_REVIEWED ...
    target_user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    severity: str = Field(default="INFO")  # INFO | WARN | CRITICAL
    ip_address: Optional[str] = Field(default=None)
    details: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow)
