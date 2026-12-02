"""
Historia del pitch: Laura, Rebeca y *Cenizas de Copán* (guion del pitch, versión 2).

Crea las cuentas y los datos que el guion necesita para mostrarse en la app, sin tocar a nadie más:

- @laura   Laura Mejía, 19 años, Tegucigalpa. Ilustradora (Mangala con KYC verificado), autora de
           *Cenizas de Copán*, su primera historia, que compite en la Liga Novatos.
- @rebeca  Rebeca Ortiz, 18 años, Tegucigalpa. Lectora con Pase MangaLa, tema OLED y Plumas.
           Descubrió *Cenizas de Copán* cuando tenía 12 lecturas, votó y le dejó propina a Laura.
- @diego   Diego Paz, guionista. Forma dupla con Laura (Smart Split 60/40).

Fases (se pueden repetir las veces que quieras, en cualquier orden):
    torneo    Antes de ganar: *Cenizas de Copán* va primera en la Liga Novatos (torneo activo).
    preventa  Después de ganar: torneo cerrado, *Cenizas* certificada y la preventa del tomo en 99/100.
              En vivo, Rebeca reserva la copia 100 (M10) y el SuperAdmin cierra la campaña (SA1) →
              "Meta alcanzada: se imprime el tomo". Volver a correr "preventa" regresa el contador a 99/100;
              las compras de los ensayos quedan como recibos de Rebeca (el dinero nunca se borra).

Uso (en el Raspberry Pi, o en tu PC con docker compose):
    docker compose exec backend python -m app.demo_pitch torneo
    docker compose exec backend python -m app.demo_pitch preventa

Las tres cuentas usan la contraseña de SEED_DEMO_PASSWORD (la misma de las demás cuentas de prueba).
Todo lo que hace queda en la bitácora (DEMO_PITCH_LOADED). Guía completa: docs/pitch/GUION_DEMO.md.
"""
import hashlib
import sys
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

from sqlmodel import Session, select

