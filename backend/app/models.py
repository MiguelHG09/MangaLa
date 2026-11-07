from datetime import date, datetime
from typing import Optional
from sqlmodel import Field, SQLModel


# ==============================================================================
# 1. CATÁLOGO DE PAÍSES Y MONEDAS (3FN — Evita dependencia transitiva de divisas)
# ==============================================================================
class Country(SQLModel, table=True):
    """Catálogo normalizado de países centroamericanos y tasas de cambio."""
    __tablename__ = "countries"

    code: str = Field(primary_key=True, max_length=2)  # HN, GT, SV, CR, NI, PA
    name: str
    currency_code: str = Field(default="HNL")
    exchange_rate_usd: float = Field(default=24.75)


# ==============================================================================
# 2. USUARIOS Y PERFILES MANGALA (M1, W2, M8, M9, M10)
# ==============================================================================
class User(SQLModel, table=True):
    """M1 / W2: Cuenta nativa de lector o creador (Cero OAuth2)."""
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)  # Ej: 'prueba', 'carlos_hn'
    email: str = Field(index=True, unique=True)  # Ej: 'prueba@mangala.lat'
    password_hash: str
    full_name: str = Field(default="Usuario MangaLa")
    birth_date: date  # Inmutable para control de mayoría de edad (+16)
    is_over_16: bool = Field(default=True)
    country_code: str = Field(default="HN", foreign_key="countries.code")
    token_balance: int = Field(default=250)  # Saldo vivo en Tokens
    has_mangala_pass: bool = Field(default=False)
    reader_theme_pref: str = Field(default="OLED")  # OLED | SEPIA | PAPEL (M5A)
    reader_font_size: int = Field(default=18)  # 16 | 18 | 21 (M5A)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MangalaProfile(SQLModel, table=True):
    """W2 / W6 / M9: Perfil público y bancario del creador Mangala (1:1 con User)."""
    __tablename__ = "mangala_profiles"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", unique=True, index=True)
    pen_name: str = Field(index=True, unique=True)  # Ej: '@prueba_hn', '@carlos_hn'
    display_name: str
    creator_role: str = Field(default="INTEGRAL")  # INTEGRAL | ILUSTRADOR | ESCRITOR
    country_code: str = Field(default="HN", foreign_key="countries.code")
    bio: str = Field(default="Autor centroamericano de narrativa gráfica original.")
    phone_sms_verified: str = Field(unique=True)  # Regla 1 teléfono = 1 cuenta
    bank_name: str = Field(default="Banco Atlántida (HN)")
    bank_account_masked: str = Field(default="****-4821")
    bank_currency: str = Field(default="HNL")  # HNL | USD
    sworn_originality: bool = Field(default=True)
    available_earnings_usd: float = Field(default=642.50)
    pending_escrow_usd: float = Field(default=1032.00)
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ==============================================================================
# 3. CATÁLOGO NORMALIZADO DE #TAGS Y PREFERENCIAS (1FN / 2FN / 3FN)
# ==============================================================================
class Tag(SQLModel, table=True):
    """W4 / M1 / M2 / M7: Catálogo normalizado de etiquetas (#Tags) y géneros."""
    __tablename__ = "tags"

    id: Optional[int] = Field(default=None, primary_key=True)
    slug: str = Field(index=True, unique=True)  # Ej: '#MitologíaMaya', '#Nahual'
    display_name: str
    category: str = Field(default="THEME")  # GENRE | THEME | REGION


class UserFavoriteTag(SQLModel, table=True):
    """M1 / M8: Tabla puente N:M entre Usuarios y sus #Tags favoritos."""
    __tablename__ = "user_favorite_tags"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    tag_id: int = Field(foreign_key="tags.id", index=True)


# ==============================================================================
# 4. OBRAS, CAPÍTULOS, PÁGINAS WEBP, GLOSARIO Y DUPLAS (W4, W5A, W7, M2, M4, M5A)
# ==============================================================================
class Work(SQLModel, table=True):
    """W4 / M2 / M3 / M4 / M7: Ficha maestra de obra original."""
    __tablename__ = "works"

    id: Optional[int] = Field(default=None, primary_key=True)
    author_profile_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    title: str = Field(index=True)
    slug: str = Field(index=True, unique=True)
    format: str = Field(default="MANGA_COMIC")  # MANGA_COMIC | WEBTOON_VERTICAL | NOVELA_LIGERA
    reading_dir: str = Field(default="RTL")  # RTL | LTR
    age_rating: str = Field(default="PLUS_16")  # ATP | PLUS_13 | PLUS_16
    main_genre: str = Field(default="Fantasía Mesoamericana / Acción")
    synopsis: str = Field(default="")
    cover_url: str = Field(default="")
    league: str = Field(default="SERIALIZADOS")  # NOVATOS | SERIALIZADOS
    tournament_month: str = Field(default="2026-11")
    verified_votes_count: int = Field(default=418)
    verified_readers_count: int = Field(default=512)
    average_rating: float = Field(default=4.9)
    is_tournament_winner: bool = Field(default=False)
    boost_48h_active: bool = Field(default=True)
    hiatus_active: bool = Field(default=False)
    hiatus_return_note: Optional[str] = Field(default="15 de Noviembre · Cap. 6")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class WorkTag(SQLModel, table=True):
    """W4 / M2 / M4 / M7: Tabla puente N:M entre Obras y #Tags."""
    __tablename__ = "work_tags"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    tag_id: int = Field(foreign_key="tags.id", index=True)


