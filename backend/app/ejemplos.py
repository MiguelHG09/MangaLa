"""
Obras de ejemplo del catálogo: las que se ven en la App, la web, la landing y la demo.

- *Cenizas de Copán* (@laura_dibuja con @diego_guion): la historia del pitch (app/demo_pitch.py), Liga Novatos.
- *No llegues tarde* (@lili): novela ligera de romance juvenil, Liga Serializados.
- *El Último León de Montaña* (@prueba_hn): manga de aventura, Liga Serializados. Es la obra del Estudio de `prueba`.

Las portadas reales están en app/ejemplos_media/ y se copian a /media/ejemplos/ al arrancar (demo_media.py);
las páginas de los mangas se arman con recortes de su portada y dicen "página de ejemplo".

Las obras de ejemplo anteriores (El Último Nahual, Crónicas de Copán, Sombra de Jade, Ecos del Morazán,
La Leyenda del Cadejo Negro y Luz de Lempira) se OCULTAN (SUSPENDED, con su registro en la bitácora editorial)
en lugar de borrarse: tienen ventas, votos y ganancias en libros contables de solo inserción. Ya no salen
en el catálogo, el torneo ni la landing, y se pueden volver a publicar con "restaurar".

Uso (en el Raspberry Pi, o en tu PC con docker compose):
    docker compose exec backend python -m app.ejemplos aplicar      # crea o actualiza las 3 y oculta las anteriores
    docker compose exec backend python -m app.ejemplos restaurar    # vuelve a publicar las anteriores

En una base nueva se aplica solo al sembrar. Las pruebas del backend (MANGALA_SEED_FIXTURES=1) siguen usando
las obras anteriores como datos de prueba. Se puede repetir sin duplicar nada.
"""
import sys
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

from sqlmodel import Session, select

from . import demo_pitch, finance, torneo
from .auth import hash_password
from .database import contrasena_semilla, engine
from .models import (
    Category,
    Chapter,
    ChapterPage,
    CreatorEarning,
    EditorialModerationLog,
    GlossaryTerm,
    MangalaProfile,
    MerchItem,
    PageComment,
    ReadingTelemetry,
    SecurityAuditLog,
    Tag,
    TournamentEdition,
    TournamentEnrollment,
    TournamentVote,
    User,
    UserTopFavorite,
    Work,
)

MEDIA_PREFIX = "/media/ejemplos"
OLD_SLUGS = ["el-ultimo-nahual", "cronicas-de-copan", "sombra-de-jade", "ecos-del-morazan",
             "la-leyenda-del-cadejo-negro", "luz-de-lempira"]
HIDE_REASON = ("Catálogo de ejemplo nuevo: esta obra de ejemplo anterior se oculta sin borrarla "
               "(python -m app.ejemplos restaurar la vuelve a publicar).")
RESTORE_REASON = "Se restaura la obra de ejemplo anterior (python -m app.ejemplos restaurar)."
SERIALIZADOS_SLUG = "torneo-2026-11-serializados"

CATEGORIES = [
    ("romance-juvenil", "Romance Juvenil", "Historias de amor, amistad y vida escolar."),
    ("aventura-y-naturaleza", "Aventura y Naturaleza", "Viajes, animales y bosques de Centroamérica."),
]
TAGS = [("#Romance", "Romance", "THEME"), ("#VidaEscolar", "Vida escolar", "MOOD"),
        ("#Aventura", "Aventura", "THEME"), ("#Naturaleza", "Naturaleza", "THEME"), ("#Honduras", "Honduras", "REGION")]