from . import finance, torneo
from .auth import calculate_is_over_16, hash_password
from .database import contrasena_semilla, engine
from .models import (
    Category,
    Chapter,
    ChapterPage,
    ChapterUnlock,
    CommerceOrderItem,
    CreatorEarning,
    GlossaryTerm,
    MangalaProfile,
    PhoneVerification,
    PresaleCampaign,
    ReadingTelemetry,
    SecurityAuditLog,
    SmartSplitContract,
    Subscription,
    Tag,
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

PHASES = ("torneo", "preventa")
WORK_SLUG = "cenizas-de-copan"
WORK_TITLE = "Cenizas de Copán"
PAGES_PER_CHAPTER = 10
# Portada real (app/ejemplos_media/) y páginas armadas con recortes de ella (demo_media.py).
COVER_URL = "/media/ejemplos/cenizas_de_copan.webp"
LATEST_CHAPTER_PAGES = 18
# Embudo del último capítulo (W3): la caída fuerte está en la página 9, como cuenta el pitch.
RETENTION = [100, 99, 98, 97, 95, 94, 93, 91, 72, 70, 69, 68, 67, 67, 66, 66, 65, 65]
CHAPTERS = [
    (1, "Lo que quedó del fuego", False),
    (2, "La estela que respira", False),
    (3, "Ceniza en los ojos", False),
    (4, "El escriba sin nombre", True),
    (5, "Donde duerme el jaguar", True),
]
GLOSSARY = [
    (1, "Ceniza sagrada", "Lo que queda de las ofrendas de copal. Quien la toca escucha a los antiguos."),
    (2, "Balam de Copán", "El jaguar guardián de la Gran Plaza. Solo aparece cuando una estela se rompe."),
    (4, "El escriba", "Un niño que copia glifos que todavía no existen."),
]


def _seal(*parts: object) -> str:
    return hashlib.sha256(":".join(str(p) for p in parts).encode()).hexdigest()


def _user(session: Session, password_hash: str, username: str, email: str, full_name: str, birth: date,
          role: str, bio: str, theme: str = "OLED") -> User:
    """Crea la cuenta si no existe. La fecha de nacimiento nunca se cambia después (es inmutable)."""
    user = session.exec(select(User).where(User.username == username)).first()
    if user and user.email != email:
        # Nunca tocar la cuenta de una persona real que ya usa ese nombre de usuario.
        raise ValueError(f"Ya existe una cuenta @{username} que no es de la historia del pitch ({user.email}). "
                         "No se cambió nada.")
    if not user:
        user = User(username=username, email=email, password_hash=password_hash, full_name=full_name,
                    birth_date=birth, is_over_16=calculate_is_over_16(birth), country_code="HN", role=role,
                    status="ACTIVE", token_balance=0, created_at=datetime.utcnow() - timedelta(days=60))
        session.add(user)
        session.flush()
    user.full_name, user.bio, user.status, user.reader_theme_pref = full_name, bio, "ACTIVE", theme
    user.avatar_url = f"/media/avatar_{username}.webp"
    user.banner_url = f"/media/banner_{username}.webp"
    if user.role != "SUPERADMIN":
        user.role = role
    session.add(user)
    return user


def _mangala(session: Session, user: User, pen_name: str, creator_role: str, phone: str, last4: str,
             collab: str, bio: str, admin_id: Optional[int]) -> MangalaProfile:
    now = datetime.utcnow()
    profile = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == user.id)).first()
    if not profile:
        profile = MangalaProfile(user_id=user.id, pen_name=pen_name, display_name=user.full_name,
                                 phone_sms_verified=phone, created_at=now - timedelta(days=40))
        session.add(profile)
        session.flush()
        session.add(PhoneVerification(user_id=user.id, phone_e164=phone, code_hash=_seal("demo", phone),
                                      attempts=1, expires_at=now - timedelta(days=40) + timedelta(minutes=10),
                                      verified_at=now - timedelta(days=40), created_at=now - timedelta(days=40)))
    profile.display_name, profile.creator_role, profile.bio = user.full_name, creator_role, bio
    profile.bank_name, profile.bank_account_masked, profile.bank_currency = "Banco Atlántida (HN)", f"****-{last4}", "HNL"
    profile.sworn_originality = True
    profile.phone_verified_at = profile.phone_verified_at or now - timedelta(days=40)
    profile.verification_status, profile.verified_by_admin_id = "VERIFIED", admin_id
    profile.verified_at = profile.verified_at or now - timedelta(days=38)
    profile.kyc_review_note = "Teléfono, cuenta y declaración jurada revisados."
    profile.collab_status, profile.open_to_collab = collab, collab != "CERRADO"
    profile.avatar_url = f"/media/avatar_{pen_name.lstrip('@')}.webp"
    profile.banner_url = f"/media/banner_{pen_name.lstrip('@')}.webp"
    session.add(profile)
    return profile


def _tags(session: Session, user_id: Optional[int], work_id: Optional[int], slugs: List[str]) -> None:
    for tag in session.exec(select(Tag).where(Tag.slug.in_(slugs))).all():
        if work_id and not session.exec(select(WorkTag).where(WorkTag.work_id == work_id, WorkTag.tag_id == tag.id)).first():
            session.add(WorkTag(work_id=work_id, tag_id=tag.id))
        if user_id and not session.exec(
            select(UserFavoriteTag).where(UserFavoriteTag.user_id == user_id, UserFavoriteTag.tag_id == tag.id)
        ).first():
            session.add(UserFavoriteTag(user_id=user_id, tag_id=tag.id))


def _page_url(chapter_number: int, page_number: int) -> str:
    return f"/media/ejemplos/{WORK_SLUG}_c{chapter_number}_p{page_number:02d}.webp"


