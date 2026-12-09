"""
Reglas compartidas de visibilidad y vistas públicas para el catálogo y el lector.

- Qué datos de un autor son públicos (nunca teléfono, banco ni ganancias).
- Quién puede ver una obra (publicada, o su autor, o un SUPERADMIN).
- Candado de edad: las obras PLUS_16 se ocultan a cuentas menores de 16 años
  (calculado SIEMPRE desde la fecha de nacimiento, para que nadie quede bloqueado al cumplir 16).
- Capítulos 1 al 3 siempre gratis; los de estreno requieren Plumas hasta que vence su Fast-Pass.
"""
import re
from datetime import datetime
from typing import Optional

from sqlalchemy import and_
from sqlmodel import Session, select

from .auth import calculate_is_over_16
from .models import Chapter, MangalaProfile, TournamentVote, User, Work

# Regla de negocio: los capítulos 1 al 3 siempre son gratuitos para enganchar al lector.
FREE_CHAPTERS = 3

# HU-03.3 DoD-2: un capítulo de novela necesita 800 palabras para contar en el torneo; lectura a 200 palabras/min.
NOVEL_MIN_WORDS = 800
READING_WORDS_PER_MINUTE = 200
_MD_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")


def novel_word_count(markdown: str) -> int:
    """Palabras del texto de una novela (sin contar las ilustraciones ni las marcas de Markdown)."""
    return len(_WORD.findall(_MD_IMAGE.sub(" ", markdown or "")))


def reading_minutes(words: int) -> int:
    return max(1, -(-words // READING_WORDS_PER_MINUTE)) if words else 0


# Calificaciones válidas: de 0.5 a 5.0 estrellas en medios puntos.
STAR_STEPS = [x / 2 for x in range(1, 11)]


def public_profile(profile: Optional[MangalaProfile]) -> Optional[dict]:
    """Perfil público del Mangala: sin teléfono, datos bancarios ni saldos."""
    if not profile:
        return None
    return {
        "id": profile.id,
        "pen_name": profile.pen_name,
        "display_name": profile.display_name,
        "creator_role": profile.creator_role,
        "bio": profile.bio,
        "open_to_collab": profile.open_to_collab,
        "verification_status": profile.verification_status,
    }


def is_author_or_admin(work: Work, user: Optional[User], session: Session) -> bool:
    """True si el usuario es SUPERADMIN o el autor (perfil Mangala) de la obra."""
    if user is None:
        return False
    if user.role == "SUPERADMIN":
        return True
    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == user.id)
    ).first()
    return bool(profile and profile.id == work.author_profile_id)


def is_work_visible(work: Work, user: Optional[User], session: Session) -> bool:
    """Los lectores solo ven obras PUBLISHED; el autor y el SUPERADMIN ven también las suyas en revisión."""
    return work.moderation_status == "PUBLISHED" or is_author_or_admin(work, user, session)


def is_age_blocked(work: Work, user: Optional[User]) -> bool:
    """Candado +16: oculta obras PLUS_16 a cuentas menores de 16 años (según birth_date, no un valor guardado)."""
    return work.age_rating == "PLUS_16" and user is not None and not calculate_is_over_16(user.birth_date)


def is_chapter_free(chapter) -> bool:
    """
    Un capítulo es gratis si no requiere Plumas, si es del 1 al 3, o si ya venció su
    Fast-Pass (fast_pass_until): a partir de esa fecha se libera para todos (HU-06 / HU-08).
    """
    if (not chapter.requires_tokens) or chapter.chapter_number <= FREE_CHAPTERS:
        return True
    return chapter.fast_pass_until is not None and chapter.fast_pass_until <= datetime.utcnow()


def work_summary(work: Work, session: Session) -> dict:
    """Resumen corto de una obra para listas (Seguir leyendo, Torneo)."""
    author = session.get(MangalaProfile, work.author_profile_id)
    return {
        "id": work.id,
        "title": work.title,
        "slug": work.slug,
        "cover_url": work.cover_url,
        "format": work.format,
        "reading_dir": work.reading_dir,
        "age_rating": work.age_rating,
        "author_pen_name": author.pen_name if author else None,
    }


def rating_summary(session: Session, work_id: int) -> dict:
    """
    Promedio e histograma de calificaciones (estilo Letterboxd) sin contar reseñas ocultadas por moderación
    ni votos en cuarentena (HU-36: cuentan solo cuando el SuperAdmin los acepta).
    """
    votes = session.exec(
        select(TournamentVote).where(
            TournamentVote.work_id == work_id,
            TournamentVote.is_hidden_by_admin == False,  # noqa: E712
            TournamentVote.is_quarantined == False,  # noqa: E712
        )
    ).all()
    histogram = {f"{step:.1f}": 0 for step in STAR_STEPS}
    for vote in votes:
        key = f"{min(5.0, max(0.5, round(vote.stars * 2) / 2)):.1f}"
        histogram[key] += 1
    count = len(votes)
    average = round(sum(v.stars for v in votes) / count, 2) if count else None
    return {"average": average, "count": count, "histogram": histogram}


# ---------------------------------------------------------------------------
# Publicación de capítulos (HU-03.2 DoD-4): publicar ya, programar o guardar como borrador
# ---------------------------------------------------------------------------
def chapter_publication(chapter: Chapter, now: Optional[datetime] = None) -> str:
    """PUBLISHED (los lectores ya lo ven), SCHEDULED (programado), DRAFT (borrador) u otro estado de moderación."""
    if chapter.moderation_status != "PUBLISHED":
        return chapter.moderation_status
    return "SCHEDULED" if chapter.published_at > (now or datetime.utcnow()) else "PUBLISHED"


def is_chapter_released(chapter: Chapter, now: Optional[datetime] = None) -> bool:
    """Los lectores solo ven capítulos publicados cuya fecha de estreno ya llegó."""
    return chapter_publication(chapter, now) == "PUBLISHED"


def released_chapters_clause(now: Optional[datetime] = None):
    """Condición SQL equivalente a is_chapter_released (para filtrar consultas)."""
    return and_(Chapter.moderation_status == "PUBLISHED", Chapter.published_at <= (now or datetime.utcnow()))
