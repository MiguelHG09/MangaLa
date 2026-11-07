from datetime import date, datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    """M1 / W2: Cuenta nativa de lector o creador (Cero OAuth2)."""
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    password_hash: str
    birth_date: date  # Inmutable para control de mayoría de edad (+16)
    is_over_16: bool = Field(default=True)
    country_code: str = Field(default="HN")  # HN, GT, SV, CR, NI, PA
    favorite_genres: str = Field(default="Fantasía Mesoamericana,Acción")
    token_balance: int = Field(default=120)  # Saldo vivo en Tokens
    has_mangala_pass: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MangalaProfile(SQLModel, table=True):
    """W2 / M9: Perfil público y bancario del creador Mangala."""
    __tablename__ = "mangala_profiles"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", unique=True, index=True)
    pen_name: str = Field(index=True, unique=True)  # Ej: @carlos_hn
    display_name: str = Field(default="Carlos Hernández")
    creator_role: str = Field(default="INTEGRAL")  # INTEGRAL | ILUSTRADOR | ESCRITOR
    country_code: str = Field(default="HN")
    bio: str = Field(default="Autor centroamericano de fantasía ancestral y mitología maya.")
    phone_sms_verified: str = Field(default="+504 9988-7766")
    bank_name: str = Field(default="Banco Atlántida (HN)")
    bank_account_ref: str = Field(default="****-4821 (HNL / USD)")
    sworn_originality: bool = Field(default=True)
    available_balance_usd: float = Field(default=642.50)


class Work(SQLModel, table=True):
    """W4 / M2 / M3 / M4 / M7: Obra publicada (Manga / Cómic, Webtoon o Novela Ligera)."""
    __tablename__ = "works"

    id: Optional[int] = Field(default=None, primary_key=True)
    author_profile_id: int = Field(foreign_key="mangala_profiles.id", index=True)
    title: str = Field(index=True)
    format: str = Field(default="MANGA_COMIC")  # MANGA_COMIC | WEBTOON | NOVELA_LIGERA
    reading_dir: str = Field(default="RTL")  # RTL | LTR
    age_rating: str = Field(default="PLUS_16")  # ATP | PLUS_13 | PLUS_16
    main_genre: str = Field(default="Fantasía Mesoamericana / Acción")
    tags_csv: str = Field(default="#MitologíaMaya,#Nahual,#Acción,#FantasíaOscura,#Honduras")
    synopsis: str = Field(default="")
    cover_url: str = Field(default="")
    league: str = Field(default="SERIALIZADOS")  # NOVATOS | SERIALIZADOS
    verified_votes: int = Field(default=418)
    verified_readers: int = Field(default=512)
    is_tournament_winner: bool = Field(default=True)
    presale_reserved_copies: int = Field(default=86)
    presale_goal_copies: int = Field(default=100)
    presale_unit_price_usd: float = Field(default=12.00)
    boost_48h_active: bool = Field(default=True)
    hiatus_active: bool = Field(default=False)
    hiatus_return_date: Optional[str] = Field(default=None)
    smart_split_partner_handle: Optional[str] = Field(default="@elena_gt")
    smart_split_author_pct: int = Field(default=50)
    smart_split_partner_pct: int = Field(default=50)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Chapter(SQLModel, table=True):
    """W5A / M4 / M5A: Capítulo publicado con sello SHA-256 y desbloqueo por Tokens."""
    __tablename__ = "chapters"

    id: Optional[int] = Field(default=None, primary_key=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    chapter_number: int
    title: str
    requires_tokens: bool = Field(default=False)  # Cap 1-3 False, Cap 4+ True
    token_cost: int = Field(default=15)
    pages_json: str = Field(default="[]")  # Lista JSON de rutas .webp
    novel_text: str = Field(default="")  # Texto enriquecido para Novela Ligera
    sha256_authorship_seal: str = Field(default="")
    published_at: datetime = Field(default_factory=datetime.utcnow)


class ChapterUnlock(SQLModel, table=True):
    """M4 / M10 / M11: Registro de capítulo desbloqueado con Tokens por un lector."""
    __tablename__ = "chapter_unlocks"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    tokens_paid: int = Field(default=15)
    unlocked_at: datetime = Field(default_factory=datetime.utcnow)


class ReadingTelemetry(SQLModel, table=True):
    """M5A / W3: Telemetría Proof-of-Read (>=75% scroll y >=45s activos) y retención."""
    __tablename__ = "reading_telemetry"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    max_page_reached: int = Field(default=18)
    total_pages: int = Field(default=18)
    scroll_pct: float = Field(default=100.0)
    active_seconds: int = Field(default=95)
    proof_of_read_ok: bool = Field(default=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class TournamentVote(SQLModel, table=True):
    """M6 / M3: Voto verificado para imprenta emitido tras Proof-of-Read."""
    __tablename__ = "tournament_votes"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    work_id: int = Field(foreign_key="works.id", index=True)
    chapter_id: int = Field(foreign_key="chapters.id", index=True)
    stars: int = Field(default=5)
    review_text: str = Field(default="")
    has_spoilers: bool = Field(default=False)
    tip_tokens: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CommerceOrder(SQLModel, table=True):
    """M10 / W6: Órdenes de Tokens, Pre-orden Física (Balam Escrow), Merch y Pass."""
    __tablename__ = "commerce_orders"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    receipt_folio: str = Field(index=True, unique=True)  # Ej: #ML-84920
    order_category: str = Field(default="TOKENS")  # TOKENS | WINNER_PRESALE | MERCH | PASS
    item_description: str = Field(default="Paquete Popular — 200 Tokens (+20 Bono)")
    payment_method: str = Field(default="CARD_HN")  # CARD_HN | TIGO_KASH_HN
    total_usd: float = Field(default=4.99)
    total_hnl: float = Field(default=123.50)
    tokens_added: int = Field(default=220)
    escrow_status: str = Field(default="COMPLETED")  # HELD_ESCROW | COMPLETED | REFUNDED
    created_at: datetime = Field(default_factory=datetime.utcnow)