def aplicar_portada_y_paginas(session: Session, work: Work) -> None:
    """Pone la portada real y las páginas de ejemplo nuevas sin tocar la fase del pitch (app/ejemplos.py)."""
    work.cover_url = COVER_URL
    session.add(work)
    for page, chapter in session.exec(select(ChapterPage, Chapter).where(ChapterPage.chapter_id == Chapter.id,
                                                                         Chapter.work_id == work.id)).all():
        page.image_webp_url = _page_url(chapter.chapter_number, page.page_number)
        session.add(page)


def _work(session: Session, laura: MangalaProfile, diego: MangalaProfile) -> tuple:
    now = datetime.utcnow()
    category = session.exec(select(Category).where(Category.slug == "fantasia-mesoamericana")).first() \
        or session.exec(select(Category).order_by(Category.id)).first()
    work = session.exec(select(Work).where(Work.slug == WORK_SLUG)).first()
    if not work:
        work = Work(author_profile_id=laura.id, category_id=category.id, title=WORK_TITLE, slug=WORK_SLUG,
                    published_at=now - timedelta(days=24))
        session.add(work)
        session.flush()
    work.format, work.reading_dir, work.age_rating = "MANGA_COMIC", "RTL", "PLUS_13"
    work.publication_status, work.moderation_status = "ONGOING", "PUBLISHED"
    work.synopsis = ("En Copán, una niña encuentra cenizas que todavía están calientes después de mil años. "
                     "Quien las toca escucha a los antiguos… y el jaguar de la Gran Plaza vuelve a despertar.")
    work.cover_url = COVER_URL
    work.boost_48h_active = True
    work.verified_votes_count, work.verified_readers_count = 312, 428
    work.hiatus_active = False
    session.add(work)
    _tags(session, None, work.id, ["#MitologíaMaya", "#Honduras", "#FantasíaOscura"])

    chapters: Dict[int, Chapter] = {}
    for number, title, paid in CHAPTERS:
        chapter = session.exec(select(Chapter).where(Chapter.work_id == work.id, Chapter.chapter_number == number)).first()
        if not chapter:
            chapter = Chapter(work_id=work.id, chapter_number=number, title=title,
                              published_at=now - timedelta(days=24 - number * 4))
            session.add(chapter)
            session.flush()
        chapter.title, chapter.requires_tokens = title, paid
        chapter.token_cost = 15 if paid else 0
        chapter.fast_pass_until = now + timedelta(days=4) if number == 5 else None
        chapter.moderation_status = "PUBLISHED"
        chapter.sha256_authorship_seal = _seal(WORK_SLUG, number)
        session.add(chapter)
        chapters[number] = chapter
        count = LATEST_CHAPTER_PAGES if number == CHAPTERS[-1][0] else PAGES_PER_CHAPTER
        existing = {p.page_number: p for p in session.exec(select(ChapterPage).where(ChapterPage.chapter_id == chapter.id)).all()}
        for n in range(1, count + 1):
            page = existing.get(n) or ChapterPage(chapter_id=chapter.id, page_number=n, image_webp_url="")
            page.image_webp_url = _page_url(number, n)
            page.width_px, page.height_px, page.file_size_kb = 800, 1280, 190 + n * 3
            page.retention_pct = RETENTION[n - 1] if count == LATEST_CHAPTER_PAGES else max(80, 100 - n * 2)
            page.has_double_spread_warning = count == LATEST_CHAPTER_PAGES and n == 9
            page.drop_alert_note = ("Aquí se va el 21 % de los lectores: la doble página se lee mal en el celular."
                                    if page.has_double_spread_warning else None)
            session.add(page)

    for min_chapter, term, definition in GLOSSARY:
        if not session.exec(select(GlossaryTerm).where(GlossaryTerm.work_id == work.id, GlossaryTerm.term == term)).first():
            session.add(GlossaryTerm(work_id=work.id, min_chapter_number=min_chapter, term=term, definition=definition,
                                     image_url=f"/media/glosario_cenizas_{min_chapter}.webp"))

    split = session.exec(select(SmartSplitContract).where(SmartSplitContract.work_id == work.id)).first()
    if not split:
        split = SmartSplitContract(work_id=work.id, primary_author_id=laura.id, collaborator_author_id=diego.id,
                                   signed_at=now - timedelta(days=15))
    split.primary_share_pct, split.collaborator_share_pct, split.active = 60, 40, True
    session.add(split)
    return work, chapters


