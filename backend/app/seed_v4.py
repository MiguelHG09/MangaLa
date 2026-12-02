"""
Siembra v4: completa los datos de ejemplo para TODO el producto (HU de Dev 1 y HU móviles).

Se ejecuta una sola vez, justo después de la siembra base de database.py, y la complementa
sin cambiar la historia que ya usan la web y la app (mismas cuentas, obras y montos):
- Perfiles con avatar, banner, redes y verificación de teléfono.
- Capítulos y páginas para todas las obras publicadas (antes solo El Último Nahual tenía).
- Fast-Pass, advertencias de contenido, estado de publicación y un One-Shot nuevo (Boost 48h).
- Torneo con puntaje 40/35/15/10 y datos antifraude en los votos.
- Comunidad: estanterías, seguidores, "me gusta", comentarios por página y un reporte abierto.
- Dinero: suscripciones, canal de venta, ganancias del autor y un tomo digital comprado.
Las imágenes (/media/...) las genera demo_media.py al arrancar.
"""
import hashlib
import secrets
from datetime import date, datetime, timedelta

from sqlmodel import Session, select

from .models import (
    AuthorFollow,
    Category,
    Chapter,
    ChapterPage,
    CommerceOrder,
    CommerceOrderItem,
    ContentReport,
    CreatorEarning,
    CuratedList,
    CuratedListReaction,
    DigitalVolume,
    GlossaryTerm,
    MangalaProfile,
    OfflineEncryptedDownload,
    PageComment,
    PhoneVerification,
    PlatformPricingConfig,
    PresaleCampaign,
    ReadingShelf,
    ReadingTelemetry,
    ReviewLike,
    SecurityAuditLog,
    SmartSplitContract,
    Subscription,
    TournamentEdition,
    TournamentEnrollment,
    TournamentVote,
    User,
    VolumePurchase,
    Work,
    WorkTag,
    Tag,
)

TOKEN_VALUE_USD = 0.025  # 1 Token ≈ $0.025 (Paquete Popular: 200 Tokens por $4.99)
APP_STORE_FEE_PCT = 15.0
WEB_GATEWAY_FEE_PCT = 3.5

CRONICAS_TEXTOS = [
    (
        "El escriba de la Escalinata",
        "La lluvia de Copán caía tibia sobre los peldaños de la Escalinata Jeroglífica cuando Itzel se arrodilló "
        "frente al glifo número sesenta y tres.\n\n"
        "—No deberías estar aquí después del ocaso —susurró el guardián del templo, sin apartar la vista del cielo.\n\n"
        "—Si no lo leo esta noche, mañana el eclipse lo borrará —respondió ella, rozando la piedra con los dedos.\n\n"
        "El glifo no hablaba de reyes ni de guerras. Hablaba de un escriba sin nombre que había escondido "
        "su propia historia entre las de los gobernantes, como quien deja una carta dentro de un libro ajeno.\n\n"
        "* * *\n\n"
        "Esa noche, en su choza de adobe, Itzel copió cada trazo en papel de amate. Al terminar, la vela se apagó "
        "sola y, por un instante, los trazos brillaron con un verde imposible.",
    ),
    (
        "Tinta de obsidiana",
        "El maestro Kan Balam guardaba la tinta sagrada en un cuenco de obsidiana que nadie más podía tocar.\n\n"
        "—La tinta recuerda quién la usa —advirtió—. Si escribes una mentira con ella, la mentira se vuelve piedra.\n\n"
        "Itzel mojó el pincel de todos modos. Necesitaba saber si el escriba sin nombre había mentido.\n\n"
        "Al primer trazo, el papel de amate se endureció bajo su mano. Al segundo, una voz antigua le preguntó "
        "su nombre. Al tercero, la voz pronunció el suyo antes de que ella pudiera responder.\n\n"
        "* * *\n\n"
        "Afuera, los guacamayos rojos callaron todos a la vez, como si la selva entera contuviera el aliento.",
    ),
    (
        "El eclipse de los dieciséis reyes",
        "Cuando la luna mordió el primer borde del sol, los dieciséis gobernantes tallados en el Altar Q parecieron "
        "girar las cabezas hacia la plaza.\n\n"
        "Itzel sostuvo el papel de amate contra el pecho. Ya no era papel: era una lámina delgada de piedra verde "
        "que latía como un corazón.\n\n"
        "—El escriba no mintió —dijo el guardián, ahora a su lado—. Escribió el nombre del decimoséptimo rey. "
        "El que nunca debió existir.\n\n"
        "La sombra del eclipse cubrió la ciudad. Y en la oscuridad, alguien empezó a subir la escalinata desde abajo, "
        "peldaño a peldaño, leyendo en voz alta los glifos que Itzel había copiado.",
    ),
    (
        "La voz bajo la escalinata (Estreno)",
        "Nadie en Copán recordaba haber construido el pasadizo que se abrió bajo el peldaño sesenta y tres.\n\n"
        "—Si bajas, ya no serás escriba —dijo el guardián—. Serás parte de la historia que copias.\n\n"
        "Itzel encendió una antorcha de copal y bajó.",
    ),
]