LEON = {
    "slug": "el-ultimo-leon-de-montana",
    "title": "El Último León de Montaña",
    "cover": "ultimo_leon_de_montana.webp",
    "format": "MANGA_COMIC", "reading_dir": "RTL", "age_rating": "ATP",
    "category": "aventura-y-naturaleza", "tags": ["#Aventura", "#Naturaleza", "#Honduras"],
    "synopsis": ("Cuando el humo cubre la montaña de Celaque, Tulín, el último cachorro de puma, pierde el rastro de "
                 "su madre. Para encontrarla tendrá que cruzar ríos, cafetales y pueblos con la ayuda de Ixchel, una "
                 "niña que sabe escuchar a los animales. Una aventura sobre el bosque hondureño y quienes todavía lo cuidan."),
    "chapters": [(1, "Humo sobre Celaque", False), (2, "El río que no se cruza", False),
                 (3, "La niña que escucha", False), (4, "Huellas en el cafetal", True)],
    "pages": 8, "last_pages": 12,
    # Embudo del último capítulo (W3): la caída está en la página 8.
    "retention": [100, 99, 97, 96, 95, 93, 91, 78, 76, 75, 74, 73],
    "drop_page": 8, "drop_note": "Aquí se va el 13 % de los lectores: la página tiene mucho texto para leer en el celular.",
    "glossary": [(1, "Celaque", "La montaña más alta de Honduras, en Lempira. Ahí vive la manada de Tulín."),
                 (1, "Tulín", "El último cachorro de puma (león de montaña) de Celaque."),
                 (3, "Ixchel", "Niña de Gracias que entiende lo que dicen los animales del bosque.")],
    "stats": {"votes": 268, "readers": 340, "retention": 86.0, "rating": 4.7, "editorial": 88.0},
    "reviews": [("marco_lector", 5.0, "Tulín me rompió el corazón en la página del río. ¡Que salga pronto el capítulo 4!", False),
                ("rebeca", 4.5, "Los dibujos del bosque de Celaque se sienten de verdad. Ideal para leer con mis hermanos.", False),
                ("elena_gt", 4.5, "Una aventura sencilla y muy bien contada. Ixchel es la mejor.", False)],
    "earnings": {"unlocks": 140, "tips": 30},
}

