"""
Reglas del Torneo Mensual que se aplican al cierre (HU-21 / HU-23).

- top_finalistas: el Top 3 de una edición (la obra ganadora certificada siempre va primero; después,
  por puntaje oficial y votos verificados). Las obras descalificadas no cuentan.
- otorgar_cazatalentos: insignia permanente "Cazatalentos Oficial de [Obra]" (HU-07.2, DoD-4) para
  cada lector que votó por una obra del Top 3 cuando esa obra tenía menos de 100 lecturas verificadas.
  Los votos en cuarentena no cuentan. Se puede llamar más de una vez: nunca duplica una insignia.

Se llama desde SA3 al certificar al ganador (admin_router.declare_tournament_winner_and_open_presale).
"""
from typing import List

from sqlmodel import Session, select

from .models import TournamentEdition, TournamentEnrollment, TournamentVote, UserBadge, Work

FINALISTAS = 3
CAZATALENTOS_MAX_LECTURAS = 100


def top_finalistas(session: Session, tournament: TournamentEdition) -> List[TournamentEnrollment]:
    enrollments = session.exec(
        select(TournamentEnrollment).where(
            TournamentEnrollment.tournament_id == tournament.id,
            TournamentEnrollment.is_disqualified == False,  # noqa: E712
        )
    ).all()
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
