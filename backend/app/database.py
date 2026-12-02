import os
import secrets
from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy import inspect, text
from sqlmodel import Session, create_engine, select

# La cadena de conexión (con su contraseña) llega SIEMPRE desde el entorno (.env / docker-compose).
DATABASE_URL = os.getenv("DATABASE_URL", "")
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL no está definido. Copia .env.example como .env y complétalo "
        "(con Docker, docker-compose.yml lo arma a partir de POSTGRES_USER/POSTGRES_PASSWORD/POSTGRES_DB)."
    )

engine = create_engine(DATABASE_URL, echo=False)


def get_session():
    with Session(engine) as session:
        yield session


def contrasena_semilla(variable: str) -> str:
    """
    Contraseña de las cuentas semilla, tomada del entorno (SEED_ADMIN_PASSWORD / SEED_DEMO_PASSWORD).
    Si falta, se genera una aleatoria y se muestra UNA sola vez en el log del contenedor
    (docker compose logs backend), para que nunca exista una contraseña conocida en el repositorio.
    """
    valor = os.getenv(variable, "")
    if len(valor) >= 10:
        return valor
    generada = secrets.token_urlsafe(12)
    print(
        f"[MangaLa] {variable} no está definida (o tiene menos de 10 caracteres). "
        f"Contraseña generada para esta siembra: {generada}",
        flush=True,
    )
    return generada


def run_migrations() -> None:
    """Aplica las migraciones de Alembic pendientes (app/migrations/versions) hasta la última."""
    from alembic import command
    from alembic.config import Config

    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


def prepare_database() -> None:
    """
    Deja la base en la última versión del esquema SIN borrar datos.

    Única excepción (aprobada para la v4): si encuentra tablas creadas por el sistema anterior
    (sin la tabla alembic_version), reinicia la base una sola vez para empezar limpia con las
    migraciones. A partir de ahí solo se aplican migraciones; nunca más se borra la base.
    """
    tables = set(inspect(engine).get_table_names())
    if tables and "alembic_version" not in tables and engine.dialect.name == "postgresql":
        print(
            "[MangaLa] Base de datos anterior a las migraciones detectada: "
            "se reinicia UNA sola vez para el esquema v4.",
            flush=True,
        )
        with engine.begin() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    run_migrations()