def _novatos_tournament(session: Session, work: Work, admin_id: Optional[int]) -> TournamentEdition:
    """
    El torneo Novatos de la historia: el que ya ganó Cenizas (fase preventa anterior), o el torneo Novatos
    activo del mes, o uno nuevo si no hay. Nunca reabre un torneo que ganó otra obra.
    """
    now = datetime.utcnow()
    tournament = session.exec(
        select(TournamentEdition).where(TournamentEdition.slug == "pitch-liga-novatos")
    ).first() or session.exec(
        select(TournamentEdition).where(TournamentEdition.league == "NOVATOS", TournamentEdition.winner_work_id == work.id)
        .order_by(TournamentEdition.ends_at.desc())
    ).first() or session.exec(
        select(TournamentEdition).where(TournamentEdition.league == "NOVATOS", TournamentEdition.status == "ACTIVE",
                                        TournamentEdition.winner_work_id.is_(None), TournamentEdition.ends_at > now)
        .order_by(TournamentEdition.ends_at.desc())
    ).first()
    if not tournament:
        months = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre",
                  "Octubre", "Noviembre", "Diciembre"]
        tournament = TournamentEdition(
            name=f"Torneo Mensual {months[now.month - 1]} {now.year} — Liga Novatos", slug="pitch-liga-novatos",
            league="NOVATOS", format="ALL", starts_at=now - timedelta(days=20), ends_at=now + timedelta(days=8),
            genre_freeze_at=now + timedelta(days=1), status="ACTIVE", min_verified_readers=30,
            proof_min_scroll_pct=75, proof_min_seconds=45, presale_goal_copies=100,
            prize_description="Preventa física de 100 copias en Balam Escrow + Insignia Campeón Novato",
            created_by_admin_id=admin_id,
        )
        session.add(tournament)
        session.flush()
    return tournament