def _earning(session, profile_id, source, gross, channel_fee_pct, platform_pct, author_pct, split_pct, **refs):
    """Una fila del libro de ganancias del autor, con las comisiones en el orden del modelo de negocio."""
    store_fee = round(gross * channel_fee_pct / 100, 4)
    after_store = gross - store_fee
    platform_fee = round(after_store * platform_pct / 100, 4)
    author_pool = after_store * author_pct / 100
    session.add(
        CreatorEarning(
            mangala_profile_id=profile_id,
            source_type=source,
            gross_usd=round(gross * split_pct / 100, 4),
            store_fee_usd=round(store_fee * split_pct / 100, 4),
            platform_fee_usd=round(platform_fee * split_pct / 100, 4),
            split_pct=split_pct,
            net_usd=round(author_pool * split_pct / 100, 4),
            **refs,
        )
    )


def _pages(session, chapter, slug, count, width, height):
    for n in range(1, count + 1):
        session.add(
            ChapterPage(
                chapter_id=chapter.id,
                page_number=n,
                image_webp_url=f"/media/{slug}_c{chapter.chapter_number}_p{n:02d}.webp",
                width_px=width,
                height_px=height,
                file_size_kb=180 + n * 2,
                has_double_spread_warning=width > height,
                retention_pct=max(60, 100 - n * 2),
            )
        )


def _chapter(session, work, number, title, *, premiere=False, text="", seal_seed="", days_ago=10, fast_pass_days=None):
    now = datetime.utcnow()
    ch = Chapter(
        work_id=work.id,
        chapter_number=number,
        title=title,
        requires_tokens=premiere,
        token_cost=15 if premiere else 0,
        novel_content_md=text,
        sha256_authorship_seal=hashlib.sha256(f"{work.slug}:{number}:{seal_seed or title}".encode()).hexdigest(),
        moderation_status="PUBLISHED" if work.moderation_status == "PUBLISHED" else "IN_REVIEW",
        published_at=now - timedelta(days=days_ago),
        fast_pass_until=(now + timedelta(days=fast_pass_days)) if fast_pass_days is not None else None,
    )
    session.add(ch)
    session.commit()
    session.refresh(ch)
    return ch