def init_db_and_seed():
    from .auth import hash_password
    from .models import (
        Category,
        Chapter,
        ChapterPage,
        ChapterUnlock,
        CommerceOrder,
        CommerceOrderItem,
        Country,
        CreatorPayoutWithdrawal,
        CuratedList,
        CuratedListItem,
        EditorialModerationLog,
        GlossaryTerm,
        MangalaProfile,
        MerchItem,
        OfflineEncryptedDownload,
        PanelClip,
        PlatformPricingConfig,
        PresaleCampaign,
        ReadingTelemetry,
        SecurityAuditLog,
        SmartSplitContract,
        Tag,
        TokenLedger,
        TokenPackage,
        TournamentEdition,
        TournamentEnrollment,
        TournamentVote,
        User,
        UserBadge,
        UserFavoriteTag,
        UserTopFavorite,
        Work,
        WorkTag,
    )

    # 1) Esquema al día con migraciones (ya no se borra la base en cada cambio de tablas).
    prepare_database()

    # 2) Datos de ejemplo: solo si la base está vacía (primera vez).
    with Session(engine) as session:
        existing_admin = session.exec(
            select(User).where(User.username == "admin")
        ).first()
        existing_prueba = session.exec(
            select(User).where(User.username == "prueba")
        ).first()
        if existing_admin and existing_prueba:
            return

        now = datetime.utcnow()
        clave_admin = contrasena_semilla("SEED_ADMIN_PASSWORD")
        clave_demo = contrasena_semilla("SEED_DEMO_PASSWORD")

        # ======================================================================
        # 1. CATÁLOGO DE PAÍSES CENTROAMERICANOS (countries)
        # ======================================================================
        countries = [
            Country(code="HN", name="Honduras", currency_code="HNL", exchange_rate_usd=24.75),
            Country(code="GT", name="Guatemala", currency_code="GTQ", exchange_rate_usd=7.75),
            Country(code="SV", name="El Salvador", currency_code="USD", exchange_rate_usd=1.00),
            Country(code="CR", name="Costa Rica", currency_code="CRC", exchange_rate_usd=512.00),
            Country(code="NI", name="Nicaragua", currency_code="NIO", exchange_rate_usd=36.60),
            Country(code="PA", name="Panamá", currency_code="USD", exchange_rate_usd=1.00),
        ]
        session.add_all(countries)
        session.commit()

        # ======================================================================
        # 2. CATEGORÍAS OFICIALES (categories) Y #TAGS (tags) — SA2 / W4 / M2
        # ======================================================================
        categories = [
            Category(
                slug="fantasia-mesoamericana",
                name="Fantasía Mesoamericana / Acción",
                description="Obras inspiradas en cosmovisión maya, lenca y nahual con acción épica.",
                sort_order=1,
            ),
            Category(
                slug="fantasia-historica",
                name="Fantasía Histórica / Misterio",
                description="Misterios arqueológicos, códices y crónicas precolombinas.",
                sort_order=2,
            ),
            Category(
                slug="accion-sobrenatural",
                name="Acción / Sobrenatural",
                description="Batallas urbanas contra leyendas y entidades del folclore regional.",
                sort_order=3,
            ),
            Category(
                slug="cyberpunk-centroamericano",
                name="Cyberpunk Centroamericano",
                description="Ciencia ficción especulativa y futuros neo-tropicales en C.A.",
                sort_order=4,
            ),
            Category(
                slug="terror-folclorico",
                name="Terror Folclórico Regional",
                description="El Cadejo, La Siguanaba y mitos oscuros centroamericanos.",
                sort_order=5,
            ),
            Category(
                slug="novela-ligera-regional",
                name="Novela Ligera / Narrativa Ilustrada",
                description="Prosa seriada con ilustraciones de capítulo y glosario interactivo.",
                sort_order=6,
            ),
        ]
        session.add_all(categories)
        session.commit()
        for c in categories:
            session.refresh(c)

        tag_objects = [
            Tag(slug="#MitologíaMaya", display_name="Mitología Maya", tag_type="THEME"),
            Tag(slug="#Nahual", display_name="Nahual", tag_type="THEME"),
            Tag(slug="#Acción", display_name="Acción", tag_type="THEME"),
            Tag(slug="#FantasíaOscura", display_name="Fantasía Oscura", tag_type="MOOD"),
            Tag(slug="#Honduras", display_name="Honduras", tag_type="REGION"),
            Tag(slug="#CyberpunkCA", display_name="Cyberpunk CA", tag_type="THEME"),
            Tag(slug="#NovelaLigera", display_name="Novela Ligera", tag_type="THEME"),
            Tag(slug="#FolcloreCA", display_name="Folclore Centroamericano", tag_type="THEME"),
            Tag(slug="#Seinen", display_name="Seinen (+16)", tag_type="MOOD"),
            Tag(slug="#Misterio", display_name="Misterio Arqueológico", tag_type="MOOD"),
        ]
        session.add_all(tag_objects)
        session.commit()
        for t in tag_objects:
            session.refresh(t)

        # ======================================================================
        # 3. USUARIOS: SUPERADMIN ('admin'), PRUEBA ('prueba') Y AUTORES/LECTORES
        # ======================================================================
        user_admin = User(
            username="admin",
            email="admin@mangala.lat",
            password_hash=hash_password(clave_admin),
            full_name="SuperAdmin Editorial MangaLa",
            birth_date=date(1995, 1, 10),
            is_over_16=True,
            country_code="HN",
            role="SUPERADMIN",
            status="ACTIVE",
            token_balance=9999,
            has_mangala_pass=True,
            last_login_at=now,
        )
        user_prueba = User(
            username="prueba",
            email="prueba@mangala.lat",
            password_hash=hash_password(clave_demo),
            full_name="Usuario de Prueba (Lector & Mangala)",
            birth_date=date(2004, 3, 15),
            is_over_16=True,
            country_code="HN",
            role="MANGALA",
            status="ACTIVE",
            token_balance=250,
            has_mangala_pass=True,
            reader_theme_pref="OLED",
            reader_font_size=18,
            last_login_at=now,
        )
        user_carlos = User(
            username="carlos_hn",
            email="carlos.hn@mangala.lat",
            password_hash=hash_password(clave_demo),
            full_name="Carlos Hernández",
            birth_date=date(2001, 5, 14),
            is_over_16=True,
            country_code="HN",
            role="MANGALA",
            status="ACTIVE",
            token_balance=180,
            has_mangala_pass=True,
        )
        user_elena = User(
            username="elena_gt",
            email="elena.gt@mangala.lat",
            password_hash=hash_password(clave_demo),
            full_name="Elena Morales",
            birth_date=date(2002, 8, 22),
            is_over_16=True,
            country_code="GT",
            role="MANGALA",
            status="ACTIVE",
            token_balance=140,
            has_mangala_pass=False,
        )
        user_sofia = User(
            username="sofia_sv",
            email="sofia.sv@mangala.lat",
            password_hash=hash_password(clave_demo),
            full_name="Sofía Rivas",
            birth_date=date(2003, 11, 10),
            is_over_16=True,
            country_code="SV",
            role="MANGALA",
            status="ACTIVE",
            token_balance=95,
            has_mangala_pass=False,
        )
        user_marco = User(
            username="marco_lector",
            email="marco.hn@mangala.lat",
            password_hash=hash_password(clave_demo),
            full_name="Marco Valladares (Lector Verificado)",
            birth_date=date(2005, 6, 20),
            is_over_16=True,
            country_code="HN",
            role="READER",
            status="ACTIVE",
            token_balance=110,
            has_mangala_pass=True,
        )
        # Cuentas de demostración con antigüedad: el antifraude (HU-23) deja en cuarentena los votos de cuentas
        # de menos de 24 horas sin teléfono verificado, y estas cuentas votan en las pruebas y en la demo.
        for u in [user_admin, user_prueba, user_carlos, user_elena, user_sofia, user_marco]:
            u.created_at = now - timedelta(days=90)
        session.add_all([user_admin, user_prueba, user_carlos, user_elena, user_sofia, user_marco])
        session.commit()
        for u in [user_admin, user_prueba, user_carlos, user_elena, user_sofia, user_marco]:
            session.refresh(u)

        # Preferencias de #Tags del usuario 'prueba' (M1 / M8)
        for tag in tag_objects[:5]:
            session.add(UserFavoriteTag(user_id=user_prueba.id, tag_id=tag.id))
        session.commit()

        # ======================================================================
        # 4. PERFILES MANGALA (mangala_profiles)
        # ======================================================================
        profile_prueba = MangalaProfile(
            user_id=user_prueba.id,
            pen_name="@prueba_hn",
            display_name="Usuario Prueba (Estudio Mangala)",
            creator_role="INTEGRAL",
            bio="Cuenta maestra de prueba con obras, capítulos WebP, glosario, preventa en Balam Escrow y finanzas activas.",
            phone_sms_verified="+504 9900-1122",
            bank_name="Banco Atlántida (HN)",
            bank_account_masked="****-4821",
            bank_currency="HNL",
            sworn_originality=True,
            verification_status="VERIFIED",
            verified_by_admin_id=user_admin.id,
            verified_at=now,
            open_to_collab=True,
            available_earnings_usd=642.50,
            pending_escrow_usd=1032.00,
        )
        profile_carlos = MangalaProfile(
            user_id=user_carlos.id,
            pen_name="@carlos_hn",
            display_name="Carlos Hernández",
            creator_role="INTEGRAL",
            bio="Autor centroamericano de fantasía ancestral y mitología maya. Creador de El Último Nahual.",
            phone_sms_verified="+504 9988-7766",
            bank_name="Banco Atlántida (HN)",
            bank_account_masked="****-7710",
            bank_currency="HNL",
            sworn_originality=True,
            verification_status="VERIFIED",
            verified_by_admin_id=user_admin.id,
            verified_at=now,
            open_to_collab=True,
            available_earnings_usd=890.00,
            pending_escrow_usd=1032.00,
        )
        profile_elena = MangalaProfile(
            user_id=user_elena.id,
            pen_name="@elena_gt",
            display_name="Elena Morales",
            creator_role="ESCRITOR",
            bio="Novelista ligera y guionista de fantasía histórica mesoamericana.",
            phone_sms_verified="+502 5544-3322",
            bank_name="Banco Industrial (GT)",
            bank_account_masked="****-1904",
            bank_currency="GTQ",
            sworn_originality=True,
            verification_status="VERIFIED",
            verified_by_admin_id=user_admin.id,
            verified_at=now,
            open_to_collab=True,
            available_earnings_usd=310.00,
            pending_escrow_usd=0.0,
        )
        profile_sofia = MangalaProfile(
            user_id=user_sofia.id,
            pen_name="@sofia_sv",
            display_name="Sofía Rivas",
            creator_role="ILUSTRADOR",
            bio="Ilustradora de Webtoon Vertical y ciencia ficción centroamericana.",
            phone_sms_verified="+503 7788-9900",
            bank_name="Banco Agrícola (SV)",
            bank_account_masked="****-6623",
            bank_currency="USD",
            sworn_originality=True,
            verification_status="PENDING",
            open_to_collab=False,
            available_earnings_usd=195.00,
            pending_escrow_usd=0.0,
        )
        session.add_all([profile_prueba, profile_carlos, profile_elena, profile_sofia])
        session.commit()
        for p in [profile_prueba, profile_carlos, profile_elena, profile_sofia]:
            session.refresh(p)

        # ======================================================================
        # 5. OBRAS DEL CATÁLOGO Y COLA DE MODERACIÓN (works + work_tags)
        # ======================================================================
        work_nahual = Work(
            author_profile_id=profile_prueba.id,
            category_id=categories[0].id,
            title="El Último Nahual",
            slug="el-ultimo-nahual",
            format="MANGA_COMIC",
            reading_dir="RTL",
            age_rating="PLUS_16",
            synopsis="En las ruinas de Copán, un joven descubre que el último guardián nahual vive en su sombra. Despertarlo puede salvar su pueblo o liberar un poder ancestral.",
            cover_url="/media/nahual_cover.webp",
            moderation_status="PUBLISHED",
            is_tournament_winner=True,
            boost_48h_active=True,
            hiatus_active=False,
            hiatus_return_note="15 de Noviembre · Cap. 6",
            verified_votes_count=418,
            verified_readers_count=512,
            published_at=now - timedelta(days=20),
        )
        work_cronicas = Work(
            author_profile_id=profile_elena.id,
            category_id=categories[1].id,
            title="Crónicas de Copán",
            slug="cronicas-de-copan",
            format="NOVELA_LIGERA",
            reading_dir="LTR",
            age_rating="PLUS_13",
            synopsis="Un escriba real descifra los glifos prohibidos de la Escalinata Jeroglífica antes del eclipse de obsidiana.",
            cover_url="/media/copan_cover.webp",
            moderation_status="PUBLISHED",
            is_tournament_winner=False,
            boost_48h_active=True,
            verified_votes_count=342,
            verified_readers_count=405,
            published_at=now - timedelta(days=15),
        )
        work_jade = Work(
            author_profile_id=profile_sofia.id,
            category_id=categories[2].id,
            title="Sombra de Jade",
            slug="sombra-de-jade",
            format="WEBTOON_VERTICAL",
            reading_dir="LTR",
            age_rating="PLUS_13",
            synopsis="Cazadores de reliquias en San Salvador enfrentan espíritus ancestrales bajo la tormenta tropical.",
            cover_url="/media/jade_cover.webp",
            moderation_status="PUBLISHED",
            is_tournament_winner=False,
            boost_48h_active=True,
            verified_votes_count=189,
            verified_readers_count=245,
            published_at=now - timedelta(days=10),
        )
        work_morazan = Work(
            author_profile_id=profile_carlos.id,
            category_id=categories[3].id,
            title="Ecos del Morazán (Joya Oculta)",
            slug="ecos-del-morazan",
            format="MANGA_COMIC",
            reading_dir="RTL",
            age_rating="PLUS_16",
            synopsis="En una Tegucigalpa neo-industrial de 2089, mensajeros clandestinos protegen memorias cifradas en jade.",
            cover_url="/media/morazan_cover.webp",
            moderation_status="PUBLISHED",
            is_tournament_winner=False,
            boost_48h_active=False,
            verified_votes_count=94,
            verified_readers_count=178,  # < 300 lecturas -> Aparece en Joyas Ocultas (M7)
            published_at=now - timedelta(days=7),
        )
        work_cadejo = Work(
            author_profile_id=profile_carlos.id,
            category_id=categories[4].id,
            title="La Leyenda del Cadejo Negro",
            slug="la-leyenda-del-cadejo-negro",
            format="MANGA_COMIC",
            reading_dir="RTL",
            age_rating="PLUS_16",
            synopsis="En los cafetales de Marcala, dos hermanos encuentran las cadenas incandescentes del guardián nocturno.",
            cover_url="/media/cadejo_cover.webp",
            moderation_status="IN_REVIEW",  # Listo para que el SuperAdmin en SA2 lo revise y publique
            is_tournament_winner=False,
            boost_48h_active=True,
            verified_votes_count=0,
            verified_readers_count=0,
        )
        session.add_all([work_nahual, work_cronicas, work_jade, work_morazan, work_cadejo])
        session.commit()
        for w in [work_nahual, work_cronicas, work_jade, work_morazan, work_cadejo]:
            session.refresh(w)

        # Relación N:M de Obras con #Tags (work_tags)
        for tag in tag_objects[:5]:
            session.add(WorkTag(work_id=work_nahual.id, tag_id=tag.id))
        for tag in [tag_objects[0], tag_objects[6], tag_objects[9]]:
            session.add(WorkTag(work_id=work_cronicas.id, tag_id=tag.id))
        for tag in [tag_objects[2], tag_objects[7]]:
            session.add(WorkTag(work_id=work_jade.id, tag_id=tag.id))
        for tag in [tag_objects[4], tag_objects[5], tag_objects[8]]:
            session.add(WorkTag(work_id=work_morazan.id, tag_id=tag.id))
        for tag in [tag_objects[3], tag_objects[4], tag_objects[7]]:
            session.add(WorkTag(work_id=work_cadejo.id, tag_id=tag.id))
        session.commit()

        # ======================================================================
        # 6. CAPÍTULOS, 18 PÁGINAS WEBP Y BITÁCORA EDITORIAL (chapters + chapter_pages + editorial_moderation_logs)
        # ======================================================================
        chapters = [
            Chapter(
                work_id=work_nahual.id,
                chapter_number=1,
                title="El Despertar en Copán",
                requires_tokens=False,
                token_cost=0,
                novel_content_md="Las antorchas de copal iluminaron la estela central de Copán cuando Balam abrió los ojos...",
                sha256_authorship_seal="9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a01",
                moderation_status="PUBLISHED",
            ),
            Chapter(
                work_id=work_nahual.id,
                chapter_number=2,
                title="Pacto de Obsidiana",
                requires_tokens=False,
                token_cost=0,
                novel_content_md="El cuchillo ritual reflejó el rostro del joven aprendiz bajo la lluvia de la selva...",
                sha256_authorship_seal="4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a",
                moderation_status="PUBLISHED",
            ),
            Chapter(
                work_id=work_nahual.id,
                chapter_number=3,
                title="Sombra del Jaguar",
                requires_tokens=False,
                token_cost=0,
                novel_content_md="Entre los árboles de ceiba, dos pupilas color jade ardieron en silencio...",
                sha256_authorship_seal="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
                moderation_status="PUBLISHED",
            ),
            Chapter(
                work_id=work_nahual.id,
                chapter_number=4,
                title="Eclipse sobre el Altar Q (Estreno Torneo)",
                requires_tokens=True,
                token_cost=15,
                novel_content_md="Los dieciséis gobernantes tallados en la piedra del Altar Q parecieron girar hacia el eclipse...",
                sha256_authorship_seal="7d865e959b2466918c9863afca942d0fb89d7c9ac0c99bafc3749504ded97730",
                moderation_status="PUBLISHED",
            ),
            Chapter(
                work_id=work_cadejo.id,
                chapter_number=1,
                title="Cadenas en la Niebla de Marcala",
                requires_tokens=False,
                token_cost=0,
                novel_content_md="El ladrido lejano resonó tres veces entre los cafetales húmedos...",
                sha256_authorship_seal="a1b2c3d4e5f60718293a4b5c6d7e8f90123456789abcdef0123456789abcdef0",
                moderation_status="IN_REVIEW",
            ),
        ]
        session.add_all(chapters)
        session.commit()
        for ch in chapters:
            session.refresh(ch)

        # 18 páginas normalizadas del Capítulo 4 con datos de retención (W3 y W5A)
        retention_curve = [100, 99, 98, 96, 95, 94, 92, 90, 84, 83, 82, 81, 80, 80, 79, 79, 78, 78]
        for page_num, ret_pct in enumerate(retention_curve, start=1):
            session.add(
                ChapterPage(
                    chapter_id=chapters[3].id,
                    page_number=page_num,
                    image_webp_url=f"/media/work_1_ch_4_p_{page_num:02d}.webp",
                    width_px=800,
                    height_px=1280,
                    file_size_kb=210 + (page_num * 3),
                    has_double_spread_warning=(page_num == 9),
                    retention_pct=ret_pct,
                    drop_alert_note="-6% caída detectada en Pág. 09 (composición doble)" if page_num == 9 else None,
                )
            )

        session.add_all(
            [
                EditorialModerationLog(
                    admin_user_id=user_admin.id,
                    target_type="WORK",
                    work_id=work_nahual.id,
                    previous_status="IN_REVIEW",
                    new_status="PUBLISHED",
                    reason="Obra 100% original verificada con sello SHA-256 y clasificación +16 correcta.",
                ),
                EditorialModerationLog(
                    admin_user_id=user_admin.id,
                    target_type="WORK",
                    work_id=work_cadejo.id,
                    previous_status="DRAFT",
                    new_status="IN_REVIEW",
                    reason="Enviada a cola de revisión editorial para verificar clasificación Seinen +16.",
                ),
            ]
        )
        session.commit()

        # ======================================================================
        # 7. GLOSARIO SIN SPOILERS Y DUPLA CREATIVA SMART SPLIT (W7 / M5A)
        # ======================================================================
        glossary_items = [
            GlossaryTerm(
                work_id=work_nahual.id,
                min_chapter_number=1,
                term="Copán",
                definition="Ciudad maya ancestral en el occidente de Honduras, célebre por su Escalinata Jeroglífica y el Altar Q.",
            ),
            GlossaryTerm(
                work_id=work_nahual.id,
                min_chapter_number=1,
                term="Nahual",
                definition="Espíritu guardián animal vinculado al destino de una persona desde el día de su nacimiento en la cosmovisión mesoamericana.",
            ),
            GlossaryTerm(
                work_id=work_nahual.id,
                min_chapter_number=4,
                term="Altar Q",
                definition="Monumento cuadrado de piedra en Copán que retrata a los 16 gobernantes de la dinastía de Yax Kuk Mo.",
            ),
        ]
        session.add_all(glossary_items)
        session.add(
            SmartSplitContract(
                work_id=work_nahual.id,
                primary_author_id=profile_prueba.id,
                collaborator_author_id=profile_elena.id,
                primary_share_pct=50,
                collaborator_share_pct=50,
                active=True,
            )
        )
        session.commit()

        # ======================================================================
        # 8. CONFIGURACIÓN ECONÓMICA DEL SUPERADMIN (platform_pricing_configs) — SA4
        # ======================================================================
        pricing_configs = [
            PlatformPricingConfig(
                config_key="CHAPTER_UNLOCK_TOKENS",
                numeric_value=15,
                unit="TOKENS",
                description="Costo estándar en Tokens para desbloquear un capítulo de estreno y habilitar voto.",
                updated_by_admin_id=user_admin.id,
            ),
            PlatformPricingConfig(
                config_key="DIGITAL_VOLUME_TOKENS",
                numeric_value=120,
                unit="TOKENS",
                description="Precio en Tokens de un Tomo Digital Compilado (Capítulos 1-8 + Bocetos).",
                updated_by_admin_id=user_admin.id,
            ),
            PlatformPricingConfig(
                config_key="SUGGESTED_TIP_TOKENS",
                numeric_value=20,
                unit="TOKENS",
                description="Propina sugerida al autor al emitir voto verificado en el Torneo.",
                updated_by_admin_id=user_admin.id,
            ),
            PlatformPricingConfig(
                config_key="PLATFORM_CHAPTER_FEE_PCT",
                numeric_value=30,
                unit="PCT",
                description="Comisión de plataforma sobre capítulos y tomos digitales (70% neto al Mangala).",
                updated_by_admin_id=user_admin.id,
            ),
            PlatformPricingConfig(
                config_key="PLATFORM_TIP_FEE_PCT",
                numeric_value=10,
                unit="PCT",
                description="Comisión de plataforma sobre propinas y preventa física (90% neto al Mangala/imprenta).",
                updated_by_admin_id=user_admin.id,
            ),
            PlatformPricingConfig(
                config_key="MANGALA_PASS_USD",
                numeric_value=2.99,
                unit="USD",
                description="Suscripción mensual MangaLa Pass (incluye 80 Tokens + Bóveda Offline AES-256).",
                updated_by_admin_id=user_admin.id,
            ),
            PlatformPricingConfig(
                config_key="PRESALE_UNIT_USD",
                numeric_value=12.00,
                unit="USD",
                description="Precio unitario del Tomo Físico Ed. Coleccionista en Balam Escrow.",
                updated_by_admin_id=user_admin.id,
            ),
            PlatformPricingConfig(
                config_key="PRESALE_GOAL_COPIES",
                numeric_value=100,
                unit="COPIES",
                description="Meta mínima de ejemplares reservados en Balam Escrow para liberar orden a imprenta.",
                updated_by_admin_id=user_admin.id,
            ),
            PlatformPricingConfig(
                config_key="EXCHANGE_RATE_HNL",
                numeric_value=24.75,
                unit="HNL",
                description="Tasa de conversión referencial USD a Lempiras Hondureños (1 USD = L 24.75).",
                updated_by_admin_id=user_admin.id,
            ),
        ]
        session.add_all(pricing_configs)
        session.commit()

        # ======================================================================
        # 9. TORNEOS MENSUALES E INSCRIPCIONES (tournament_editions + tournament_enrollments) — SA3 / M3
        # ======================================================================
        tour_serializados = TournamentEdition(
            name="Torneo Mensual Noviembre 2026 — Liga Serializados",
            slug="torneo-2026-11-serializados",
            league="SERIALIZADOS",
            format="ALL",
            starts_at=now - timedelta(days=14),
            ends_at=now + timedelta(days=16),
            genre_freeze_at=now + timedelta(days=9),
            status="ACTIVE",
            min_verified_readers=30,
            proof_min_scroll_pct=75,
            proof_min_seconds=45,
            presale_goal_copies=100,
            prize_description="Financiamiento de Pre-orden Física (100 copias en Balam Escrow) + Línea de Merch Oficial",
            winner_work_id=work_nahual.id,
            created_by_admin_id=user_admin.id,
        )
        tour_novatos = TournamentEdition(
            name="Torneo Mensual Noviembre 2026 — Liga Novatos",
            slug="torneo-2026-11-novatos",
            league="NOVATOS",
            format="ALL",
            starts_at=now - timedelta(days=14),
            ends_at=now + timedelta(days=16),
            genre_freeze_at=now + timedelta(days=9),
            status="ACTIVE",
            min_verified_readers=30,
            proof_min_scroll_pct=75,
            proof_min_seconds=45,
            presale_goal_copies=100,
            prize_description="Boost Editorial 48h + Pre-orden Física de 100 copias + Insignia Campeón Novato",
            created_by_admin_id=user_admin.id,
        )
        session.add_all([tour_serializados, tour_novatos])
        session.commit()
        session.refresh(tour_serializados)
        session.refresh(tour_novatos)

        session.add_all(
            [
                TournamentEnrollment(
                    tournament_id=tour_serializados.id,
                    work_id=work_nahual.id,
                    verified_votes=418,
                    verified_readers=512,
                    final_rank=1,
                    is_winner=True,
                ),
                TournamentEnrollment(
                    tournament_id=tour_serializados.id,
                    work_id=work_cronicas.id,
                    verified_votes=342,
                    verified_readers=405,
                    final_rank=2,
                    is_winner=False,
                ),
                TournamentEnrollment(
                    tournament_id=tour_novatos.id,
                    work_id=work_jade.id,
                    verified_votes=189,
                    verified_readers=245,
                    final_rank=1,
                    is_winner=False,
                ),
                TournamentEnrollment(
                    tournament_id=tour_novatos.id,
                    work_id=work_morazan.id,
                    verified_votes=94,
                    verified_readers=178,
                    final_rank=2,
                    is_winner=False,
                ),
            ]
        )
        session.commit()

        # ======================================================================
        # 10. PAQUETES DE TOKENS, PRE-ORDEN Y MERCH OFICIAL (M10, M4, W6, SA4)
        # ======================================================================
        packages = [
            TokenPackage(
                code="STARTER_60",
                name="Paquete Inicial — 60 Tokens",
                base_tokens=60,
                bonus_tokens=0,
                price_usd=1.99,
                sort_order=1,
            ),
            TokenPackage(
                code="POPULAR_200",
                name="Paquete Popular — 200 Tokens (+20 Bono)",
                base_tokens=200,
                bonus_tokens=20,
                price_usd=4.99,
                sort_order=2,
            ),
            TokenPackage(
                code="PRO_500",
                name="Cofre Mangala — 500 Tokens (+80 Bono)",
                base_tokens=500,
                bonus_tokens=80,
                price_usd=9.99,
                sort_order=3,
            ),
        ]
        session.add_all(packages)

        presale = PresaleCampaign(
            work_id=work_nahual.id,
            tournament_id=tour_serializados.id,
            edition_title="Tomo Físico Ed. Coleccionista #1 — El Último Nahual (Papel Ahuesado 90g)",
            unit_price_usd=12.00,
            goal_copies=100,
            reserved_copies=86,
            escrow_status="COLLECTING_IN_ESCROW",
            printing_partner="Imprenta Editorial Aliada — Tegucigalpa, HN",
            closes_at=now + timedelta(days=20),
        )
        session.add(presale)

        merch_list = [
            MerchItem(
                work_id=work_nahual.id,
                sku="ML-NAHUAL-TEE-01",
                name="Camiseta Oficial Balam / El Último Nahual (Algodón Peinado)",
                item_type="APPAREL",
                price_usd=18.00,
                stock_available=45,
                author_royalty_pct=30,
            ),
            MerchItem(
                work_id=work_nahual.id,
                sku="ML-NAHUAL-POSTER-01",
                name="Póster A3 Papel Arte — Eclipse sobre Copán",
                item_type="POSTER",
                price_usd=8.00,
                stock_available=80,
                author_royalty_pct=35,
            ),
            MerchItem(
                work_id=work_nahual.id,
                sku="ML-NAHUAL-VOL1-DIG",
                name="Tomo Digital Compilado #1 (Caps. 1–8 + Bocetos Inéditos)",
                item_type="DIGITAL_VOLUME",
                price_usd=4.99,
                token_price=120,
                stock_available=9999,
                author_royalty_pct=70,
            ),
        ]
        session.add_all(merch_list)
        session.commit()
        session.refresh(presale)
        for m in merch_list:
            session.refresh(m)

        # ======================================================================
        # 11. HISTORIAL FINANCIERO, TELEMETRÍA, VOTOS Y COMUNIDAD (M5A–M11, SA1)
        # ======================================================================
        session.add_all(
            [
                TokenLedger(
                    user_id=user_prueba.id,
                    tx_type="TOPUP_PURCHASE",
                    tokens_delta=220,
                    balance_after=285,
                    description="Recarga Paquete Popular (200 + 20 Tokens Bono)",
                ),
                TokenLedger(
                    user_id=user_prueba.id,
                    tx_type="CHAPTER_UNLOCK",
                    tokens_delta=-15,
                    balance_after=270,
                    related_work_id=work_nahual.id,
                    related_chapter_id=chapters[3].id,
                    creator_net_share_pct=70,
                    description="Desbloqueo Cap. 4 — El Último Nahual (15 Tokens)",
                ),
                TokenLedger(
                    user_id=user_prueba.id,
                    tx_type="AUTHOR_TIP",
                    tokens_delta=-20,
                    balance_after=250,
                    related_work_id=work_nahual.id,
                    related_chapter_id=chapters[3].id,
                    creator_net_share_pct=90,
                    description="Propina directa al autor en Cap. 4 (20 Tokens)",
                ),
            ]
        )

        session.add(
            ChapterUnlock(
                user_id=user_prueba.id,
                chapter_id=chapters[3].id,
                tokens_paid=15,
            )
        )

        telemetry_prueba = ReadingTelemetry(
            user_id=user_prueba.id,
            chapter_id=chapters[3].id,
            last_page_read=14,
            max_page_reached=18,
            total_pages=18,
            scroll_pct=94.5,
            active_seconds=118,
            proof_of_read_ok=True,
        )
        session.add(telemetry_prueba)

        session.add_all(
            [
                TournamentVote(
                    user_id=user_prueba.id,
                    work_id=work_nahual.id,
                    chapter_id=chapters[3].id,
                    tournament_id=tour_serializados.id,
                    stars=5.0,
                    review_text="El arte del Altar Q en la página 9 es brutal. Merece ganar la preventa física de este mes.",
                    has_spoilers=False,
                    tip_tokens=20,
                    likes_count=34,
                ),
                TournamentVote(
                    user_id=user_carlos.id,
                    work_id=work_nahual.id,
                    chapter_id=chapters[3].id,
                    tournament_id=tour_serializados.id,
                    stars=5.0,
                    review_text="Cuando el jaguar revela que el verdadero sello estaba bajo la estela del decimosexto rey quedé sin palabras.",
                    has_spoilers=True,
                    tip_tokens=0,
                    likes_count=19,
                ),
            ]
        )

        # Órdenes de compra (commerce_orders + commerce_order_items)
        order_demo = CommerceOrder(
            user_id=user_prueba.id,
            receipt_folio="#ML-84920",
            order_category="WINNER_PRESALE",
            payment_method="CARD_HN",
            subtotal_usd=30.00,
            shipping_usd=3.50,
            total_usd=33.50,
            total_local=829.13,
            currency_code="HNL",
            tokens_added=0,
            delivery_city="Tegucigalpa, F.M., Honduras",
            escrow_status="HELD_ESCROW",
        )
        order_tokens = CommerceOrder(
            user_id=user_marco.id,
            receipt_folio="#ML-84921",
            order_category="TOKENS",
            payment_method="TIGO_KASH_HN",
            subtotal_usd=9.99,
            shipping_usd=0.0,
            total_usd=9.99,
            total_local=247.25,
            currency_code="HNL",
            tokens_added=580,
            delivery_city="San Pedro Sula, Honduras",
            escrow_status="COMPLETED",
        )
        session.add_all([order_demo, order_tokens])
        session.commit()
        session.refresh(order_demo)
        session.refresh(order_tokens)

        session.add_all(
            [
                CommerceOrderItem(
                    order_id=order_demo.id,
                    item_type="PRESALE_BOOK",
                    presale_campaign_id=presale.id,
                    description="Pre-orden Tomo Físico #1 — El Último Nahual (Copia #86/100 en Balam Escrow)",
                    quantity=1,
                    unit_price_usd=12.00,
                ),
                CommerceOrderItem(
                    order_id=order_demo.id,
                    item_type="MERCH_ITEM",
                    merch_item_id=merch_list[0].id,
                    description="Camiseta Oficial Balam / El Último Nahual (Talla M)",
                    quantity=1,
                    unit_price_usd=18.00,
                ),
                CommerceOrderItem(
                    order_id=order_tokens.id,
                    item_type="TOKEN_PACK",
                    description="Cofre Mangala — 500 Tokens (+80 Bono)",
                    quantity=1,
                    unit_price_usd=9.99,
                ),
            ]
        )

        # Retiros bancarios (W6 y SA1: uno pagado y uno pendiente de aprobación por el SuperAdmin)
        session.add_all(
            [
                CreatorPayoutWithdrawal(
                    mangala_profile_id=profile_prueba.id,
                    withdrawal_folio="#ML-HN-42850",
                    amount_usd=250.00,
                    amount_local=6187.50,
                    bank_name="Banco Atlántida (HN)",
                    bank_account_masked="****-4821",
                    status="PAID",
                    reviewed_by_admin_id=user_admin.id,
                    review_note="Transferencia ACH liquidada sin comisión.",
                    reviewed_at=now - timedelta(days=2),
                ),
                CreatorPayoutWithdrawal(
                    mangala_profile_id=profile_carlos.id,
                    withdrawal_folio="#ML-HN-51904",
                    amount_usd=320.00,
                    amount_local=7920.00,
                    bank_name="Banco Atlántida / BAC Honduras",
                    bank_account_masked="****-7710",
                    status="PENDING_REVIEW",
                    review_note="Pendiente de autorización del SuperAdmin.",
                ),
            ]
        )

        # Pasaporte Lector (Top 4 Favoritas + Medallas en M8 + Listas Curadas en M7 + Panel Clips en M5A + Descargas AES-256 en M11)
        for idx, w in enumerate([work_nahual, work_cronicas, work_jade, work_morazan], start=1):
            session.add(UserTopFavorite(user_id=user_prueba.id, work_id=w.id, rank_slot=idx))

        session.add_all(
            [
                UserBadge(
                    user_id=user_prueba.id,
                    badge_code="CAZATALENTOS",
                    badge_title="Cazatalentos Temprano",
                    badge_description="Votó por una obra ganadora cuando tenía menos de 100 votos verificados.",
                ),
                UserBadge(
                    user_id=user_prueba.id,
                    badge_code="JUEZ_VERIFICADO",
                    badge_title="Juez Proof-of-Read",
                    badge_description="Completó lectura verificada (>=75% y >=45s) en más de 10 capítulos del torneo.",
                ),
                UserBadge(
                    user_id=user_prueba.id,
                    badge_code="MECENAS_FUNDADOR",
                    badge_title="Mecenas de Imprenta #86/100",
                    badge_description="Respaldó la preventa física de El Último Nahual en Balam Escrow.",
                ),
            ]
        )

        curated_list = CuratedList(
            owner_user_id=user_prueba.id,
            title="Mejor Fantasía Mesoamericana y Cómic C.A.",
            description="Selección curada de obras centroamericanas con mitología ancestral y alto ritmo visual.",
            is_public=True,
        )
        session.add(curated_list)
        session.commit()
        session.refresh(curated_list)

        session.add_all(
            [
                CuratedListItem(
                    list_id=curated_list.id,
                    work_id=work_nahual.id,
                    position=1,
                    note="Líder del Torneo Mensual con preventa física al 86%.",
                ),
                CuratedListItem(
                    list_id=curated_list.id,
                    work_id=work_cronicas.id,
                    position=2,
                    note="Mejor Novela Ligera de misterio arqueológico maya.",
                ),
            ]
        )

        session.add(
            PanelClip(
                user_id=user_prueba.id,
                work_id=work_nahual.id,
                chapter_id=chapters[3].id,
                page_number=9,
                clip_type="PANEL",
                quote_text="—El jade ancestral aún late bajo las piedras de Copán.",
                qr_target_url="https://mangala.miguelhg09.workers.dev/?obra=el-ultimo-nahual",
                shares_count=27,
            )
        )

        session.add_all(
            [
                OfflineEncryptedDownload(
                    user_id=user_prueba.id,
                    chapter_id=chapters[0].id,
                    aes256_key_fingerprint="AES256-GCM-9F86D081-HN",
                    file_size_mb=3.8,
                ),
                OfflineEncryptedDownload(
                    user_id=user_prueba.id,
                    chapter_id=chapters[3].id,
                    aes256_key_fingerprint="AES256-GCM-7D865E95-HN",
                    file_size_mb=4.6,
                ),
            ]
        )

        # ======================================================================
        # 12. BITÁCORA DE SEGURIDAD APPEND-ONLY (security_audit_logs) — SA5
        # ======================================================================
        session.add_all(
            [
                SecurityAuditLog(
                    actor_user_id=user_admin.id,
                    action="SYSTEM_SEED_3NF_V3",
                    target_user_id=user_admin.id,
                    severity="INFO",
                    ip_address="127.0.0.1",
                    details="Esquema 3FN v4 (44 tablas) inicializado con cuentas 'admin' (SuperAdmin) y 'prueba' (Mangala).",
                ),
                SecurityAuditLog(
                    actor_user_id=user_admin.id,
                    action="MANGALA_VERIFIED",
                    target_user_id=user_carlos.id,
                    severity="INFO",
                    ip_address="190.5.112.40",
                    details="KYC y cuenta bancaria Banco Atlántida verificados para @carlos_hn.",
                ),
                SecurityAuditLog(
                    actor_user_id=user_admin.id,
                    action="TOURNAMENT_CREATED",
                    target_user_id=user_admin.id,
                    severity="INFO",
                    ip_address="190.5.112.40",
                    details="Torneo Mensual Noviembre 2026 (Liga Serializados y Liga Novatos) activado con regla Proof-of-Read >=75% y >=45s.",
                ),
            ]
        )
        session.commit()

        # 3) Siembra v4: completa los datos de ejemplo para todo el producto (ver seed_v4.py).
        from .seed_v4 import seed_v4

        seed_v4(session, hash_password, clave_demo)

        # 4) Catálogo de ejemplo (app/ejemplos.py): Cenizas de Copán, No llegues tarde y El Último León de
        #    Montaña; las obras de arriba quedan ocultas. Las pruebas del backend (MANGALA_SEED_FIXTURES=1)
        #    usan las obras de arriba como datos de prueba y no lo aplican.
        if os.getenv("MANGALA_SEED_FIXTURES", "").strip() != "1":
            from .ejemplos import aplicar

            aplicar(session)
            session.commit()