def _rebeca_history(session: Session, rebeca: User, work: Work, chapters: Dict[int, Chapter],
                    tournament: TournamentEdition) -> None:
    """Rebeca leyó los capítulos 1–4, desbloqueó el 4 y votó por el 1 (con propina) cuando la obra tenía 12 lecturas."""
    now = datetime.utcnow()
    for number in (1, 2, 3, 4):
        chapter = chapters[number]
        telemetry = session.exec(select(ReadingTelemetry).where(ReadingTelemetry.user_id == rebeca.id,
                                                                ReadingTelemetry.chapter_id == chapter.id)).first()
        if not telemetry:
            telemetry = ReadingTelemetry(user_id=rebeca.id, chapter_id=chapter.id)
        pages = PAGES_PER_CHAPTER
        telemetry.total_pages = pages
        if number < 4:  # capítulos terminados: Proof-of-Read cumplido (≥75 % y ≥45 s)
            telemetry.last_page_read = telemetry.max_page_reached = pages
            telemetry.scroll_pct, telemetry.active_seconds, telemetry.proof_of_read_ok = 100.0, 240 + number * 20, True
            telemetry.updated_at = now - timedelta(days=10 - number * 2)
        else:  # "Seguir leyendo": va en la página 6 del capítulo 4
            telemetry.last_page_read = telemetry.max_page_reached = 6
            telemetry.scroll_pct, telemetry.active_seconds, telemetry.proof_of_read_ok = 60.0, 95, False
            telemetry.updated_at = now - timedelta(hours=3)
        session.add(telemetry)

    locked = finance.lock_user(session, rebeca.id)
    if not session.exec(select(ChapterUnlock).where(ChapterUnlock.user_id == rebeca.id,
                                                    ChapterUnlock.chapter_id == chapters[4].id)).first():
        cost = int(finance.config(session, "CHAPTER_UNLOCK_TOKENS"))
        fee = finance.config(session, "PLATFORM_CHAPTER_FEE_PCT")
        finance.spend_tokens(session, locked, cost, tx_type="CHAPTER_UNLOCK", work=work, chapter_id=chapters[4].id,
                             earning_source="CHAPTER_UNLOCK", platform_pct=fee, creator_share_pct=int(100 - fee),
                             description=f"Desbloqueo: {WORK_TITLE} · Cap. 4")
        session.add(ChapterUnlock(user_id=rebeca.id, chapter_id=chapters[4].id, tokens_paid=cost))

    if not session.exec(select(TournamentVote).where(TournamentVote.user_id == rebeca.id,
                                                     TournamentVote.chapter_id == chapters[1].id)).first():
        tip = int(finance.config(session, "SUGGESTED_TIP_TOKENS"))
        fee = finance.config(session, "PLATFORM_TIP_FEE_PCT")
        finance.spend_tokens(session, locked, tip, tx_type="AUTHOR_TIP", work=work, chapter_id=chapters[1].id,
                             earning_source="TIP", platform_pct=fee, creator_share_pct=int(100 - fee),
                             description=f"Propina a Laura ({tip} Plumas)")
        session.add(TournamentVote(user_id=rebeca.id, work_id=work.id, chapter_id=chapters[1].id,
                                   tournament_id=tournament.id, stars=5.0, tip_tokens=tip, views_at_vote=12,
                                   review_text="La encontré cuando tenía 12 lecturas. El final del capítulo 1 me dejó "
                                               "sin dormir: así se dibuja Copán.",
                                   created_at=now - timedelta(days=9)))

    candidates = [WORK_SLUG, "el-ultimo-leon-de-montana", "no-llegues-tarde",
                  "el-ultimo-nahual", "sombra-de-jade", "cronicas-de-copan"]
    visible = [w for w in (session.exec(select(Work).where(Work.slug == slug)).first() for slug in candidates)
               if w and w.moderation_status == "PUBLISHED"]
    taken = {f.work_id for f in session.exec(select(UserTopFavorite).where(UserTopFavorite.user_id == rebeca.id)).all()}
    pending = [w for w in visible if w.id not in taken]
    for slot in range(1, 5):
        current = session.exec(select(UserTopFavorite).where(UserTopFavorite.user_id == rebeca.id,
                                                             UserTopFavorite.rank_slot == slot)).first()
        if not current and pending:
            session.add(UserTopFavorite(user_id=rebeca.id, work_id=pending.pop(0).id, rank_slot=slot))


def _month_earnings(session: Session, work: Work) -> None:
    """
    Lo que Cenizas de Copán ganó en el mes (W6), además de lo de Rebeca: 280 desbloqueos de capítulo y
    64 propinas de otros lectores. Se inserta una sola vez (creator_earnings es de solo inserción).
    """
    already = session.exec(select(CreatorEarning.id).where(CreatorEarning.work_id == work.id,
                                                           CreatorEarning.chapter_id.is_(None))).first()
    if already:
        return
    token_usd = finance.config(session, "TOKEN_VALUE_USD")
    store = finance.channel_fee_pct(session, "PLAY_STORE")
    now = datetime.utcnow()
    unlocks = 280 * finance.config(session, "CHAPTER_UNLOCK_TOKENS") * token_usd
    tips = 64 * finance.config(session, "SUGGESTED_TIP_TOKENS") * token_usd
    finance.record_earnings(session, work=work, source_type="CHAPTER_UNLOCK", gross_usd=round(unlocks, 2),
                            store_fee_pct=store, platform_pct=finance.config(session, "PLATFORM_CHAPTER_FEE_PCT"),
                            available_at=now - timedelta(days=6))
    finance.record_earnings(session, work=work, source_type="TIP", gross_usd=round(tips, 2), store_fee_pct=store,
                            platform_pct=finance.config(session, "PLATFORM_TIP_FEE_PCT"), available_at=now - timedelta(days=2))