NO_LLEGUES = {
    "slug": "no-llegues-tarde",
    "title": "No llegues tarde",
    "cover": "no_llegues_tarde.webp",
    "format": "NOVELA_LIGERA", "reading_dir": "LTR", "age_rating": "ATP",
    "category": "romance-juvenil", "tags": ["#Romance", "#VidaEscolar", "#Honduras"],
    "synopsis": ("Valeria nunca pierde el bus de las 6:42; Mateo nunca lo alcanza a tiempo. Una semana de exámenes, "
                 "una carrera de relevos y una promesa en la puerta del bus cambian lo que significa llegar a tiempo. "
                 "Romance juvenil en Tegucigalpa."),
    "chapters": [(1, "Las 6:42", False), (2, "Tres cuadras de ventaja", False), (3, "La carrera del viernes", False)],
    "texts": {
        1: """El bus de las 6:42 sale de la colonia Kennedy aunque nadie esté listo. Valeria lo sabe porque lleva tres años subiendo primero, con la mochila roja cruzada y los audífonos sin música, solo para no tener que saludar.

Mateo, en cambio, llega siempre cuando el motor ya está encendido. Corre las últimas dos cuadras con la sudadera azul abierta, el pan con frijoles en la mano y una disculpa que el chofer ya se sabe de memoria.

![Valeria y Mateo corren hacia el bus de las 6:42](/media/ejemplos/no_llegues_tarde.webp)

—Un día te va a dejar —le dijo Valeria el lunes, sin quitarse los audífonos.

—Un día —respondió él, sentándose a su lado como si el asiento siempre hubiera sido suyo— me vas a esperar.

Ella no contestó. Pero el martes, cuando el chofer metió primera, Valeria se levantó, caminó hasta la puerta y pidió un minuto. Uno solo. Mateo dobló la esquina a los cincuenta segundos.

—No llegues tarde —le dijo ella cuando él se dejó caer en el asiento, sin aire.

Fue la primera vez que él no supo qué responder.""",
        2: """El miércoles hubo examen de Química y Mateo llegó a tiempo. Nadie en el bus lo podía creer: ni el chofer, ni las señoras del mercado, ni Valeria, que lo miró por encima del cuaderno como si fuera un truco.

—Puse tres alarmas —explicó él—. Y le pedí a mi abuela que me tirara agua si no me levantaba.

—¿Y te tiró?

—Dos veces.

Valeria se rió tan fuerte que tuvo que taparse la cara con el libro. Mateo descubrió entonces que hacerla reír era más difícil que llegar temprano, y mucho mejor.

En el recreo repasaron juntos. Ella le explicó los enlaces covalentes con dibujos de personas tomadas de la mano; él dijo que así cualquiera aprendía. A la salida, el entrenador de atletismo pegó una hoja en la puerta: «Carrera intercolegial, viernes 7:00 a. m. Se necesita un relevo».

Mateo puso su nombre sin pensarlo. Valeria, que nunca corría, puso el suyo debajo.""",
        3: """El viernes amaneció con neblina sobre el estadio. Valeria llevaba la mochila roja aunque no la iba a usar, y Mateo, por primera vez en su vida, había llegado antes que ella.

—¿Ves? —le dijo, señalando el reloj—. Puedo.

—Nadie dudaba de tus piernas —respondió ella—. Dudábamos de tu despertador.

Les tocó el último tramo. Él corría primero; ella recibía el testigo y cerraba. Cuando sonó el disparo, Mateo salió como si lo persiguiera el bus de las 6:42, y en la curva final estiró la mano hacia ella.

Valeria no tomó el testigo de inmediato. Por medio segundo le tomó la mano completa, y los dos corrieron juntos los últimos pasos de la zona de cambio, riéndose, con las flores de los macuelizos cayendo sobre la pista.

Llegaron terceros. Nadie en el equipo entendió por qué celebraban como si hubieran ganado.

—Llegaste a tiempo —dijo ella, todavía sin aire.

—Tú me esperaste —respondió él.

Y esta vez fue ella la que no supo qué contestar.""",
    },
    "glossary": [(1, "El bus de las 6:42", "La ruta que sale de la colonia Kennedy hacia el colegio. No espera a nadie."),
                 (1, "Valeria", "Sube primero al bus desde hace tres años, con su mochila roja y los audífonos sin música."),
                 (1, "Mateo", "Llega siempre cuando el motor ya está encendido. Corre las últimas dos cuadras."),
                 (2, "El relevo", "La carrera intercolegial del viernes: Mateo corre primero y Valeria cierra.")],
    "stats": {"votes": 231, "readers": 302, "retention": 90.0, "rating": 4.8, "editorial": 84.0},
    "reviews": [("rebeca", 5.0, "Leí los tres capítulos en el bus. La carrera del viernes me hizo gritar.", False),
                ("marco_lector", 4.5, "Mateo soy yo con las alarmas. Muy bien escrita.", False),
                ("carlos_hn", 5.0, "Cuando ella le toma la mano en el relevo… no estaba listo.", True),
                ("sofia_sv", 4.5, "La escena del bus de las 6:42 es perfecta para empezar.", False)],
    "earnings": {"unlocks": 0, "tips": 45},
}


# Tienda oficial de cada obra (M4, HU-19): sku, nombre, tipo, precio en USD, existencias.
MERCH = {
    "cenizas-de-copan": [("EJ-CENIZAS-CAMISETA", "Camiseta Balam de Copán", "APPAREL", 18.0, 40),
                         ("EJ-CENIZAS-POSTER", "Póster Cenizas de Copán (A3)", "POSTER", 7.5, 60)],
    "el-ultimo-leon-de-montana": [("EJ-LEON-PELUCHE", "Peluche de Tulín", "COLLECTIBLE", 14.0, 30),
                                  ("EJ-LEON-POSTER", "Póster El Último León de Montaña (A3)", "POSTER", 6.0, 80)],
    "no-llegues-tarde": [("EJ-NOLLEGUES-SEPARADORES", "Separadores No llegues tarde (set de 3)", "POSTER", 3.5, 100),
                         ("EJ-NOLLEGUES-BOLSO", "Bolso rojo de Valeria", "APPAREL", 16.0, 25)],
}


