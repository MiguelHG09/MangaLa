"""
Reglas del Torneo Mensual (HU-21 / HU-23).

- puntaje_oficial / actualizar_puntajes: puntaje oficial 40 % votos verificados + 35 % retención + 15 % rating
  + 10 % evaluación editorial (HU-07.2, DoD-3). Los votos se comparan con la obra más votada de la edición; la
  retención usa un promedio bayesiano con el mínimo de lectores del torneo (30): una obra con 5 lectores y 100 %
  de retención no le gana a una con cientos de lectores. La tarea "puntajes_torneo" lo recalcula cada 10 minutos.
- sumar_voto: suma un voto verificado a la inscripción (votos, lectores y rating promedio). Lo usan el voto
  normal y SA3 al aceptar un voto que estaba en cuarentena. actualizar_puntaje recalcula solo la obra votada.
- top_finalistas: el Top 3 de una edición (la obra ganadora certificada siempre va primero; después,
  por puntaje oficial y votos verificados). Las obras descalificadas u ocultas (no publicadas) no cuentan.
- otorgar_cazatalentos: insignia permanente "Cazatalentos Oficial de [Obra]" (HU-07.2, DoD-4) para
  cada lector que votó por una obra del Top 3 cuando esa obra tenía menos de 100 lecturas verificadas.
  Los votos en cuarentena no cuentan. Se puede llamar más de una vez: nunca duplica una insignia.

Se llama desde SA3 al certificar al ganador (admin_router.declare_tournament_winner_and_open_presale).
"""
from typing import List, Tuple

from sqlmodel import Session, select

from .jobs import job
from .models import TournamentEdition, TournamentEnrollment, TournamentVote, UserBadge, Work

FINALISTAS = 3
CAZATALENTOS_MAX_LECTURAS = 100
PESOS = {"votes": 0.40, "retention": 0.35, "rating": 0.15, "editorial": 0.10}


def retencion_ajustada(enrollment: TournamentEnrollment, mean_retention: float, min_readers: int) -> float:
    """Promedio bayesiano: con pocos lectores pesa más la retención media de la edición que la propia."""
    lectores = max(0, enrollment.verified_readers)
    peso_previo = max(0, min_readers)
    if lectores + peso_previo == 0:
        return 0.0
    return (lectores * enrollment.retention_rate + peso_previo * mean_retention) / (lectores + peso_previo)


def estadisticas_edicion(enrollments: List[TournamentEnrollment]) -> Tuple[int, float]:
    """(votos del líder, retención media) de las inscripciones no descalificadas de una edición."""
    activas = [e for e in enrollments if not e.is_disqualified]
    if not activas:
        return 0, 0.0
    return max(e.verified_votes for e in activas), sum(e.retention_rate for e in activas) / len(activas)


def puntaje_oficial(enrollment: TournamentEnrollment, max_votes: int, mean_retention: float, min_readers: int) -> float:
    """Puntaje oficial de 0 a 100 de una inscripción, dados el líder de votos y la retención media de su edición."""
    votos = 100.0 * enrollment.verified_votes / max_votes if max_votes else 0.0
    retencion = retencion_ajustada(enrollment, mean_retention, min_readers)
    rating = 100.0 * enrollment.rating_avg / 5.0
    total = (PESOS["votes"] * votos + PESOS["retention"] * retencion + PESOS["rating"] * rating
             + PESOS["editorial"] * enrollment.editorial_score)
    return round(min(100.0, max(0.0, total)), 1)


def _inscripciones_activas(session: Session, tournament: TournamentEdition) -> List[TournamentEnrollment]:
    """Inscripciones que compiten: sin descalificar y de obras publicadas (una obra suspendida u oculta no cuenta)."""
    return session.exec(
        select(TournamentEnrollment)
        .join(Work, Work.id == TournamentEnrollment.work_id)
        .where(
            TournamentEnrollment.tournament_id == tournament.id,
            TournamentEnrollment.is_disqualified == False,  # noqa: E712
            Work.moderation_status == "PUBLISHED",
        )
        .order_by(TournamentEnrollment.id)  # siempre el mismo orden de escritura: evita bloqueos cruzados
    ).all()


