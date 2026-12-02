"""
Tareas automáticas del backend (corren dentro del mismo proceso, sin tocar el Raspberry Pi).

Al arrancar, el backend revisa cada minuto qué tareas tocan y las ejecuta en un hilo aparte.
Cada tarea abre su propia sesión, hace commit de su trabajo y, si falla, se anota el error sin
tumbar el servidor. El SuperAdmin ve la última ejecución en GET /api/admin/jobs y puede correr una
al instante con POST /api/admin/jobs/{nombre}/run (útil en demos y pruebas).

Agregar una tarea (así está hecha "puntajes_torneo", el puntaje oficial del torneo cada 10 minutos):

    # app/torneo.py
    from .jobs import job

    @job("puntajes_torneo", every_minutes=10, description="Recalcula final_score 40/35/15/10")
    def recalcular_puntajes(session):
        ...                      # usa la sesión que recibe; NO hagas commit, lo hace jobs.py
        return "12 obras actualizadas"   # resumen corto para la consola

Luego importa el módulo en app/main.py (junto a los routers) para que la tarea quede registrada.

Variables de entorno:
- MANGALA_JOBS=off  → no corre nada solo (las pruebas lo usan; se siguen pudiendo correr a mano).
"""
import asyncio
import os
import threading
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable, Dict, Optional

from sqlmodel import Session, select

from . import finance
from .database import engine
from .models import PresaleCampaign, SecurityAuditLog, TournamentEdition

TICK_SECONDS = 60
FIRST_RUN_DELAY_SECONDS = 20


@dataclass
class Job:
    name: str
    func: Callable[[Session], Optional[str]]
    every: timedelta
    description: str
    last_started: Optional[datetime] = None
    last_finished: Optional[datetime] = None
    last_ok: Optional[bool] = None
    last_summary: str = ""
    runs: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def as_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "description": self.description,
            "every_minutes": int(self.every.total_seconds() // 60),
            "last_started": self.last_started,
            "last_finished": self.last_finished,
            "last_ok": self.last_ok,
            "last_summary": self.last_summary,
            "runs": self.runs,
        }


JOBS: Dict[str, Job] = {}


def job(name: str, every_minutes: int, description: str):
    """Decorador para registrar una tarea periódica."""
    def register(func: Callable[[Session], Optional[str]]):
        if name in JOBS:
            raise ValueError(f"Ya existe una tarea llamada {name}")
        JOBS[name] = Job(name=name, func=func, every=timedelta(minutes=every_minutes), description=description)
        return func
    return register


def run_job(name: str) -> Job:
    """Ejecuta una tarea ahora (si ya está corriendo, no la duplica). Devuelve su estado."""
    task = JOBS[name]
    if not task.lock.acquire(blocking=False):
        return task
    try:
        task.last_started = datetime.utcnow()
        with Session(engine) as session:
            try:
                summary = task.func(session) or "Sin cambios."
                session.commit()
                task.last_ok, task.last_summary = True, str(summary)[:500]
            except Exception as error:  # noqa: BLE001 — una tarea rota no debe tumbar el servidor
                session.rollback()
                task.last_ok, task.last_summary = False, f"{type(error).__name__}: {error}"[:500]
                print(f"[MangaLa][jobs] {name} falló:\n{traceback.format_exc()}", flush=True)
        task.last_finished = datetime.utcnow()
        task.runs += 1
    finally:
        task.lock.release()
    return task


def run_due() -> None:
    now = datetime.utcnow()
    for task in list(JOBS.values()):
        if task.last_started is None or now - task.last_started >= task.every:
            run_job(task.name)


async def scheduler_loop() -> None:
    await asyncio.sleep(FIRST_RUN_DELAY_SECONDS)
    while True:
        try:
            await asyncio.to_thread(run_due)
        except Exception:  # noqa: BLE001
            print(f"[MangaLa][jobs] error en el ciclo:\n{traceback.format_exc()}", flush=True)
        await asyncio.sleep(TICK_SECONDS)


def enabled() -> bool:
    return os.getenv("MANGALA_JOBS", "on").strip().lower() not in ("off", "0", "false", "no")


# ==============================================================================
# Tareas de Dev 1 (infraestructura, dinero y SA3)
# ==============================================================================
@job("torneos_programados", every_minutes=5,
     description="SA3: pasa a ACTIVE los torneos SCHEDULED cuya fecha de inicio ya llegó.")
def start_scheduled_tournaments(session: Session) -> str:
    now = datetime.utcnow()
    started = session.exec(
        select(TournamentEdition).where(TournamentEdition.status == "SCHEDULED", TournamentEdition.starts_at <= now)
    ).all()
    for tournament in started:
        tournament.status = "ACTIVE"
        session.add(tournament)
        session.add(SecurityAuditLog(actor_user_id=None, action="TOURNAMENT_STARTED", severity="INFO",
                                     details=f"Torneo '{tournament.name}' inició automáticamente."))
    return f"{len(started)} torneo(s) iniciado(s)." if started else "Ningún torneo por iniciar."


@job("preventas_vencidas", every_minutes=15,
     description="HU-07: cierra las preventas cuyo plazo venció (imprenta si llegaron a la meta; si no, reembolso del 100 %).")
def settle_expired_presales(session: Session) -> str:
    now = datetime.utcnow()
    ids = session.exec(
        select(PresaleCampaign.id).where(
            PresaleCampaign.escrow_status == "COLLECTING_IN_ESCROW",
            PresaleCampaign.closes_at.is_not(None),
            PresaleCampaign.closes_at <= now,
        )
    ).all()
    results = []
    for campaign_id in ids:
        campaign = session.exec(
            select(PresaleCampaign).where(PresaleCampaign.id == campaign_id).with_for_update()
            .execution_options(populate_existing=True)
        ).first()
        if campaign and campaign.escrow_status == "COLLECTING_IN_ESCROW":
            outcome = finance.settle_presale(session, campaign, None)
            results.append(f"#{campaign.id} {outcome['status']}")
    return ("Cerradas: " + ", ".join(results)) if results else "Ninguna preventa vencida."
