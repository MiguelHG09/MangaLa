/**
 * SA3 (HU-36) — Obras inscritas en un torneo, con las entradas del SuperAdmin para el puntaje
 * oficial (40 % votos + 35 % retención + 15 % rating + 10 % evaluación editorial):
 * - Evaluación editorial de 0 a 100 (con motivo).
 * - Descalificar o reincorporar una obra (con motivo); la descalificada sale del ranking público.
 * Con el torneo cerrado (ganador certificado) ya no se puede cambiar nada.
 */
import { useState } from "react";
import { Badge, Button, Icon } from "../components/ui";
import { type AdminTournamentRow, describeApiError, reviewEnrollment } from "./adminApi";

export function TournamentEnrollments({
  tournament,
  notify,
  notifyError,
  onChanged,
}: {
  tournament: AdminTournamentRow;
  notify: (msg: string, actionCode: string, target: string) => void;
  notifyError: (context: string, error: unknown) => void;
  onChanged: () => void;
}) {
  const [scores, setScores] = useState<Record<number, string>>({});
  const [busyId, setBusyId] = useState<number | null>(null);
  const locked = tournament.status === "CLOSED";

  if (tournament.enrollments.length === 0) {
    return <p className="mod-meta">Aún no hay obras inscritas en este torneo.</p>;
  }

  const save = async (workId: number, title: string, payload: { editorial_score?: number; disqualified?: boolean }) => {
    const reason = window.prompt(`Motivo del cambio para "${title}" (queda en la bitácora):`);
    if (reason === null) return;
    if (reason.trim().length < 5) {
      notifyError(`No se guardó "${title}"`, new Error("Escribe un motivo de al menos 5 caracteres."));
      return;
    }
    setBusyId(workId);
    try {
      await reviewEnrollment(tournament.id, workId, { ...payload, reason: reason.trim() });
      notify(
        payload.disqualified === true
          ? `"${title}" quedó descalificada de ${tournament.name}.`
          : payload.disqualified === false
            ? `"${title}" fue reincorporada a ${tournament.name}.`
            : `Evaluación editorial de "${title}": ${payload.editorial_score}/100.`,
        "TOURNAMENT_ENROLLMENT_REVIEWED",
        title,
      );
      setScores((prev) => {
        const next = { ...prev };
        delete next[workId];
        return next;
      });
      onChanged();
    } catch (error) {
      notifyError(`No se pudo actualizar "${title}"`, error instanceof Error ? error : new Error(describeApiError(error)));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="enroll-list">
      {tournament.enrollments.map((e) => {
        const typed = scores[e.workId];
        const value = typed ?? String(e.editorialScore);
        const parsed = Number(value);
        const validScore = value.trim() !== "" && Number.isFinite(parsed) && parsed >= 0 && parsed <= 100;
        return (
          <div key={e.workId} className={`enroll-row ${e.isDisqualified ? "is-out" : ""}`}>
            <div>
              <b>{e.title}</b> {e.penName && <span className="mod-meta">{e.penName}</span>}{" "}
              {e.isWinner && <Badge tone="gold">Ganadora</Badge>}
              {e.isDisqualified && <Badge tone="danger">Descalificada</Badge>}
              <small>
                {e.verifiedVotes} votos · {e.verifiedReaders} lectores · retención {e.retentionRate.toFixed(0)} % · rating{" "}
                {e.ratingAvg ? e.ratingAvg.toFixed(1) : "—"} · puntaje {e.finalScore.toFixed(1)}
              </small>
            </div>
            {locked ? (
              <small>Editorial {e.editorialScore}/100</small>
            ) : (
              <div className="enroll-actions">
                <label className="mod-meta" htmlFor={`ed-${tournament.id}-${e.workId}`}>
                  Editorial
                </label>
                <input
                  id={`ed-${tournament.id}-${e.workId}`}
                  type="number"
                  min={0}
                  max={100}
                  step={0.5}
                  value={value}
                  onChange={(ev) => setScores((prev) => ({ ...prev, [e.workId]: ev.target.value }))}
                />
                <Button
                  disabled={busyId === e.workId || !validScore || parsed === e.editorialScore}
                  onClick={() => void save(e.workId, e.title, { editorial_score: parsed })}
                >
                  Guardar
                </Button>
                <Button
                  disabled={busyId === e.workId}
                  onClick={() => void save(e.workId, e.title, { disqualified: !e.isDisqualified })}
                >
                  <Icon name="ban" size={14} /> {e.isDisqualified ? "Reincorporar" : "Descalificar"}
                </Button>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