def _tienda(session: Session, work: Work) -> None:
    for sku, name, kind, price, stock in MERCH.get(work.slug, []):
        if not session.exec(select(MerchItem).where(MerchItem.sku == sku)).first():
            session.add(MerchItem(work_id=work.id, sku=sku, name=name, item_type=kind, price_usd=price,
                                  stock_available=stock, author_royalty_pct=30, is_active=True))


# Comentarios de página (HU-20) para que el lector no se vea vacío: (usuario, capítulo, página, texto, spoiler).
COMENTARIOS = {
    "el-ultimo-leon-de-montana": [
        ("rebeca", 1, 1, "Ese humo sobre Celaque se siente real. Así se ve la montaña en verano.", False),
        ("joven_lector", 1, 3, "Tulín es demasiado tierno, lo quiero de peluche.", False),
        ("carlos_hn", 1, 8, "Ixchel sí encuentra a la mamá de Tulín, pero en el cafetal y no en el río.", True),
    ],
    "cenizas-de-copan": [
        ("rebeca", 1, 1, "El rojo de la guacamaya en esta página, qué belleza.", False),
        ("elena_gt", 1, 2, "Me encanta que salga Copán tal como es.", False),
        ("carlos_hn", 1, 4, "La niña es la heredera del último rey y por eso escucha la ceniza.", True),
    ],
    "no-llegues-tarde": [
        ("rebeca", 1, 1, "Yo también tomaba el bus de las 6:42. Me sentí en casa.", False),
        ("joven_lector", 1, 1, "Mateo llega tarde a propósito para sentarse con ella.", True),
    ],
}


def _comentarios(session: Session, work: Work) -> None:
    now = datetime.utcnow()
    for hours, (username, number, page, text, spoiler) in enumerate(COMENTARIOS.get(work.slug, []), start=1):
        user = session.exec(select(User).where(User.username == username)).first()
        chapter = session.exec(select(Chapter).where(Chapter.work_id == work.id, Chapter.chapter_number == number)).first()
        if not user or not chapter:
            continue
        exists = session.exec(select(PageComment.id).where(PageComment.user_id == user.id, PageComment.chapter_id == chapter.id,
                                                           PageComment.text == text)).first()
        if not exists:
            session.add(PageComment(user_id=user.id, chapter_id=chapter.id, page_number=page, text=text,
                                    has_spoilers=spoiler, created_at=now - timedelta(hours=hours * 5)))


def _category(session: Session, slug: str) -> Category:
    category = session.exec(select(Category).where(Category.slug == slug)).first()
    if not category:
        name, description = next((n, d) for s, n, d in CATEGORIES if s == slug)
        category = Category(slug=slug, name=name, description=description, is_active=True, sort_order=20)
        session.add(category)
        session.flush()
    return category


def _ensure_tags(session: Session) -> None:
    for slug, name, kind in TAGS:
        if not session.exec(select(Tag).where(Tag.slug == slug)).first():
            session.add(Tag(slug=slug, display_name=name, tag_type=kind, is_active=True))
    session.flush()