def _set_phase(session: Session, phase: str, work: Work, tournament: TournamentEdition, rebeca: User) -> List[str]:
    now = datetime.utcnow()
    notes: List[str] = []
    enrollment = session.exec(select(TournamentEnrollment).where(TournamentEnrollment.tournament_id == tournament.id,
                                                                 TournamentEnrollment.work_id == work.id)).first()
    if not enrollment:
        enrollment = TournamentEnrollment(tournament_id=tournament.id, work_id=work.id, enrolled_at=now - timedelta(days=19))
    enrollment.verified_votes, enrollment.verified_readers = 312, 428
    enrollment.retention_rate, enrollment.rating_avg, enrollment.editorial_score = 81.0, 4.8, 92.0
    enrollment.is_disqualified = False
    badge = session.exec(select(UserBadge).where(UserBadge.user_id == rebeca.id, UserBadge.badge_code == "CAZATALENTOS",
                                                 UserBadge.badge_title.contains(WORK_TITLE))).first()
    presale = session.exec(select(PresaleCampaign).where(PresaleCampaign.work_id == work.id)).first()

    if phase == "torneo":
        if tournament.winner_work_id == work.id:  # solo deshace lo que hizo la fase preventa
            tournament.winner_work_id = None
        tournament.status = "ACTIVE"
        if tournament.ends_at <= now:
            tournament.ends_at = now + timedelta(days=8)
            tournament.genre_freeze_at = now + timedelta(days=1)
        enrollment.is_winner, enrollment.final_rank = False, None
        work.is_tournament_winner = False
        if badge:
            session.delete(badge)
        if presale:
            has_orders = session.exec(select(CommerceOrderItem).where(CommerceOrderItem.presale_campaign_id == presale.id)).first()
            if has_orders:
                notes.append("La preventa de un ensayo anterior tiene compras y no se puede borrar (el dinero queda "
                             "en los libros contables): seguirá visible en M4. Para ensayar desde cero usa tu "
                             "computadora (docker compose down -v borra SOLO tu base local). En el Raspberry Pi "
                             "nunca uses down -v: borraría la base de producción.")
            else:
                session.delete(presale)
    else:  # preventa
        tournament.status, tournament.winner_work_id = "CLOSED", work.id
        enrollment.is_winner, enrollment.final_rank = True, 1
        work.is_tournament_winner = True
        if not presale:
            presale = PresaleCampaign(work_id=work.id, edition_title=f"Tomo 1 · Edición Coleccionista — {WORK_TITLE}")
        presale.tournament_id, presale.goal_copies = tournament.id, tournament.presale_goal_copies
        presale.unit_price_usd = round(finance.config(session, "PRESALE_UNIT_USD"), 2)
        presale.reserved_copies, presale.escrow_status = presale.goal_copies - 1, "COLLECTING_IN_ESCROW"
        presale.closes_at = now + timedelta(days=12)
        session.add(presale)
        if not badge:
            session.add(UserBadge(user_id=rebeca.id, badge_code="CAZATALENTOS",
                                  badge_title=f"Cazatalentos Oficial de {WORK_TITLE}",
                                  badge_description="Votó por la obra cuando tenía 12 lecturas y la obra ganó la Liga Novatos."))
    session.add_all([tournament, enrollment, work])
    session.flush()
    torneo.actualizar_puntajes(session, tournament)  # el mismo cálculo 40/35/15/10 que la tarea "puntajes_torneo"
    return notes