def actualizar_puntajes(session: Session, tournament: TournamentEdition) -> int:
    """Recalcula final_score de las obras no descalificadas de una edición. Devuelve cuántas cambió. No hace commit."""
    enrollments = _inscripciones_activas(session, tournament)
    if not enrollments:
        return 0
    max_votes, mean_retention = estadisticas_edicion(enrollments)
    cambiadas = 0
    for enrollment in enrollments:
        nuevo = puntaje_oficial(enrollment, max_votes, mean_retention, tournament.min_verified_readers)
        if nuevo != enrollment.final_score:
            enrollment.final_score = nuevo
            session.add(enrollment)
            cambiadas += 1
    return cambiadas


def actualizar_puntaje(session: Session, tournament: TournamentEdition, enrollment: TournamentEnrollment) -> None:
    """
    Recalcula solo el puntaje de una inscripción (la que acaba de recibir un voto). Las demás de la edición se
    leen sin escribirlas, así dos votos simultáneos a obras distintas no se bloquean entre sí; si el voto cambió
    al líder, la tarea "puntajes_torneo" pone al día a las demás en menos de 10 minutos. No hace commit.
    """
    max_votes, mean_retention = estadisticas_edicion(_inscripciones_activas(session, tournament))
    enrollment.final_score = puntaje_oficial(enrollment, max_votes, mean_retention, tournament.min_verified_readers)
    session.add(enrollment)


@job("puntajes_torneo", every_minutes=10, description="Recalcula el puntaje oficial 40/35/15/10 de los torneos activos")
def recalcular_puntajes(session: Session) -> str:
    torneos = session.exec(select(TournamentEdition).where(TournamentEdition.status == "ACTIVE")).all()
    cambiadas = sum(actualizar_puntajes(session, t) for t in torneos)
    return f"{cambiadas} puntajes actualizados en {len(torneos)} torneos activos"


def sumar_voto(enrollment: TournamentEnrollment, stars: float) -> None:
    """Un voto verificado más en la inscripción: votos, lectores y rating promedio (con todos los votos previos)."""
    previos = max(0, enrollment.verified_votes)
    enrollment.rating_avg = round((enrollment.rating_avg * previos + stars) / (previos + 1), 2)
    enrollment.verified_votes = previos + 1
    enrollment.verified_readers += 1


def top_finalistas(session: Session, tournament: TournamentEdition) -> List[TournamentEnrollment]:
    enrollments = _inscripciones_activas(session, tournament)
    orden = sorted(
        enrollments,
        key=lambda e: (e.work_id != tournament.winner_work_id, -e.final_score, -e.verified_votes, e.enrolled_at),
    )
    return orden[:FINALISTAS]


def otorgar_cazatalentos(session: Session, tournament: TournamentEdition) -> int:
    """Marca la posición final del Top 3 y entrega las insignias Cazatalentos. Devuelve cuántas son nuevas. No hace commit."""
    nuevas = 0
    for puesto, enrollment in enumerate(top_finalistas(session, tournament), start=1):
        if enrollment.final_rank is None:
            enrollment.final_rank = puesto
            session.add(enrollment)
        work = session.get(Work, enrollment.work_id)
        titulo = f"Cazatalentos Oficial de {work.title}"
        votantes = session.exec(
            select(TournamentVote.user_id).where(
                TournamentVote.tournament_id == tournament.id,
                TournamentVote.work_id == work.id,
                TournamentVote.views_at_vote < CAZATALENTOS_MAX_LECTURAS,
                TournamentVote.is_quarantined == False,  # noqa: E712
            )
        ).all()
        for user_id in sorted(set(votantes)):
            ya_tiene = session.exec(
                select(UserBadge.id).where(
                    UserBadge.user_id == user_id,
                    UserBadge.badge_code == "CAZATALENTOS",
                    UserBadge.badge_title == titulo,
                )
            ).first()
            if ya_tiene:
                continue
            session.add(
                UserBadge(
                    user_id=user_id,
                    badge_code="CAZATALENTOS",
                    badge_title=titulo,
                    badge_description=(
                        f"Votó por {work.title} cuando tenía menos de {CAZATALENTOS_MAX_LECTURAS} lecturas "
                        f"verificadas y la obra quedó en el Top {FINALISTAS} de {tournament.name}."
                    ),
                )
            )
            nuevas += 1
    return nuevas