def _obra(session: Session, spec: dict, author: MangalaProfile) -> tuple:
    """Crea o actualiza una obra de ejemplo con sus capítulos, páginas y glosario. Devuelve (obra, capítulos)."""
    now = datetime.utcnow()
    slug = spec["slug"]
    category = _category(session, spec["category"])
    work = session.exec(select(Work).where(Work.slug == slug)).first()
    if not work:
        work = Work(author_profile_id=author.id, category_id=category.id, title=spec["title"], slug=slug,
                    published_at=now - timedelta(days=20))
        session.add(work)
        session.flush()
    work.author_profile_id, work.category_id, work.title = author.id, category.id, spec["title"]
    work.format, work.reading_dir, work.age_rating = spec["format"], spec["reading_dir"], spec["age_rating"]
    work.publication_status, work.moderation_status = "ONGOING", "PUBLISHED"
    work.synopsis, work.cover_url = spec["synopsis"], f"{MEDIA_PREFIX}/{spec['cover']}"
    work.boost_48h_active, work.hiatus_active, work.is_tournament_winner = True, False, False
    work.verified_votes_count, work.verified_readers_count = spec["stats"]["votes"], spec["stats"]["readers"]
    session.add(work)
    demo_pitch._tags(session, None, work.id, spec["tags"])

    chapters: Dict[int, Chapter] = {}
    last_number = spec["chapters"][-1][0]
    for number, title, paid in spec["chapters"]:
        chapter = session.exec(select(Chapter).where(Chapter.work_id == work.id, Chapter.chapter_number == number)).first()
        if not chapter:
            chapter = Chapter(work_id=work.id, chapter_number=number, title=title,
                              published_at=now - timedelta(days=20 - number * 4))
            session.add(chapter)
            session.flush()
        chapter.title, chapter.requires_tokens = title, paid
        chapter.token_cost = 15 if paid else 0
        chapter.fast_pass_until = now + timedelta(days=5) if paid else None
        chapter.moderation_status = "PUBLISHED"
        chapter.novel_content_md = spec.get("texts", {}).get(number, "")
        chapter.sha256_authorship_seal = demo_pitch._seal(slug, number)
        session.add(chapter)
        chapters[number] = chapter
        if spec["format"] == "NOVELA_LIGERA":
            continue
        count = spec["last_pages"] if number == last_number else spec["pages"]
        existing = {p.page_number: p for p in session.exec(select(ChapterPage).where(ChapterPage.chapter_id == chapter.id)).all()}
        for n in range(1, count + 1):
            page = existing.get(n) or ChapterPage(chapter_id=chapter.id, page_number=n, image_webp_url="")
            page.image_webp_url = f"{MEDIA_PREFIX}/{slug}_c{number}_p{n:02d}.webp"
            page.width_px, page.height_px, page.file_size_kb = 800, 1280, 180 + n * 3
            latest = number == last_number
            page.retention_pct = spec["retention"][n - 1] if latest else max(80, 100 - n * 2)
            page.has_double_spread_warning = False
            page.drop_alert_note = spec["drop_note"] if latest and n == spec["drop_page"] else None
            session.add(page)

    for min_chapter, term, definition in spec["glossary"]:
        if not session.exec(select(GlossaryTerm).where(GlossaryTerm.work_id == work.id, GlossaryTerm.term == term)).first():
            session.add(GlossaryTerm(work_id=work.id, min_chapter_number=min_chapter, term=term, definition=definition))
    return work, chapters


def _serializados(session: Session, admin_id: Optional[int]) -> TournamentEdition:
    """El torneo Serializados activo del mes (o uno nuevo). Si tenía como ganadora una obra anterior, se limpia."""
    now = datetime.utcnow()
    tournament = session.exec(
        select(TournamentEdition).where(TournamentEdition.league == "SERIALIZADOS", TournamentEdition.status == "ACTIVE",
                                        TournamentEdition.ends_at > now)
        .order_by(TournamentEdition.ends_at.desc())
    ).first()
    if not tournament:
        months = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre",
                  "Octubre", "Noviembre", "Diciembre"]
        tournament = TournamentEdition(
            name=f"Torneo Mensual {months[now.month - 1]} {now.year} — Liga Serializados",
            slug=f"ejemplos-serializados-{now:%Y-%m}", league="SERIALIZADOS", format="ALL",
            starts_at=now - timedelta(days=10), ends_at=now + timedelta(days=20), genre_freeze_at=now + timedelta(days=13),
            status="ACTIVE", min_verified_readers=30, proof_min_scroll_pct=75, proof_min_seconds=45,
            presale_goal_copies=100,
            prize_description="Financiamiento de Pre-orden Física (100 copias en Balam Escrow) + Línea de Merch Oficial",
            created_by_admin_id=admin_id,
        )
        session.add(tournament)
        session.flush()
    if tournament.winner_work_id:
        winner = session.get(Work, tournament.winner_work_id)
        if winner and winner.slug in OLD_SLUGS:
            tournament.winner_work_id = None
            session.add(tournament)
    return tournament


