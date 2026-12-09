"""
Esquema relacional oficial de MangaLa — PostgreSQL 16, Tercera Forma Normal (3FN).

44 tablas agrupadas en 8 módulos (esquema v4). Este archivo es la FUENTE DE VERDAD del esquema:
- Cualquier cambio de columnas o tablas se acompaña de una MIGRACIÓN de Alembic
  (backend/app/migrations/versions/). Ver la guía en README.md, sección "Cambiar la base de datos".
- Los triggers de PostgreSQL (fecha de nacimiento inmutable, is_over_16 automático y
  bitácoras de solo inserción) viven en la migración 0001_esquema_v4.

Convenciones:
- Nombres de tablas en snake_case plural; PK entera `id` (salvo countries.code).
- Valores enumerados se guardan como VARCHAR en MAYÚSCULAS (ver comentarios por columna).
- Dinero en USD como FLOAT con su equivalente HNL calculado con countries.exchange_rate_usd.
"""

from datetime import date, datetime
from typing import Optional

from sqlalchemy import JSON, CheckConstraint, Column, UniqueConstraint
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
    __table_args__ = (
        CheckConstraint("role IN ('READER', 'MANGALA', 'SUPERADMIN')", name="ck_users_role"),
        CheckConstraint("status IN ('ACTIVE', 'SUSPENDED', 'DELETED')", name="ck_users_status"),
        CheckConstraint("reader_font_size BETWEEN 14 AND 24", name="ck_users_font_size"),
    )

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
    reader_font_size: int = Field(default=18)  # 14 a 24 px (HU-22)
    reader_font_family: str = Field(default="SANS")  # SANS | SERIF (HU-22)
    reader_line_height: float = Field(default=1.5)  # Interlineado del lector de novela (HU-22)
    # Perfil público del lector — Pasaporte M8 (HU-31)
    avatar_url: Optional[str] = Field(default=None)
    banner_url: Optional[str] = Field(default=None)
    bio: str = Field(default="")
    last_login_at: Optional[datetime] = Field(default=None)
    deleted_at: Optional[datetime] = Field(default=None)  # Borrado lógico (SA5)
    # HU-03: al cambiar o restablecer la contraseña se cierran las sesiones anteriores (JWT con iat menor).
    password_changed_at: Optional[datetime] = Field(default=None)
    # HU-03: contraseña temporal puesta por el SuperAdmin (SA5): hay que cambiarla antes de seguir.
    must_change_password: bool = Field(default=False, sa_column_kwargs={"server_default": "false"})
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MangalaProfile(SQLModel, table=True):
    """W2 / W6 / M9: Perfil público + datos de regalías del creador (1:1 con users)."""

    __tablename__ = "mangala_profiles"
    __table_args__ = (
        CheckConstraint("verification_status IN ('PENDING', 'VERIFIED', 'REJECTED')", name="ck_mangala_profiles_kyc"),
    )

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
    # Motivo que escribió el SuperAdmin al aprobar o rechazar el KYC (SA5); el autor lo ve en W2P y W6.
    kyc_review_note: Optional[str] = Field(default=None)
    open_to_collab: bool = Field(default=False)  # M9: "Abierto a Dupla Creativa"
    collab_status: str = Field(default="CERRADO")
    # ABIERTO_GUIONISTA | ABIERTO_ILUSTRADOR | CERRADO (HU-04 / M9)
    avatar_url: Optional[str] = Field(default=None)
    banner_url: Optional[str] = Field(default=None)
    social_links: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False, server_default="{}"))
    # {"instagram": "...", "tiktok": "...", "web": "..."}
    phone_verified_at: Optional[datetime] = Field(default=None)  # OTP confirmado (HU-04)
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
    __table_args__ = (
        # Regla de negocio: +18 / NSFW prohibido en toda la plataforma.
        CheckConstraint("age_rating IN ('ATP', 'PLUS_13', 'PLUS_16')", name="ck_works_age_rating"),
        CheckConstraint(
            "format IN ('MANGA_COMIC', 'WEBTOON_VERTICAL', 'NOVELA_LIGERA', 'ONE_SHOT')",
            name="ck_works_format",
        ),
        CheckConstraint(
            "publication_status IN ('ONGOING', 'COMPLETED', 'HIATUS')",
            name="ck_works_publication_status",
        ),
        CheckConstraint(
            "moderation_status IN ('DRAFT', 'IN_REVIEW', 'PUBLISHED', 'REJECTED', 'SUSPENDED')",
            name="ck_works_moderation_status",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    author_profile_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    category_id: int = Field(foreign_key="categories.id", index=True)
    title: str = Field(index=True)
    slug: str = Field(index=True, unique=True)
    format: str = Field(default="MANGA_COMIC")  # MANGA_COMIC | WEBTOON_VERTICAL | NOVELA_LIGERA
    reading_dir: str = Field(default="RTL")  # RTL | LTR (Webtoon/Novela siempre LTR)
    age_rating: str = Field(default="ATP")  # ATP | PLUS_13 | PLUS_16 (+18 prohibido)
    publication_status: str = Field(default="ONGOING", index=True)
    # ONGOING | COMPLETED | HIATUS — filtro "Completados" del catálogo (HU-17)
    content_warnings: list = Field(default_factory=list, sa_column=Column(JSON, nullable=False, server_default="[]"))
    # Advertencias que se muestran antes del primer capítulo de una obra +16 (HU-19)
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
    """W5A / M4 / M5A: Capítulo con sello SHA-256. Cap 1-3 gratis; estrenos cuestan Plumas."""

    __tablename__ = "chapters"
    __table_args__ = (UniqueConstraint("work_id", "chapter_number", name="uq_work_chapter_number"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    chapter_number: int
    title: str
    requires_tokens: bool = Field(default=False)
    token_cost: int = Field(default=0)  # Default global: platform_pricing_configs
    fast_pass_until: Optional[datetime] = Field(default=None, index=True)
    # Fast-Pass (HU-06/HU-08): el capítulo de estreno queda GRATIS para todos desde esta fecha
    # (publicación + 7 días). NULL = sin liberación programada.
    novel_content_md: str = Field(default="")  # Solo NOVELA_LIGERA
    sha256_authorship_seal: str = Field(default="")
    moderation_status: str = Field(default="PUBLISHED", index=True)
    # DRAFT (borrador del autor) | IN_REVIEW | PUBLISHED | REJECTED
    published_at: datetime = Field(default_factory=datetime.utcnow)
    # Estreno: si está en el futuro, el capítulo queda programado y los lectores lo ven desde esa fecha (HU-03.2).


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
    # HU-03.2 DoD-2: la misma página en 360, 720 y 1080 px de ancho {"360": "/media/page/…_w360.webp", …}
    image_variants: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False, server_default="{}"))


class GlossaryTerm(SQLModel, table=True):
    """W7 / M5A: Glosario sin spoilers (se muestra desde min_chapter_number)."""

    __tablename__ = "glossary_terms"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    min_chapter_number: int = Field(default=1)
    term: str
    definition: str
    image_url: Optional[str] = Field(default=None)  # Ficha de personaje con imagen (M4 / M5B)


class SmartSplitContract(SQLModel, table=True):
    """W7 / W6: Dupla creativa con reparto automático de regalías (suma = 100)."""

    __tablename__ = "smart_split_contracts"
    __table_args__ = (
        CheckConstraint("primary_share_pct + collaborator_share_pct = 100", name="ck_split_total_100"),
    )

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
# MÓDULO 4 — MOTOR FINANCIERO: PLUMAS, PREVENTA Y MERCH (M10, M4, M11, W6, SA1, SA4)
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
    """M10 / SA4: Paquetes de recarga de Plumas."""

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
    """Libro mayor APPEND-ONLY de Plumas (trigger impide UPDATE/DELETE)."""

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
    """M4: Capítulos desbloqueados con Plumas (requisito para votar)."""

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
    __table_args__ = (
        CheckConstraint("sales_channel IN ('WEB', 'APP_STORE', 'PLAY_STORE')", name="ck_orders_sales_channel"),
        CheckConstraint("escrow_status IN ('HELD_ESCROW', 'COMPLETED', 'REFUNDED')", name="ck_orders_escrow_status"),
        CheckConstraint("total_usd >= 0", name="ck_orders_total_positive"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    receipt_folio: str = Field(index=True, unique=True)
    order_category: str  # TOKENS | SUBSCRIPTION | WINNER_PRESALE | MERCH | DIGITAL_VOLUME (PASS: pedidos viejos)
    payment_method: str = Field(default="CARD_HN")  # CARD_HN | TIGO_KASH_HN
    subtotal_usd: float = Field(default=0.0)
    shipping_usd: float = Field(default=0.0)
    total_usd: float = Field(default=0.0)
    total_local: float = Field(default=0.0)  # En moneda del país del usuario
    currency_code: str = Field(default="HNL")
    tokens_added: int = Field(default=0)
    delivery_city: Optional[str] = Field(default=None)
    escrow_status: str = Field(default="COMPLETED")  # HELD_ESCROW | COMPLETED | REFUNDED
    sales_channel: str = Field(default="WEB")  # APP_STORE | PLAY_STORE | WEB (HU-05)
    store_fee_usd: float = Field(default=0.0)  # Comisión de tienda (15 %) o pasarela web (~3.5 %)
    refunded_at: Optional[datetime] = Field(default=None)  # Reembolso de preventa fallida (HU-07)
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
    __table_args__ = (
        CheckConstraint("status IN ('PENDING_REVIEW', 'APPROVED', 'PAID', 'REJECTED')", name="ck_withdrawals_status"),
        CheckConstraint("amount_usd > 0", name="ck_withdrawals_amount_positive"),
    )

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
    __table_args__ = (
        CheckConstraint("status IN ('SCHEDULED', 'ACTIVE', 'CLOSED', 'CANCELLED')", name="ck_tournaments_status"),
        CheckConstraint("league IN ('NOVATOS', 'SERIALIZADOS', 'ABIERTA')", name="ck_tournaments_league"),
        CheckConstraint(
            "format IN ('ALL', 'MANGA_COMIC', 'WEBTOON_VERTICAL', 'NOVELA_LIGERA', 'ONE_SHOT')",
            name="ck_tournaments_format",
        ),
    )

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
    # Componentes del puntaje oficial (HU-21/HU-23): 40 % votos + 35 % retención + 15 % rating + 10 % editorial
    retention_rate: float = Field(default=0.0)  # 0 a 100
    rating_avg: float = Field(default=0.0)  # 0.5 a 5.0
    editorial_score: float = Field(default=0.0)  # 0 a 100, lo asigna el SuperAdmin en SA3
    final_score: float = Field(default=0.0)  # 0 a 100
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
    __table_args__ = (
        UniqueConstraint("user_id", "chapter_id", name="uq_user_chapter_vote"),
        # Antifraude (HU-23): máximo 1 voto por obra en cada edición mensual del torneo.
        UniqueConstraint("user_id", "work_id", "tournament_id", name="uq_vote_user_work_tournament"),
        CheckConstraint("stars >= 0.5 AND stars <= 5.0", name="ck_votes_stars"),
    )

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
    # Antifraude del torneo (HU-23)
    device_fingerprint: Optional[str] = Field(default=None, index=True)
    ip_address: Optional[str] = Field(default=None)
    views_at_vote: int = Field(default=0)  # Lecturas verificadas de la obra al votar (medalla Cazatalentos < 100)
    is_quarantined: bool = Field(default=False)  # Ráfaga sospechosa: no cuenta hasta revisión
    quarantine_reason: Optional[str] = Field(default=None)  # Por qué quedó en cuarentena (lo ve SA3)
    # W3 (HU-24): el autor destaca la reseña; M4/M7 la muestran primero. None = no destacada.
    featured_by_author_at: Optional[datetime] = Field(default=None)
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
    volume_id: Optional[int] = Field(default=None, foreign_key="digital_volumes.id")  # Si viene de un tomo comprado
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


# ==============================================================================
# MÓDULO 8 — AMPLIACIÓN v4 (HU de Dev 1: identidad, finanzas y admin · HU móviles de lector y comunidad)
# ==============================================================================
class PhoneVerification(SQLModel, table=True):
    """W2 (HU-04): Código OTP por SMS/WhatsApp para activar el perfil Mangala (1 teléfono = 1 cuenta)."""

    __tablename__ = "phone_verifications"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    phone_e164: str = Field(index=True)  # +50499001122
    code_hash: str  # Nunca se guarda el código en claro
    attempts: int = Field(default=0)
    expires_at: datetime
    verified_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Subscription(SQLModel, table=True):
    """M10 / W6 (HU-11): Pase MangaLa (lector, $2.99) y Mangala Pro (autor, $4.99)."""

    __tablename__ = "subscriptions"
    __table_args__ = (
        CheckConstraint("plan IN ('PASE_LECTOR', 'MANGALA_PRO')", name="ck_subscriptions_plan"),
        CheckConstraint("status IN ('ACTIVE', 'CANCELLED', 'EXPIRED', 'PAST_DUE')", name="ck_subscriptions_status"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    plan: str = Field(index=True)  # PASE_LECTOR | MANGALA_PRO
    status: str = Field(default="ACTIVE", index=True)  # ACTIVE | CANCELLED | EXPIRED | PAST_DUE
    price_usd: float
    sales_channel: str = Field(default="WEB")  # APP_STORE | PLAY_STORE | WEB
    started_at: datetime = Field(default_factory=datetime.utcnow)
    current_period_end: datetime
    cancelled_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CreatorEarning(SQLModel, table=True):
    """
    W6 / SA1 (HU-08, HU-09, HU-34): Libro de ganancias del autor, una fila por ingreso. SOLO INSERCIÓN (trigger).
    net_usd ya descuenta la comisión de tienda/pasarela y la de plataforma, y aplica el Smart Split de la dupla.
    Saldo disponible = suma de net_usd con available_at <= ahora − retiros pagados.
    """

    __tablename__ = "creator_earnings"

    id: Optional[int] = Field(default=None, primary_key=True)
    mangala_profile_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    source_type: str = Field(index=True)  # CHAPTER_UNLOCK | TIP | DIGITAL_VOLUME | PRESALE | MERCH | SALDO_INICIAL
    work_id: Optional[int] = Field(default=None, foreign_key="works.id", index=True)
    chapter_id: Optional[int] = Field(default=None, foreign_key="chapters.id")
    order_id: Optional[int] = Field(default=None, foreign_key="commerce_orders.id")
    token_ledger_id: Optional[int] = Field(default=None, foreign_key="token_ledger.id")
    gross_usd: float  # Lo que pagó el lector
    store_fee_usd: float = Field(default=0.0)  # App Store / Play (15 %) o pasarela web (~3.5 %)
    platform_fee_usd: float = Field(default=0.0)  # 30 % (capítulos, tomos) o 10 % (propinas, preventa)
    split_pct: int = Field(default=100)  # Porcentaje de la dupla que le toca a este autor
    net_usd: float  # Neto final para este autor
    available_at: datetime = Field(default_factory=datetime.utcnow)  # Preventas: al liberarse el escrow
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ContentReport(SQLModel, table=True):
    """SA2 / M7 (HU-28, HU-35): Reportes de reseñas, comentarios u obras para la cola de moderación."""

    __tablename__ = "content_reports"
    __table_args__ = (
        CheckConstraint("status IN ('OPEN', 'RESOLVED_HIDDEN', 'RESOLVED_KEPT')", name="ck_reports_status"),
        CheckConstraint("target_type IN ('REVIEW', 'PAGE_COMMENT', 'WORK', 'CURATED_LIST')", name="ck_reports_target_type"),
        CheckConstraint(
            "reason IN ('SPOILER_SIN_MARCAR', 'ACOSO', 'PLAGIO', 'CONTENIDO_PROHIBIDO', 'OTRO')",
            name="ck_reports_reason",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    reporter_user_id: int = Field(foreign_key="users.id", index=True)
    target_type: str = Field(index=True)  # REVIEW | PAGE_COMMENT | WORK | CURATED_LIST
    target_id: int = Field(index=True)
    reason: str  # SPOILER_SIN_MARCAR | ACOSO | PLAGIO | CONTENIDO_PROHIBIDO | OTRO
    details: str = Field(default="")
    status: str = Field(default="OPEN", index=True)  # OPEN | RESOLVED_HIDDEN | RESOLVED_KEPT
    resolved_by_admin_id: Optional[int] = Field(default=None, foreign_key="users.id")
    resolved_at: Optional[datetime] = Field(default=None)
    resolution_note: Optional[str] = Field(default=None)  # Decisión del SuperAdmin en SA2
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PageComment(SQLModel, table=True):
    """M5A (HU-20): Comentarios anclados a una página del capítulo (se pueden ocultar con un interruptor)."""

    __tablename__ = "page_comments"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    page_number: int
    text: str
    has_spoilers: bool = Field(default=False)
    likes_count: int = Field(default=0)
    is_hidden_by_admin: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ReviewLike(SQLModel, table=True):
    """M7 (HU-28): "Me gusta" a una reseña (uno por lector)."""

    __tablename__ = "review_likes"
    __table_args__ = (UniqueConstraint("user_id", "vote_id", name="uq_review_like"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    vote_id: int = Field(foreign_key="tournament_votes_and_reviews.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CuratedListReaction(SQLModel, table=True):
    """M7 (HU-29): Lectores que dan "me gusta" o guardan una lista curada pública."""

    __tablename__ = "curated_list_reactions"
    __table_args__ = (UniqueConstraint("user_id", "list_id", name="uq_list_reaction"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    list_id: int = Field(foreign_key="curated_lists.id", index=True)
    liked: bool = Field(default=False)
    saved: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ReadingShelf(SQLModel, table=True):
    """M8 (HU-31): Estantería del Pasaporte — Leyendo, Completados o Por leer."""

    __tablename__ = "reading_shelves"
    __table_args__ = (
        UniqueConstraint("user_id", "work_id", name="uq_shelf_user_work"),
        CheckConstraint("shelf IN ('READING', 'COMPLETED', 'TO_READ')", name="ck_shelf_value"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    shelf: str = Field(index=True)  # READING | COMPLETED | TO_READ
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AuthorFollow(SQLModel, table=True):
    """M9 (HU-32): Lectores que siguen a un Mangala (contador de seguidores y avisos de estreno)."""

    __tablename__ = "author_follows"
    __table_args__ = (UniqueConstraint("follower_user_id", "mangala_profile_id", name="uq_author_follow"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    follower_user_id: int = Field(foreign_key="users.id", index=True)
    mangala_profile_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DigitalVolume(SQLModel, table=True):
    """M11 / M4 (HU-33): Tomo digital compilado (rango de capítulos + extras), comprable para siempre."""

    __tablename__ = "digital_volumes"
    __table_args__ = (UniqueConstraint("work_id", "volume_number", name="uq_work_volume"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    volume_number: int
    title: str
    from_chapter: int
    to_chapter: int
    includes_extras: bool = Field(default=True)  # Bocetos e ilustraciones inéditas
    price_usd: float = Field(default=4.99)
    token_price: int = Field(default=120)
    cover_url: str = Field(default="")
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class VolumePurchase(SQLModel, table=True):
    """M11 (HU-33): Compra de un tomo digital (permiso de descarga offline permanente)."""

    __tablename__ = "volume_purchases"
    __table_args__ = (UniqueConstraint("user_id", "volume_id", name="uq_volume_purchase"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    volume_id: int = Field(foreign_key="digital_volumes.id", index=True)
    order_id: Optional[int] = Field(default=None, foreign_key="commerce_orders.id")
    tokens_paid: int = Field(default=0)
    price_usd: float = Field(default=0.0)
    purchased_at: datetime = Field(default_factory=datetime.utcnow)


class ChapterPoll(SQLModel, table=True):
    """W5A / W5B (HU-03.2 DoD-4): mini-encuesta de opción múltiple al final del capítulo (una por capítulo)."""

    __tablename__ = "chapter_polls"

    id: Optional[int] = Field(default=None, primary_key=True)
    chapter_id: int = Field(foreign_key="chapters.id", unique=True, index=True)
    question: str
    options: list = Field(default_factory=list, sa_column=Column(JSON, nullable=False, server_default="[]"))
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ChapterPollVote(SQLModel, table=True):
    """M5A / M5B: respuesta de un lector a la mini-encuesta (una por lector)."""

    __tablename__ = "chapter_poll_votes"
    __table_args__ = (UniqueConstraint("poll_id", "user_id", name="uq_chapter_poll_votes_user"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    poll_id: int = Field(foreign_key="chapter_polls.id", index=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    option_index: int
    created_at: datetime = Field(default_factory=datetime.utcnow)