def load(session: Session, phase: str = "torneo") -> Dict[str, object]:
    """Deja la historia del pitch en la fase pedida. No hace commit (lo hace main() o la prueba)."""
    if phase not in PHASES:
        raise ValueError(f"Fase desconocida: {phase}. Usa: {', '.join(PHASES)}")
    password_hash = hash_password(contrasena_semilla("SEED_DEMO_PASSWORD"))
    admin = session.exec(select(User).where(User.username == "admin")).first()
    admin_id = admin.id if admin else None

    laura = _user(session, password_hash, "laura", "laura@mangala.lat", "Laura Mejía", date(2007, 3, 14), "MANGALA",
                  "Dibujo desde los ocho. Tegucigalpa. Mi primera historia: Cenizas de Copán.", theme="SEPIA")
    diego = _user(session, password_hash, "diego", "diego@mangala.lat", "Diego Paz", date(2003, 9, 2), "MANGALA",
                  "Guionista de terror y mitología. Escribo; Laura dibuja.")
    rebeca = _user(session, password_hash, "rebeca", "rebeca@mangala.lat", "Rebeca Ortiz", date(2008, 6, 2), "READER",
                   "Leo de noche y descubro historias antes que nadie.")
    p_laura = _mangala(session, laura, "@laura_dibuja", "ILUSTRADOR", "+50431001907", "1907", "CERRADO",
                       "Ilustradora hondureña. Primera obra: Cenizas de Copán (Liga Novatos).", admin_id)
    p_diego = _mangala(session, diego, "@diego_guion", "ESCRITOR", "+50431002024", "2024", "ABIERTO_ILUSTRADOR",
                       "Guionista. Dupla con @laura_dibuja en Cenizas de Copán.", admin_id)
    _tags(session, rebeca.id, None, ["#MitologíaMaya", "#FantasíaOscura", "#Honduras"])

    session.flush()
    if not rebeca.token_balance and not session.exec(select(ChapterUnlock).where(ChapterUnlock.user_id == rebeca.id)).first():
        finance.add_tokens(session, rebeca, 200, tx_type="ADMIN_GRANT", description="Saldo de la historia del pitch")
    if not finance.active_subscription(session, rebeca, "PASE_LECTOR"):
        session.add(Subscription(user_id=rebeca.id, plan="PASE_LECTOR", status="ACTIVE",
                                 price_usd=finance.config(session, "MANGALA_PASS_USD"), sales_channel="PLAY_STORE",
                                 started_at=datetime.utcnow() - timedelta(days=10),
                                 current_period_end=datetime.utcnow() + timedelta(days=20)))
    rebeca.has_mangala_pass = True
    session.add(rebeca)

    work, chapters = _work(session, p_laura, p_diego)
    tournament = _novatos_tournament(session, work, admin_id)
    session.flush()
    _rebeca_history(session, rebeca, work, chapters, tournament)
    _month_earnings(session, work)
    notes = _set_phase(session, phase, work, tournament, rebeca)
    session.flush()
    finance.sync_profile_cache(session, p_laura)
    finance.sync_profile_cache(session, p_diego)
    session.add(SecurityAuditLog(actor_user_id=None, action="DEMO_PITCH_LOADED", severity="INFO",
                                 details=f"Historia del pitch cargada en fase '{phase}' (Laura, Rebeca, Diego, {WORK_TITLE})."))
    return {"phase": phase, "work_id": work.id, "tournament": tournament.name, "notes": notes}


def main(argv: List[str]) -> None:
    phase = (argv[1] if len(argv) > 1 else "torneo").strip().lower()
    if phase not in PHASES:
        sys.exit(f"Fase desconocida: {phase}. Usa: python -m app.demo_pitch torneo | preventa")
    with Session(engine) as session:
        try:
            result = load(session, phase)
        except ValueError as error:
            sys.exit(str(error))
        session.commit()
    from .demo_media import ensure_demo_media

    created = ensure_demo_media()
    print(f"Historia del pitch lista en fase '{phase}' · torneo: {result['tournament']} · imágenes nuevas: {created}")
    print("Cuentas: laura, rebeca y diego (contraseña: la de SEED_DEMO_PASSWORD en el .env).")
    for note in result["notes"]:
        print("Aviso:", note)


if __name__ == "__main__":
    main(sys.argv)