def _inscribir(session: Session, tournament: TournamentEdition, work: Work, stats: dict) -> None:
    enrollment = session.exec(select(TournamentEnrollment).where(TournamentEnrollment.tournament_id == tournament.id,
                                                                 TournamentEnrollment.work_id == work.id)).first()
    if not enrollment:
        enrollment = TournamentEnrollment(tournament_id=tournament.id, work_id=work.id,
                                          enrolled_at=datetime.utcnow() - timedelta(days=9))
    enrollment.verified_votes, enrollment.verified_readers = stats["votes"], stats["readers"]
    enrollment.retention_rate, enrollment.rating_avg = stats["retention"], stats["rating"]
    enrollment.editorial_score, enrollment.is_disqualified = stats["editorial"], False
    enrollment.is_winner, enrollment.final_rank = False, None
    session.add(enrollment)


def _resenas(session: Session, work: Work, chapter: Chapter, tournament: TournamentEdition, reviews: list) -> None:
    now = datetime.utcnow()
    for days, (username, stars, text, spoilers) in enumerate(reviews, start=2):
        user = session.exec(select(User).where(User.username == username)).first()
        if not user:
            continue
        exists = session.exec(select(TournamentVote.id).where(TournamentVote.user_id == user.id,
                                                              TournamentVote.work_id == work.id)).first()
        if exists:
            continue
        session.add(TournamentVote(user_id=user.id, work_id=work.id, chapter_id=chapter.id, tournament_id=tournament.id,
                                   stars=stars, review_text=text, has_spoilers=spoilers, views_at_vote=150 + days * 7,
                                   created_at=now - timedelta(days=days)))


def _ganancias(session: Session, work: Work, unlocks: int, tips: int) -> None:
    """Ganancias del mes para W6 (una sola vez: creator_earnings es de solo inserción)."""
    if session.exec(select(CreatorEarning.id).where(CreatorEarning.work_id == work.id)).first():
        return
    now = datetime.utcnow()
    token_usd = finance.config(session, "TOKEN_VALUE_USD")
    store = finance.channel_fee_pct(session, "PLAY_STORE")
    if unlocks:
        finance.record_earnings(session, work=work, source_type="CHAPTER_UNLOCK",
                                gross_usd=round(unlocks * finance.config(session, "CHAPTER_UNLOCK_TOKENS") * token_usd, 2),
                                store_fee_pct=store, platform_pct=finance.config(session, "PLATFORM_CHAPTER_FEE_PCT"),
                                available_at=now - timedelta(days=5))
    if tips:
        finance.record_earnings(session, work=work, source_type="TIP",
                                gross_usd=round(tips * finance.config(session, "SUGGESTED_TIP_TOKENS") * token_usd, 2),
                                store_fee_pct=store, platform_pct=finance.config(session, "PLATFORM_TIP_FEE_PCT"),
                                available_at=now - timedelta(days=2))


def _lectura(session: Session, username: str, chapter: Chapter, page: int, total: int, pct: float) -> None:
    """Deja a un lector a medio capítulo ("Seguir leyendo" en M2), si todavía no lo había leído."""
    user = session.exec(select(User).where(User.username == username)).first()
    if not user or session.exec(select(ReadingTelemetry.id).where(ReadingTelemetry.user_id == user.id,
                                                                   ReadingTelemetry.chapter_id == chapter.id)).first():
        return
    session.add(ReadingTelemetry(user_id=user.id, chapter_id=chapter.id, last_page_read=page, max_page_reached=page,
                                 total_pages=total, scroll_pct=pct, active_seconds=80, proof_of_read_ok=False,
                                 updated_at=datetime.utcnow() - timedelta(hours=5)))