def seed_v4(session: Session, hash_password, demo_password: str) -> None:
    now = datetime.utcnow()
    users = {u.username: u for u in session.exec(select(User)).all()}
    profiles = {p.pen_name: p for p in session.exec(select(MangalaProfile)).all()}
    works = {w.slug: w for w in session.exec(select(Work)).all()}
    tours = {t.league: t for t in session.exec(select(TournamentEdition)).all()}
    admin, prueba, carlos, elena, sofia, marco = (
        users[n] for n in ("admin", "prueba", "carlos_hn", "elena_gt", "sofia_sv", "marco_lector")
    )
    p_prueba, p_carlos, p_elena, p_sofia = (
        profiles[n] for n in ("@prueba_hn", "@carlos_hn", "@elena_gt", "@sofia_sv")
    )
    nahual, cronicas, jade, morazan, cadejo = (
        works[s]
        for s in ("el-ultimo-nahual", "cronicas-de-copan", "sombra-de-jade", "ecos-del-morazan", "la-leyenda-del-cadejo-negro")
    )

    # --------------------------------------------------------------------------
    # 1. Perfiles de lector (M8) y de Mangala (W2 / M9), teléfono verificado (HU-04)
    # --------------------------------------------------------------------------
    for user, bio in [
        (prueba, "Lectora y creadora. Fan del seinen mesoamericano y de las novelas de misterio."),
        (marco, "Lector verificado de San Pedro Sula. Cazador de joyas ocultas centroamericanas."),
        (carlos, "Autor y lector de terror folclórico."),
    ]:
        user.bio = bio
        user.avatar_url = f"/media/avatar_{user.username}.webp"
        user.banner_url = f"/media/banner_{user.username}.webp"
        session.add(user)
    prueba.reader_font_family = "SERIF"
    prueba.reader_line_height = 1.6

    for profile, collab, links in [
        (p_prueba, "ABIERTO_GUIONISTA", {"instagram": "@prueba.mangala", "web": "https://mangala.miguelhg09.workers.dev"}),
        (p_carlos, "ABIERTO_ILUSTRADOR", {"instagram": "@carlos.nahual", "tiktok": "@carlos_hn"}),
        (p_elena, "CERRADO", {"instagram": "@elena.copan"}),
        (p_sofia, "ABIERTO_GUIONISTA", {"tiktok": "@sofia.jade"}),
    ]:
        profile.collab_status = collab
        profile.social_links = links
        profile.avatar_url = f"/media/avatar_{profile.pen_name.lstrip('@')}.webp"
        profile.banner_url = f"/media/banner_{profile.pen_name.lstrip('@')}.webp"
        if profile.verification_status == "VERIFIED":
            profile.phone_verified_at = now - timedelta(days=30)
            session.add(
                PhoneVerification(
                    user_id=profile.user_id,
                    phone_e164=profile.phone_sms_verified.replace(" ", "").replace("-", ""),
                    code_hash=hashlib.sha256(secrets.token_hex(8).encode()).hexdigest(),
                    attempts=1,
                    expires_at=now - timedelta(days=30) + timedelta(minutes=10),
                    verified_at=now - timedelta(days=30),
                    created_at=now - timedelta(days=30),
                )
            )
        session.add(profile)
    # @sofia_sv tiene el KYC pendiente: su código OTP está enviado y aún no confirmado (SA5).
    session.add(
        PhoneVerification(
            user_id=p_sofia.user_id,
            phone_e164="+50377889900",
            code_hash=hashlib.sha256(secrets.token_hex(8).encode()).hexdigest(),
            attempts=0,
            expires_at=now + timedelta(minutes=10),
        )
    )

    # Cuenta menor de 16 años para demostrar el candado de edad (no ve obras +16).
    joven = User(
        username="joven_lector",
        email="joven.hn@mangala.lat",
        password_hash=hash_password(demo_password),
        full_name="Lector Joven (15 años)",
        birth_date=date(now.year - 15, 3, 10),
        is_over_16=False,
        country_code="HN",
        role="READER",
        status="ACTIVE",
        token_balance=40,
        bio="Me gustan las novelas ligeras de misterio.",
        created_at=now - timedelta(days=30),
    )
    session.add(joven)
    session.commit()
    session.refresh(joven)

    # --------------------------------------------------------------------------
    # 2. Obras: estado de publicación, advertencias (HU-19) y un One-Shot nuevo en Boost 48h (HU-18)
    # --------------------------------------------------------------------------
    warnings = {
        nahual.id: ["Violencia fantástica", "Temas sobrenaturales"],
        morazan.id: ["Violencia", "Lenguaje fuerte"],
        cadejo.id: ["Terror", "Violencia fantástica"],
    }
    for work in (nahual, cronicas, jade, morazan, cadejo):
        work.content_warnings = warnings.get(work.id, [])
        work.publication_status = "ONGOING"
        session.add(work)
    category_historica = session.exec(select(Category).where(Category.slug == "fantasia-historica")).first()
    lempira = Work(
        author_profile_id=p_elena.id,
        category_id=category_historica.id,
        title="Luz de Lempira",
        slug="luz-de-lempira",
        format="ONE_SHOT",
        reading_dir="LTR",
        age_rating="ATP",
        publication_status="COMPLETED",
        synopsis="Una historia corta sobre la última noche del cacique Lempira en el peñol de Cerquín, contada por una niña que guarda su lanza.",
        cover_url="/media/lempira_cover.webp",
        moderation_status="PUBLISHED",
        boost_48h_active=True,
        verified_votes_count=3,
        verified_readers_count=12,
        published_at=now - timedelta(hours=20),
    )
    session.add(lempira)
    session.commit()
    session.refresh(lempira)
    for slug in ("#Honduras", "#FolcloreCA"):
        tag = session.exec(select(Tag).where(Tag.slug == slug)).first()
        if tag:
            session.add(WorkTag(work_id=lempira.id, tag_id=tag.id))

    # --------------------------------------------------------------------------
    # 3. Capítulos y páginas para todas las obras (lector M5A / M5B) + Fast-Pass (HU-06, HU-08)
    # --------------------------------------------------------------------------
    nahual_chapters = {
        c.chapter_number: c for c in session.exec(select(Chapter).where(Chapter.work_id == nahual.id)).all()
    }
    for number in (1, 2, 3):
        _pages(session, nahual_chapters[number], "nahual", 8, 800, 1280)
    estreno = nahual_chapters[4]
    estreno.published_at = now - timedelta(days=2)
    estreno.fast_pass_until = now + timedelta(days=5)  # Se libera gratis 7 días después del estreno
    session.add(estreno)

    for i, (title, text) in enumerate(CRONICAS_TEXTOS, start=1):
        premiere = i == 4
        _chapter(
            session, cronicas, i, title, premiere=premiere, text=text,
            days_ago=1 if premiere else 16 - i * 3, fast_pass_days=6 if premiere else None,
        )

    for i, title in enumerate(["Reliquias bajo la tormenta", "El mercado de los espíritus", "Jade en el río Acelhuate"], start=1):
        ch = _chapter(session, jade, i, title, days_ago=12 - i * 3)
        _pages(session, ch, "jade", 5, 800, 2400)

    for i, title in enumerate(["Mensajero del año 2089", "Memorias cifradas"], start=1):
        ch = _chapter(session, morazan, i, title, days_ago=8 - i * 3)
        _pages(session, ch, "morazan", 6, 800, 1280)

    cadejo_ch1 = session.exec(select(Chapter).where(Chapter.work_id == cadejo.id, Chapter.chapter_number == 1)).first()
    _pages(session, cadejo_ch1, "cadejo", 6, 800, 1280)

    lempira_ch = _chapter(session, lempira, 1, "La última noche en Cerquín", days_ago=0)
    _pages(session, lempira_ch, "lempira", 10, 800, 1280)
    session.commit()

    # Glosario con fichas de personaje (imagen) — sin spoilers (min_chapter_number)
    session.add_all(
        [
            GlossaryTerm(
                work_id=nahual.id, min_chapter_number=1, term="Balam",
                definition="Joven aprendiz de Copán que comparte su sombra con el último jaguar nahual.",
                image_url="/media/glosario_balam.webp",
            ),
            GlossaryTerm(
                work_id=cronicas.id, min_chapter_number=1, term="Itzel",
                definition="Aprendiz de escriba que copia los glifos prohibidos de la Escalinata Jeroglífica.",
                image_url="/media/glosario_itzel.webp",
            ),
            GlossaryTerm(
                work_id=cronicas.id, min_chapter_number=2, term="Kan Balam",
                definition="Maestro escriba que custodia la tinta sagrada de obsidiana.",
            ),
        ]
    )

    # --------------------------------------------------------------------------
    # 4. Torneo: puntaje oficial 40 % votos + 35 % retención + 15 % rating + 10 % editorial (HU-21, HU-23)
    # --------------------------------------------------------------------------
    scores = {
        nahual.id: (88.6, 5.0, 92.0),
        cronicas.id: (83.0, 4.5, 85.0),
        jade.id: (76.5, 4.2, 80.0),
        morazan.id: (71.0, 4.0, 78.0),
    }
    for tour in tours.values():
        enrollments = session.exec(select(TournamentEnrollment).where(TournamentEnrollment.tournament_id == tour.id)).all()
        top_votes = max([e.verified_votes for e in enrollments] or [1])
        for e in enrollments:
            retention, rating, editorial = scores.get(e.work_id, (60.0, 3.5, 70.0))
            e.retention_rate, e.rating_avg, e.editorial_score = retention, rating, editorial
            e.final_score = round(
                0.40 * (e.verified_votes / top_votes * 100) + 0.35 * retention + 0.15 * (rating / 5 * 100) + 0.10 * editorial,
                2,
            )
            session.add(e)
    session.add(TournamentEnrollment(tournament_id=tours["NOVATOS"].id, work_id=lempira.id, verified_votes=3, verified_readers=12))

    # Votos existentes: datos antifraude (huella del dispositivo, IP y lecturas al votar → Cazatalentos)
    for vote, device, ip, views in [
        (session.exec(select(TournamentVote).where(TournamentVote.user_id == prueba.id)).first(), "and-7f3c19ab", "190.5.112.21", 87),
        (session.exec(select(TournamentVote).where(TournamentVote.user_id == carlos.id)).first(), "ios-22d81c07", "190.5.98.140", 140),
    ]:
        if vote:
            vote.device_fingerprint, vote.ip_address, vote.views_at_vote = device, ip, views
            session.add(vote)

    cronicas_ch = {c.chapter_number: c for c in session.exec(select(Chapter).where(Chapter.work_id == cronicas.id)).all()}
    jade_ch1 = session.exec(select(Chapter).where(Chapter.work_id == jade.id, Chapter.chapter_number == 1)).first()
    nahual_ch2 = nahual_chapters[2]
    session.add_all(
        [
            # Lecturas de marco: "Seguir leyendo" y Proof-of-Read para su voto
            ReadingTelemetry(user_id=marco.id, chapter_id=nahual_ch2.id, last_page_read=5, max_page_reached=5,
                             total_pages=8, scroll_pct=62.5, active_seconds=70, proof_of_read_ok=False),
            ReadingTelemetry(user_id=marco.id, chapter_id=cronicas_ch[3].id, last_page_read=1, max_page_reached=1,
                             total_pages=1, scroll_pct=100.0, active_seconds=210, proof_of_read_ok=True),
            ReadingTelemetry(user_id=joven.id, chapter_id=cronicas_ch[1].id, last_page_read=1, max_page_reached=1,
                             total_pages=1, scroll_pct=40.0, active_seconds=50, proof_of_read_ok=False),
            TournamentVote(
                user_id=marco.id, work_id=cronicas.id, chapter_id=cronicas_ch[3].id, tournament_id=tours["SERIALIZADOS"].id,
                stars=4.5, review_text="El cierre con el eclipse y el rey número diecisiete me dejó pensando toda la noche.",
                has_spoilers=False, tip_tokens=0, likes_count=8,
                device_fingerprint="and-51e0aa93", ip_address="181.115.60.12", views_at_vote=260,
            ),
            # Voto en cuarentena: misma huella de dispositivo que otra cuenta en minutos (revisión en SA5)
            TournamentVote(
                user_id=elena.id, work_id=jade.id, chapter_id=jade_ch1.id, tournament_id=tours["NOVATOS"].id,
                stars=5.0, review_text="", has_spoilers=False, tip_tokens=0,
                device_fingerprint="and-51e0aa93", ip_address="181.115.60.12", views_at_vote=240, is_quarantined=True,
            ),
        ]
    )
    session.commit()

    # --------------------------------------------------------------------------
    # 5. Comunidad: "me gusta", listas, estanterías, seguidores, comentarios y reportes (HU-20, HU-27–32)
    # --------------------------------------------------------------------------
    votes = {v.user_id: v for v in session.exec(select(TournamentVote).where(TournamentVote.review_text != "")).all()}
    curated = session.exec(select(CuratedList)).first()
    session.add_all(
        [
            ReviewLike(user_id=marco.id, vote_id=votes[prueba.id].id),
            ReviewLike(user_id=elena.id, vote_id=votes[prueba.id].id),
            ReviewLike(user_id=prueba.id, vote_id=votes[marco.id].id),
            CuratedListReaction(user_id=marco.id, list_id=curated.id, liked=True, saved=True),
            CuratedListReaction(user_id=elena.id, list_id=curated.id, liked=True, saved=False),
            ReadingShelf(user_id=prueba.id, work_id=nahual.id, shelf="READING"),
            ReadingShelf(user_id=prueba.id, work_id=cronicas.id, shelf="READING"),
            ReadingShelf(user_id=prueba.id, work_id=jade.id, shelf="COMPLETED"),
            ReadingShelf(user_id=prueba.id, work_id=lempira.id, shelf="TO_READ"),
            ReadingShelf(user_id=marco.id, work_id=nahual.id, shelf="READING"),
            ReadingShelf(user_id=marco.id, work_id=morazan.id, shelf="TO_READ"),
            ReadingShelf(user_id=joven.id, work_id=cronicas.id, shelf="READING"),
            AuthorFollow(follower_user_id=prueba.id, mangala_profile_id=p_carlos.id),
            AuthorFollow(follower_user_id=prueba.id, mangala_profile_id=p_elena.id),
            AuthorFollow(follower_user_id=marco.id, mangala_profile_id=p_prueba.id),
            AuthorFollow(follower_user_id=marco.id, mangala_profile_id=p_sofia.id),
            AuthorFollow(follower_user_id=joven.id, mangala_profile_id=p_elena.id),
            PageComment(user_id=marco.id, chapter_id=estreno.id, page_number=9,
                        text="¡Esa doble página del eclipse merece un póster!", likes_count=12),
            PageComment(user_id=carlos.id, chapter_id=estreno.id, page_number=9, has_spoilers=True,
                        text="Atentos a la estela del fondo: ahí está la pista del sello.", likes_count=5),
            PageComment(user_id=prueba.id, chapter_id=nahual_chapters[1].id, page_number=1,
                        text="Primera página y ya quiero saber qué hay detrás de esos ojos de jade."),
        ]
    )
    morazan_ch1 = session.exec(select(Chapter).where(Chapter.work_id == morazan.id, Chapter.chapter_number == 1)).first()
    comentario_spoiler = PageComment(
        user_id=elena.id, chapter_id=morazan_ch1.id, page_number=3,
        text="Al final el mensajero era el propio Morazán reencarnado.",
    )
    session.add(comentario_spoiler)
    session.commit()
    session.refresh(comentario_spoiler)
    session.add(
        ContentReport(
            reporter_user_id=marco.id, target_type="PAGE_COMMENT", target_id=comentario_spoiler.id,
            reason="SPOILER_SIN_MARCAR", details="Revela el giro final del capítulo sin aviso de spoiler.",
        )
    )

    # --------------------------------------------------------------------------
    # 6. Dinero: suscripciones (HU-11), canal de venta (HU-05), tomo digital (HU-33)
    #    y libro de ganancias del autor (HU-08, HU-09, HU-34)
    # --------------------------------------------------------------------------
    session.add_all(
        [
            Subscription(user_id=prueba.id, plan="PASE_LECTOR", status="ACTIVE", price_usd=2.99, sales_channel="PLAY_STORE",
                         started_at=now - timedelta(days=40), current_period_end=now + timedelta(days=20)),
            Subscription(user_id=marco.id, plan="PASE_LECTOR", status="ACTIVE", price_usd=2.99, sales_channel="WEB",
                         started_at=now - timedelta(days=12), current_period_end=now + timedelta(days=18)),
            Subscription(user_id=carlos.id, plan="MANGALA_PRO", status="ACTIVE", price_usd=4.99, sales_channel="WEB",
                         started_at=now - timedelta(days=60), current_period_end=now + timedelta(days=0, hours=30)),
            Subscription(user_id=elena.id, plan="PASE_LECTOR", status="EXPIRED", price_usd=2.99, sales_channel="APP_STORE",
                         started_at=now - timedelta(days=95), current_period_end=now - timedelta(days=35),
                         cancelled_at=now - timedelta(days=40)),
        ]
    )
    orders = {o.receipt_folio: o for o in session.exec(select(CommerceOrder)).all()}
    order_presale, order_tokens = orders["#ML-84920"], orders["#ML-84921"]
    order_presale.sales_channel, order_presale.store_fee_usd = "WEB", round(order_presale.total_usd * WEB_GATEWAY_FEE_PCT / 100, 2)
    order_tokens.sales_channel, order_tokens.store_fee_usd = "PLAY_STORE", round(order_tokens.total_usd * APP_STORE_FEE_PCT / 100, 2)
    session.add_all([order_presale, order_tokens])

    volume = DigitalVolume(
        work_id=nahual.id, volume_number=1, title="El Último Nahual — Tomo 1 (Caps. 1–4 + bocetos inéditos)",
        from_chapter=1, to_chapter=4, includes_extras=True, price_usd=4.99, token_price=120,
        cover_url="/media/nahual_tomo1_cover.webp",
    )
    order_volume = CommerceOrder(
        user_id=prueba.id, receipt_folio="#ML-84922", order_category="DIGITAL_VOLUME", payment_method="CARD_HN",
        subtotal_usd=4.99, total_usd=4.99, total_local=123.50, currency_code="HNL",
        sales_channel="WEB", store_fee_usd=round(4.99 * WEB_GATEWAY_FEE_PCT / 100, 2),
    )
    session.add_all([volume, order_volume])
    session.commit()
    session.refresh(volume)
    session.refresh(order_volume)
    session.add_all(
        [
            CommerceOrderItem(order_id=order_volume.id, item_type="DIGITAL_VOLUME", description=volume.title,
                              quantity=1, unit_price_usd=4.99),
            VolumePurchase(user_id=prueba.id, volume_id=volume.id, order_id=order_volume.id, price_usd=4.99),
            OfflineEncryptedDownload(user_id=prueba.id, chapter_id=nahual_chapters[2].id, volume_id=volume.id,
                                     aes256_key_fingerprint="AES256-GCM-4B227777-HN", file_size_mb=3.9),
        ]
    )

    # Ganancias del autor: El Último Nahual tiene Smart Split 50/50 (@prueba_hn + @elena_gt)
    split = session.exec(select(SmartSplitContract).where(SmartSplitContract.work_id == nahual.id)).first()
    reparto = [(split.primary_author_id, split.primary_share_pct), (split.collaborator_author_id, split.collaborator_share_pct)]
    presale = session.exec(select(PresaleCampaign).where(PresaleCampaign.work_id == nahual.id)).first()
    for profile_id, pct in reparto:
        # Capítulo de estreno (15 Tokens, compra en app): 15 % tienda, 30 % plataforma, 70 % autor
        _earning(session, profile_id, "CHAPTER_UNLOCK", 15 * TOKEN_VALUE_USD, APP_STORE_FEE_PCT, 30, 70, pct,
                 work_id=nahual.id, chapter_id=estreno.id, available_at=now - timedelta(days=1))
        # Propina (20 Tokens): 90 % autor / 10 % plataforma
        _earning(session, profile_id, "TIP", 20 * TOKEN_VALUE_USD, APP_STORE_FEE_PCT, 10, 90, pct,
                 work_id=nahual.id, chapter_id=estreno.id, available_at=now - timedelta(days=1))
        # Preventa física ($12, web): retenida en Balam Escrow hasta el cierre de la campaña
        _earning(session, profile_id, "PRESALE", 12.00, WEB_GATEWAY_FEE_PCT, 10, 90, pct,
                 work_id=nahual.id, order_id=order_presale.id, available_at=presale.closes_at or now + timedelta(days=20))
        # Camiseta oficial ($18, web): regalía del 30 % sobre el neto
        _earning(session, profile_id, "MERCH", 18.00, WEB_GATEWAY_FEE_PCT, 70, 30, pct,
                 work_id=nahual.id, order_id=order_presale.id, available_at=now - timedelta(days=1))
        # Tomo digital ($4.99, web): 70 % autor / 30 % plataforma
        _earning(session, profile_id, "DIGITAL_VOLUME", 4.99, WEB_GATEWAY_FEE_PCT, 30, 70, pct,
                 work_id=nahual.id, order_id=order_volume.id, available_at=now)

    # --------------------------------------------------------------------------
    # 7. Configuración económica nueva (SA4) y bitácora
    # --------------------------------------------------------------------------
    for key, value, unit, description in [
        ("TOKEN_VALUE_USD", TOKEN_VALUE_USD, "USD", "Valor de referencia de 1 Token para calcular regalías."),
        ("APP_STORE_FEE_PCT", APP_STORE_FEE_PCT, "PCT", "Comisión de App Store / Google Play (Small Business Program)."),
        ("WEB_GATEWAY_FEE_PCT", WEB_GATEWAY_FEE_PCT, "PCT", "Comisión aproximada de la pasarela de pago web."),
        ("WEB_TOPUP_BONUS_PCT", 10, "PCT", "Bonificación extra de Tokens al recargar desde la web."),
        ("MIN_PAYOUT_USD", 25, "USD", "Saldo neto mínimo para que el Mangala solicite un retiro."),
        ("VOTES_PER_MONTH", 10, "VOTES", "Votos verificados que cada lector puede emitir al mes."),
        ("PASS_EXTRA_VOTES", 3, "VOTES", "Votos extra al mes con el Pase MangaLa."),
        ("FAST_PASS_DAYS", 7, "DAYS", "Días que un capítulo de estreno queda bloqueado antes de liberarse gratis."),
        ("MANGALA_PRO_USD", 4.99, "USD", "Suscripción mensual Mangala Pro para autores."),
    ]:
        session.add(PlatformPricingConfig(config_key=key, numeric_value=value, unit=unit, description=description,
                                          updated_by_admin_id=admin.id))
    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id, action="SYSTEM_SEED_V4", target_user_id=admin.id, severity="INFO", ip_address="127.0.0.1",
            details="Esquema v4 (44 tablas, migraciones Alembic) sembrado con datos de ejemplo para todo el producto.",
        )
    )
    session.commit()

    # 8. Los saldos de ejemplo de los autores se crearon antes que el libro de ganancias:
    #    se agrega un 'SALDO_INICIAL' para que el saldo calculado (ganancias - retiros) sea el mismo.
    from .finance import reconcile_opening_balances

    reconcile_opening_balances(session)
    session.commit()
