import os
from datetime import date
from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine, select

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://mangala_user:mangala_secret_2026@localhost:5439/mangala_db",
)

engine = create_engine(DATABASE_URL, echo=False)


def get_session():
    with Session(engine) as session:
        yield session


def init_db_and_seed():
    from .auth import hash_password
    from .models import (
        Chapter,
        ChapterPage,
        ChapterUnlock,
        CommerceOrder,
        CommerceOrderItem,
        Country,
        CreatorPayoutWithdrawal,
        GlossaryTerm,
        MangalaProfile,
        MerchItem,
        OfflineEncryptedDownload,
        PresaleCampaign,
        ReadingTelemetry,
        SmartSplitContract,
        Tag,
        TokenLedger,
        TokenPackage,
        TournamentVote,
        User,
        UserBadge,
        UserFavoriteTag,
        UserTopFavorite,
        Work,
        WorkTag,
    )

    # Verificar si ya existe el esquema normalizado 3FN (23 tablas con tabla 'countries' y columna 'username')
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    needs_3nf_reset = "countries" not in existing_tables or "user_top_favorites" not in existing_tables

    if needs_3nf_reset:
        with engine.begin() as conn:
            conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))

    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        existing_prueba = session.exec(
            select(User).where(User.username == "prueba")
        ).first()
        if existing_prueba:
            return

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
        # 2. CATÁLOGO NORMALIZADO DE #TAGS (tags)
        # ======================================================================
        tag_objects = [
            Tag(slug="#MitologíaMaya", display_name="Mitología Maya", category="THEME"),
            Tag(slug="#Nahual", display_name="Nahual", category="THEME"),
            Tag(slug="#Acción", display_name="Acción", category="GENRE"),
            Tag(slug="#FantasíaOscura", display_name="Fantasía Oscura", category="GENRE"),
            Tag(slug="#Honduras", display_name="Honduras", category="REGION"),
            Tag(slug="#CyberpunkCA", display_name="Cyberpunk CA", category="THEME"),
            Tag(slug="#NovelaLigera", display_name="Novela Ligera", category="GENRE"),
            Tag(slug="#FolcloreCA", display_name="Folclore Centroamericano", category="THEME"),
            Tag(slug="#Seinen", display_name="Seinen (+16)", category="GENRE"),
            Tag(slug="#Misterio", display_name="Misterio Arqueológico", category="GENRE"),
        ]
        session.add_all(tag_objects)
        session.commit()
        for t in tag_objects:
            session.refresh(t)

        # ======================================================================
        # 3. USUARIO MAESTRO DE PRUEBA ('prueba') Y AUTORES DEL ECOSISTEMA
        # ======================================================================
        user_prueba = User(
            username="prueba",
            email="prueba@mangala.lat",
            password_hash=hash_password("prueba123"),
            full_name="Usuario de Prueba (Lector & Mangala)",
            birth_date=date(2004, 3, 15),
            is_over_16=True,
            country_code="HN",
            token_balance=250,
            has_mangala_pass=True,
            reader_theme_pref="OLED",
            reader_font_size=18,
        )
        user_carlos = User(
            username="carlos_hn",
            email="carlos.hn@mangala.lat",
            password_hash=hash_password("Nahual2026!"),
            full_name="Carlos Hernández",
            birth_date=date(2001, 5, 14),
            is_over_16=True,
            country_code="HN",
            token_balance=180,
            has_mangala_pass=True,
        )
        user_elena = User(
            username="elena_gt",
            email="elena.gt@mangala.lat",
            password_hash=hash_password("Copan2026!"),
            full_name="Elena Morales",
            birth_date=date(2002, 8, 22),
            is_over_16=True,
            country_code="GT",
            token_balance=140,
            has_mangala_pass=False,
        )
        user_sofia = User(
            username="sofia_sv",
            email="sofia.sv@mangala.lat",
            password_hash=hash_password("Jade2026!"),
            full_name="Sofía Rivas",
            birth_date=date(2003, 11, 10),
            is_over_16=True,
            country_code="SV",
            token_balance=95,
            has_mangala_pass=False,
        )
        session.add_all([user_prueba, user_carlos, user_elena, user_sofia])
        session.commit()
        for u in [user_prueba, user_carlos, user_elena, user_sofia]:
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
            country_code="HN",
            bio="Cuenta maestra de prueba con obras, capítulos WebP, glosario, preventa en Balam Escrow y finanzas activas.",
            phone_sms_verified="+504 9900-1122",
            bank_name="Banco Atlántida (HN)",
            bank_account_masked="****-4821",
            bank_currency="HNL",
            sworn_originality=True,
            available_earnings_usd=642.50,
            pending_escrow_usd=1032.00,
        )
        profile_carlos = MangalaProfile(
            user_id=user_carlos.id,
            pen_name="@carlos_hn",
            display_name="Carlos Hernández",
            creator_role="INTEGRAL",
            country_code="HN",
            bio="Autor centroamericano de fantasía ancestral y mitología maya. Creador de El Último Nahual.",
            phone_sms_verified="+504 9988-7766",
            bank_name="Banco Atlántida (HN)",
            bank_account_masked="****-7710",
            bank_currency="HNL",
            sworn_originality=True,
            available_earnings_usd=890.00,
            pending_escrow_usd=1032.00,
        )
        profile_elena = MangalaProfile(
            user_id=user_elena.id,
            pen_name="@elena_gt",
            display_name="Elena Morales",
            creator_role="ESCRITOR",
            country_code="GT",
            bio="Novelista ligera y guionista de fantasía histórica mesoamericana.",
            phone_sms_verified="+502 5544-3322",
            bank_name="Banco Industrial (GT)",
            bank_account_masked="****-1904",
            bank_currency="GTQ",
            sworn_originality=True,
            available_earnings_usd=310.00,
            pending_escrow_usd=0.0,
        )
        profile_sofia = MangalaProfile(
            user_id=user_sofia.id,
            pen_name="@sofia_sv",
            display_name="Sofía Rivas",
            creator_role="ILUSTRADOR",
            country_code="SV",
            bio="Ilustradora de Webtoon Vertical y ciencia ficción centroamericana.",
            phone_sms_verified="+503 7788-9900",
            bank_name="Banco Agrícola (SV)",
            bank_account_masked="****-6623",
            bank_currency="USD",
            sworn_originality=True,
            available_earnings_usd=195.00,
            pending_escrow_usd=0.0,
        )
        session.add_all([profile_prueba, profile_carlos, profile_elena, profile_sofia])
        session.commit()
        for p in [profile_prueba, profile_carlos, profile_elena, profile_sofia]:
            session.refresh(p)

        # ======================================================================
        # 5. OBRAS DEL CATÁLOGO Y DEL TORNEO MENSUAL (works + work_tags)
        # ======================================================================
        work_nahual = Work(
            author_profile_id=profile_prueba.id,
            title="El Último Nahual",
            slug="el-ultimo-nahual",
            format="MANGA_COMIC",
            reading_dir="RTL",
            age_rating="PLUS_16",
            main_genre="Fantasía Mesoamericana / Acción",
            synopsis="En las ruinas de Copán, un joven descubre que el último guardián nahual vive en su sombra. Despertarlo puede salvar su pueblo o liberar un poder ancestral.",
            cover_url="/media/nahual_cover.webp",
            league="SERIALIZADOS",
            tournament_month="2026-11",
            verified_votes_count=418,
            verified_readers_count=512,
            average_rating=4.9,
            is_tournament_winner=True,
            boost_48h_active=True,
            hiatus_active=False,
            hiatus_return_note="15 de Noviembre · Cap. 6",
        )
        work_cronicas = Work(
            author_profile_id=profile_elena.id,
            title="Crónicas de Copán",
            slug="cronicas-de-copan",
            format="NOVELA_LIGERA",
            reading_dir="LTR",
            age_rating="PLUS_13",
            main_genre="Fantasía Histórica / Misterio",
            synopsis="Un escriba real descifra los glifos prohibidos de la Escalinata Jeroglífica antes del eclipse de obsidiana.",
            cover_url="/media/copan_cover.webp",
            league="SERIALIZADOS",
            tournament_month="2026-11",
            verified_votes_count=342,
            verified_readers_count=405,
            average_rating=4.8,
            is_tournament_winner=False,
            boost_48h_active=True,
        )
        work_jade = Work(
            author_profile_id=profile_sofia.id,
            title="Sombra de Jade",
            slug="sombra-de-jade",
            format="WEBTOON_VERTICAL",
            reading_dir="LTR",
            age_rating="PLUS_13",
            main_genre="Acción / Sobrenatural",
            synopsis="Cazadores de reliquias en San Salvador enfrentan espíritus ancestrales bajo la tormenta tropical.",
            cover_url="/media/jade_cover.webp",
            league="NOVATOS",
            tournament_month="2026-11",
            verified_votes_count=189,
            verified_readers_count=245,
            average_rating=4.7,
            is_tournament_winner=False,
            boost_48h_active=True,
        )
        work_morazan = Work(
            author_profile_id=profile_carlos.id,
            title="Ecos del Morazán (Joya Oculta)",
            slug="ecos-del-morazan",
            format="MANGA_COMIC",
            reading_dir="RTL",
            age_rating="PLUS_16",
            main_genre="Cyberpunk Centroamericano",
            synopsis="En una Tegucigalpa neo-industrial de 2089, mensajeros clandestinos protegen memorias cifradas en jade.",
            cover_url="/media/morazan_cover.webp",
            league="NOVATOS",
            tournament_month="2026-11",
            verified_votes_count=94,
            verified_readers_count=178,  # < 300 lecturas -> Aparece en Joyas Ocultas (M7)
            average_rating=4.9,
            is_tournament_winner=False,
            boost_48h_active=False,
        )
        session.add_all([work_nahual, work_cronicas, work_jade, work_morazan])
        session.commit()
        for w in [work_nahual, work_cronicas, work_jade, work_morazan]:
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
        session.commit()

        # ======================================================================
        # 6. CAPÍTULOS Y 18 PÁGINAS WEBP CON EMBUDO DE RETENCIÓN (chapters + chapter_pages)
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
            ),
            Chapter(
                work_id=work_nahual.id,
                chapter_number=2,
                title="Pacto de Obsidiana",
                requires_tokens=False,
                token_cost=0,
                novel_content_md="El cuchillo ritual reflejó el rostro del joven aprendiz bajo la lluvia de la selva...",
                sha256_authorship_seal="4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a",
            ),
            Chapter(
                work_id=work_nahual.id,
                chapter_number=3,
                title="Sombra del Jaguar",
                requires_tokens=False,
                token_cost=0,
                novel_content_md="Entre los árboles de ceiba, dos pupilas color jade ardieron en silencio...",
                sha256_authorship_seal="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            ),
            Chapter(
                work_id=work_nahual.id,
                chapter_number=4,
                title="Eclipse sobre el Altar Q (Estreno Torneo)",
                requires_tokens=True,
                token_cost=15,
                novel_content_md="Los dieciséis gobernantes tallados en la piedra del Altar Q parecieron girar hacia el eclipse...",
                sha256_authorship_seal="7d865e959b2466918c9863afca942d0fb89d7c9ac0c99bafc3749504ded97730",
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
        # 8. PAQUETES DE TOKENS, BILLETERA, PRE-ORDEN Y MERCH OFICIAL (M10, M4, W6)
        # ======================================================================
        packages = [
            TokenPackage(
                code="STARTER_60",
                name="Paquete Inicial — 60 Tokens",
                base_tokens=60,
                bonus_tokens=0,
                price_usd=1.99,
                price_hnl=49.25,
            ),
            TokenPackage(
                code="POPULAR_200",
                name="Paquete Popular — 200 Tokens (+20 Bono)",
                base_tokens=200,
                bonus_tokens=20,
                price_usd=4.99,
                price_hnl=123.50,
            ),
            TokenPackage(
                code="PRO_500",
                name="Cofre Mangala — 500 Tokens (+80 Bono)",
                base_tokens=500,
                bonus_tokens=80,
                price_usd=9.99,
                price_hnl=247.25,
            ),
        ]
        session.add_all(packages)

        presale = PresaleCampaign(
            work_id=work_nahual.id,
            edition_title="Tomo Físico Ed. Coleccionista #1 — El Último Nahual (Papel Ahuesado 90g)",
            unit_price_usd=12.00,
            unit_price_hnl=297.00,
            goal_copies=100,
            reserved_copies=86,
            escrow_status="COLLECTING_IN_ESCROW",
            printing_partner="Imprenta Editorial Aliada — Tegucigalpa, HN",
        )
        session.add(presale)

        merch_list = [
            MerchItem(
                work_id=work_nahual.id,
                sku="ML-NAHUAL-TEE-01",
                name="Camiseta Oficial Balam / El Último Nahual (Algodón Peinado)",
                item_type="APPAREL",
                price_usd=18.00,
                price_hnl=445.50,
                stock_available=45,
                author_royalty_pct=30,
            ),
            MerchItem(
                work_id=work_nahual.id,
                sku="ML-NAHUAL-POSTER-01",
                name="Póster A3 Papel Arte — Eclipse sobre Copán",
                item_type="POSTER",
                price_usd=8.00,
                price_hnl=198.00,
                stock_available=80,
                author_royalty_pct=35,
            ),
            MerchItem(
                work_id=work_nahual.id,
                sku="ML-NAHUAL-VOL1-DIG",
                name="Tomo Digital Compilado #1 (Caps. 1–8 + Bocetos Inéditos)",
                item_type="DIGITAL_VOLUME",
                price_usd=4.99,
                price_hnl=123.50,
                token_price=120,
                stock_available=9999,
                author_royalty_pct=70,
            ),
        ]
        session.add_all(merch_list)
        session.commit()

        # ======================================================================
        # 9. HISTORIAL FINANCIERO, TELEMETRÍA, VOTOS Y PASAPORTE DEL USUARIO 'prueba'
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

        # Capítulos desbloqueados por 'prueba'
        session.add(
            ChapterUnlock(
                user_id=user_prueba.id,
                chapter_id=chapters[3].id,
                tokens_paid=15,
            )
        )

        # Telemetría Proof-of-Read aprobada para 'prueba'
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

        # Voto verificado y reseñas (con y sin Spoiler-Blur para M7)
        session.add_all(
            [
                TournamentVote(
                    user_id=user_prueba.id,
                    work_id=work_nahual.id,
                    chapter_id=chapters[3].id,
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
                    stars=5.0,
                    review_text="Cuando el jaguar revela que el verdadero sello estaba bajo la estela del decimosexto rey quedé sin palabras.",
                    has_spoilers=True,
                    tip_tokens=0,
                    likes_count=19,
                ),
            ]
        )

        # Orden de compra #ML-84920 y detalle (M10)
        order_demo = CommerceOrder(
            user_id=user_prueba.id,
            receipt_folio="#ML-84920",
            order_category="WINNER_PRESALE",
            payment_method="CARD_HN",
            subtotal_usd=30.00,
            shipping_usd=3.50,
            total_usd=33.50,
            total_hnl=829.13,
            tokens_added=0,
            delivery_city="Tegucigalpa, F.M., Honduras",
            escrow_status="HELD_ESCROW",
        )
        session.add(order_demo)
        session.commit()
        session.refresh(order_demo)

        session.add_all(
            [
                CommerceOrderItem(
                    order_id=order_demo.id,
                    item_type="PRESALE_BOOK",
                    description="Pre-orden Tomo Físico #1 — El Último Nahual (Copia #86/100 en Balam Escrow)",
                    quantity=1,
                    unit_price_usd=12.00,
                ),
                CommerceOrderItem(
                    order_id=order_demo.id,
                    item_type="MERCH_ITEM",
                    description="Camiseta Oficial Balam / El Último Nahual (Talla M)",
                    quantity=1,
                    unit_price_usd=18.00,
                ),
            ]
        )

        # Retiro bancario de ejemplo para W6 (#ML-HN-42850)
        session.add(
            CreatorPayoutWithdrawal(
                mangala_profile_id=profile_prueba.id,
                withdrawal_folio="#ML-HN-42850",
                amount_usd=250.00,
                amount_hnl=6187.50,
                bank_name="Banco Atlántida (HN)",
                bank_account_masked="****-4821",
                status="COMPLETED",
            )
        )

        # Pasaporte Lector (Top 4 Favoritas + Medallas en M8 + Descargas AES-256 en M11)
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
        session.commit()