def _favoritas_de_rebeca(session: Session, works: List[Work]) -> None:
    """El Top 4 de Rebeca (M8) pasa a ser las obras de ejemplo nuevas."""
    rebeca = session.exec(select(User).where(User.username == "rebeca")).first()
    if not rebeca:
        return
    wanted = {slot: work.id for slot, work in enumerate(works, start=1)}
    for fav in session.exec(select(UserTopFavorite).where(UserTopFavorite.user_id == rebeca.id)).all():
        if wanted.get(fav.rank_slot) == fav.work_id:
            wanted.pop(fav.rank_slot)
        else:
            session.delete(fav)
    session.flush()
    for slot, work_id in wanted.items():
        session.add(UserTopFavorite(user_id=rebeca.id, work_id=work_id, rank_slot=slot))


def _admin(session: Session) -> User:
    admin = session.exec(select(User).where(User.role == "SUPERADMIN").order_by(User.id)).first()
    if not admin:
        raise ValueError("No hay una cuenta SUPERADMIN: corre primero el arranque normal del backend.")
    return admin


def ocultar_anteriores(session: Session, admin: User) -> List[str]:
    """Oculta (SUSPENDED) las obras de ejemplo anteriores que sigan visibles. Devuelve sus títulos."""
    hidden = []
    for slug in OLD_SLUGS:
        work = session.exec(select(Work).where(Work.slug == slug)).first()
        if not work or work.moderation_status == "SUSPENDED":
            continue
        session.add(EditorialModerationLog(admin_user_id=admin.id, target_type="WORK", work_id=work.id,
                                           previous_status=work.moderation_status, new_status="SUSPENDED",
                                           reason=HIDE_REASON))
        work.moderation_status = "SUSPENDED"
        session.add(work)
        hidden.append(work.title)
    return hidden


def restaurar(session: Session) -> List[str]:
    """Vuelve a publicar (o a su estado anterior) las obras que ocultó ocultar_anteriores()."""
    admin = _admin(session)
    restored = []
    for slug in OLD_SLUGS:
        work = session.exec(select(Work).where(Work.slug == slug)).first()
        if not work or work.moderation_status != "SUSPENDED":
            continue
        log = session.exec(select(EditorialModerationLog).where(EditorialModerationLog.work_id == work.id)
                           .order_by(EditorialModerationLog.created_at.desc(), EditorialModerationLog.id.desc())).first()
        if not log or log.reason != HIDE_REASON:
            continue  # la suspendió el SuperAdmin por otro motivo: no se toca
        session.add(EditorialModerationLog(admin_user_id=admin.id, target_type="WORK", work_id=work.id,
                                           previous_status="SUSPENDED", new_status=log.previous_status,
                                           reason=RESTORE_REASON))
        work.moderation_status = log.previous_status
        session.add(work)
        restored.append(work.title)
    if restored:
        session.add(SecurityAuditLog(actor_user_id=admin.id, action="EXAMPLES_RESTORED", severity="INFO",
                                     details="Obras de ejemplo anteriores publicadas de nuevo: " + ", ".join(restored) + "."))
    return restored