class Chapter(SQLModel, table=True):
    """W5A / M4 / M5A: Capítulo publicado con sello SHA-256."""
    __tablename__ = "chapters"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    chapter_number: int
    title: str
    requires_tokens: bool = Field(default=False)  # Cap 1-3 False, Cap 4+ True
    token_cost: int = Field(default=0)  # 0 o 15 Tokens
    novel_content_md: str = Field(default="")  # Texto enriquecido para Novela Ligera
    sha256_authorship_seal: str = Field(default="")
    published_at: datetime = Field(default_factory=datetime.utcnow)


class ChapterPage(SQLModel, table=True):
    """W5A / M5A / W3: Página individual .webp normalizada (1FN) y retención por página."""
    __tablename__ = "chapter_pages"

    id: Optional[int] = Field(default=None, primary_key=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    page_number: int  # 1 a 18
    image_webp_url: str
    width_px: int = Field(default=800)
    height_px: int = Field(default=1280)
    file_size_kb: int = Field(default=215)
    has_double_spread_warning: bool = Field(default=False)
    retention_pct: int = Field(default=100)  # Embudo W3 (100% -> 78%)
    drop_alert_note: Optional[str] = Field(default=None)


class GlossaryTerm(SQLModel, table=True):
    """W7 / M5A: Glosario contextual del universo sin spoilers."""
    __tablename__ = "glossary_terms"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    min_chapter_number: int = Field(default=1)
    term: str
    definition: str


class SmartSplitContract(SQLModel, table=True):
    """W7 / W6: Contrato de Duplas Creativas (Guionista + Ilustrador) en 3FN."""
    __tablename__ = "smart_split_contracts"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", unique=True, index=True)
    primary_author_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    collaborator_author_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    primary_share_pct: int = Field(default=50)
    collaborator_share_pct: int = Field(default=50)
    active: bool = Field(default=True)
    signed_at: datetime = Field(default_factory=datetime.utcnow)


# ==============================================================================
# 5. MOTOR FINANCIERO PRIORIZADO: TOKENS, DESBLOQUEOS, PRE-ORDEN Y MERCH (M10, M4, W6)
# ==============================================================================
class TokenPackage(SQLModel, table=True):
    """M10: Catálogo oficial de paquetes de recarga de Tokens."""
    __tablename__ = "token_packages"

    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(unique=True, index=True)  # STARTER_60 | POPULAR_200 | PRO_500
    name: str
    base_tokens: int
    bonus_tokens: int = Field(default=0)
    price_usd: float
    price_hnl: float


class TokenLedger(SQLModel, table=True):
    """M10 / M4 / M6 / W6: Libro mayor contable inmutable de movimientos de Tokens."""
    __tablename__ = "token_ledger"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    tx_type: str  # TOPUP_PURCHASE | CHAPTER_UNLOCK | AUTHOR_TIP | DIGITAL_VOLUME | PASS_BONUS
    tokens_delta: int  # +220 recarga, -15 capítulo, -20 propina, -120 tomo
    balance_after: int
    related_work_id: Optional[int] = Field(default=None, foreign_key="works.id")
    related_chapter_id: Optional[int] = Field(default=None, foreign_key="chapters.id")
    creator_net_share_pct: int = Field(default=70)  # 70% capítulos, 90% propinas
    description: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ChapterUnlock(SQLModel, table=True):
    """M4 / M5A / M6: Registro de capítulo de competencia desbloqueado con Tokens."""
    __tablename__ = "chapter_unlocks"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    tokens_paid: int = Field(default=15)
    unlocked_at: datetime = Field(default_factory=datetime.utcnow)


class PresaleCampaign(SQLModel, table=True):
    """M4 / M10 / W1 / W6: Campaña de Pre-orden Física (100 copias en Balam Escrow)."""
    __tablename__ = "presale_campaigns"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", unique=True, index=True)
    edition_title: str = Field(default="Tomo Físico Ed. Coleccionista #1 — Papel Ahuesado 90g")
    unit_price_usd: float = Field(default=12.00)
    unit_price_hnl: float = Field(default=297.00)
    goal_copies: int = Field(default=100)
    reserved_copies: int = Field(default=86)
    escrow_status: str = Field(default="COLLECTING_IN_ESCROW")  # COLLECTING_IN_ESCROW | PRINTING | REFUNDED
    printing_partner: str = Field(default="Imprenta Editorial Aliada — Tegucigalpa, HN")
    closes_at: str = Field(default="30 de Noviembre, 2026")


class MerchItem(SQLModel, table=True):
    """M4 / M10 / M11 / W6: Catálogo de Merch Oficial y Tomos Digitales Compilados."""
    __tablename__ = "merch_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    sku: str = Field(unique=True, index=True)
    name: str
    item_type: str = Field(default="APPAREL")  # APPAREL | POSTER | COLLECTIBLE | DIGITAL_VOLUME
    price_usd: float
    price_hnl: float
    token_price: Optional[int] = Field(default=None)  # Ej: 120 Tokens en M11
    stock_available: int = Field(default=50)
    author_royalty_pct: int = Field(default=30)


class CommerceOrder(SQLModel, table=True):
    """M10 / W6: Encabezado de orden pagada en el Checkout y recibo digital (#ML-84920)."""
    __tablename__ = "commerce_orders"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    receipt_folio: str = Field(index=True, unique=True)  # Ej: #ML-84920
    order_category: str = Field(default="TOKENS")  # TOKENS | WINNER_PRESALE | MERCH | PASS
    payment_method: str = Field(default="CARD_HN")  # CARD_HN | TIGO_KASH_HN
    subtotal_usd: float = Field(default=4.99)
    shipping_usd: float = Field(default=0.0)
    total_usd: float = Field(default=4.99)
    total_hnl: float = Field(default=123.50)
    tokens_added: int = Field(default=0)
    delivery_city: str = Field(default="Tegucigalpa, F.M., Honduras")
    escrow_status: str = Field(default="COMPLETED")  # HELD_ESCROW | COMPLETED | REFUNDED
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CommerceOrderItem(SQLModel, table=True):
    """M10: Detalle normalizado (1FN) de líneas por orden de compra."""
    __tablename__ = "commerce_order_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="commerce_orders.id", index=True)
    item_type: str  # TOKEN_PACK | PRESALE_BOOK | MERCH_ITEM | MANGALA_PASS
    description: str
    quantity: int = Field(default=1)
    unit_price_usd: float


class CreatorPayoutWithdrawal(SQLModel, table=True):
    """W6: Solicitudes de retiro bancario local de los Mangalas."""
    __tablename__ = "creator_payout_withdrawals"

    id: Optional[int] = Field(default=None, primary_key=True)
    mangala_profile_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    withdrawal_folio: str = Field(unique=True, index=True)  # Ej: #ML-HN-42850
    amount_usd: float
    amount_hnl: float
    bank_name: str
    bank_account_masked: str
    status: str = Field(default="COMPLETED")  # PROCESSING | COMPLETED
    requested_at: datetime = Field(default_factory=datetime.utcnow)


# ==============================================================================
# 6. TELEMETRÍA PROOF-OF-READ, VOTOS DEL TORNEO, PASAPORTE Y OFFLINE (M3, M5A, M6, M7, M8, M11)
# ==============================================================================
class ReadingTelemetry(SQLModel, table=True):
    """M2 / M5A / W3: Telemetría Proof-of-Read (>=75% scroll y >=45s activos) y Seguir Leyendo."""
    __tablename__ = "reading_telemetry"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    last_page_read: int = Field(default=14)  # Para tarjeta "Seguir leyendo" en M2
    max_page_reached: int = Field(default=18)
    total_pages: int = Field(default=18)
    scroll_pct: float = Field(default=100.0)
    active_seconds: int = Field(default=95)
    proof_of_read_ok: bool = Field(default=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class TournamentVote(SQLModel, table=True):
    """M6 / M3 / M7: Voto verificado para imprenta + reseña con Spoiler-Blur."""
    __tablename__ = "tournament_votes_and_reviews"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    stars: float = Field(default=5.0)
    review_text: str = Field(default="")
    has_spoilers: bool = Field(default=False)  # Activa velo Spoiler-Blur en M7 y M4
    tip_tokens: int = Field(default=0)
    likes_count: int = Field(default=12)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserTopFavorite(SQLModel, table=True):
    """M8: Vitrina de 'Mis 4 Obras Favoritas' en el Pasaporte Lector estilo Letterboxd."""
    __tablename__ = "user_top_favorites"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    rank_slot: int  # 1, 2, 3, 4


class UserBadge(SQLModel, table=True):
    """M8 / M9: Medallas e insignias ganadas (Cazatalentos, Juez Verificado, Mecenas)."""
    __tablename__ = "user_badges"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    badge_code: str  # CAZATALENTOS | JUEZ_VERIFICADO | MECENAS_FUNDADOR
    badge_title: str
    badge_description: str
    awarded_at: datetime = Field(default_factory=datetime.utcnow)


class OfflineEncryptedDownload(SQLModel, table=True):
    """M11: Bóveda de descargas offline cifradas con AES-256."""
    __tablename__ = "offline_encrypted_downloads"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    aes256_key_fingerprint: str
    file_size_mb: float = Field(default=4.2)
    expires_at: str = Field(default="30 días con MangaLa Pass")
    downloaded_at: datetime = Field(default_factory=datetime.utcnow)