def aplicar(session: Session) -> Dict[str, object]:
    """Crea o actualiza las 3 obras de ejemplo y oculta las anteriores. No hace commit."""
    admin = _admin(session)
    password_hash = hash_password(contrasena_semilla("SEED_DEMO_PASSWORD"))
    _ensure_tags(session)

    # 1. Cenizas de Copán: la historia del pitch. Si ya existe, solo cambia la portada y las páginas (no toca la fase).
    cenizas = session.exec(select(Work).where(Work.slug == demo_pitch.WORK_SLUG)).first()
    if not cenizas:
        demo_pitch.load(session, "torneo")
        session.flush()
        cenizas = session.exec(select(Work).where(Work.slug == demo_pitch.WORK_SLUG)).one()
    demo_pitch.aplicar_portada_y_paginas(session, cenizas)

    # 2. No llegues tarde, de @lili (cuenta de ejemplo nueva).
    lili_user = demo_pitch._user(session, password_hash, "lili", "lili@mangala.lat", "Lili Andrade", date(2004, 2, 14),
                                 "MANGALA", "Escribo romances que pasan en los buses y colegios de Tegucigalpa.")
    lili = demo_pitch._mangala(session, lili_user, "@lili", "ESCRITOR", "+50431002604", "2604", "ABIERTO_ILUSTRADOR",
                               "Escritora. Primera novela: No llegues tarde. Busco ilustradora para el tomo.", admin.id)
    no_llegues, ch_no_llegues = _obra(session, NO_LLEGUES, lili)

    # 3. El Último León de Montaña, de @prueba_hn (la cuenta del Estudio de demostración).
    prueba_user = session.exec(select(User).where(User.username == "prueba")).first()
    if not prueba_user:
        raise ValueError("Falta la cuenta 'prueba': corre primero el arranque normal del backend.")
    prueba = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == prueba_user.id)).first() or \
        demo_pitch._mangala(session, prueba_user, "@prueba_hn", "INTEGRAL", "+50431002610", "2610", "CERRADO",
                            "Cuenta de prueba del Estudio.", admin.id)
    leon, ch_leon = _obra(session, LEON, prueba)
    session.flush()

    # 4. Torneo Serializados, reseñas, ganancias y lecturas a medias.
    hidden = ocultar_anteriores(session, admin)
    tournament = _serializados(session, admin.id)
    for work, spec, chapters in ((leon, LEON, ch_leon), (no_llegues, NO_LLEGUES, ch_no_llegues)):
        _inscribir(session, tournament, work, spec["stats"])
        _resenas(session, work, chapters[1], tournament, spec["reviews"])
        _ganancias(session, work, spec["earnings"]["unlocks"], spec["earnings"]["tips"])
    for work in (cenizas, leon, no_llegues):
        _tienda(session, work)
        _comentarios(session, work)
    _lectura(session, "marco_lector", ch_leon[2], 5, LEON["pages"], 62.0)
    _lectura(session, "marco_lector", ch_no_llegues[2], 1, 1, 55.0)
    _favoritas_de_rebeca(session, [cenizas, leon, no_llegues])
    session.flush()
    torneo.actualizar_puntajes(session, tournament)
    for edition in session.exec(select(TournamentEdition).where(TournamentEdition.status == "ACTIVE")).all():
        torneo.actualizar_puntajes(session, edition)

    session.add(SecurityAuditLog(actor_user_id=admin.id, action="EXAMPLES_APPLIED", severity="INFO",
                                 details="Catálogo de ejemplo: Cenizas de Copán, No llegues tarde y El Último León de "
                                         "Montaña." + (f" Ocultas: {', '.join(hidden)}." if hidden else "")))
    return {"works": [cenizas.title, no_llegues.title, leon.title], "hidden": hidden, "tournament": tournament.name}


def main(argv: List[str]) -> None:
    action = (argv[1] if len(argv) > 1 else "aplicar").strip().lower()
    if action not in ("aplicar", "restaurar"):
        sys.exit("Uso: python -m app.ejemplos aplicar | restaurar")
    with Session(engine) as session:
        try:
            result = aplicar(session) if action == "aplicar" else {"restored": restaurar(session)}
        except ValueError as error:
            sys.exit(str(error))
        session.commit()
    from .demo_media import ensure_demo_media

    created = ensure_demo_media()
    if action == "aplicar":
        print(f"Obras de ejemplo listas: {', '.join(result['works'])} ({result['tournament']}).")
        print("Ocultas: " + (", ".join(result["hidden"]) if result["hidden"] else "ninguna (ya estaban ocultas)."))
    else:
        print("Publicadas de nuevo: " + (", ".join(result["restored"]) or "ninguna."))
    print(f"Imágenes de ejemplo creadas: {created}.")


if __name__ == "__main__":
    main(sys.argv)
