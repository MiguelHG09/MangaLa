/**
 * SA3 (HU-36) — Votos en cuarentena de un torneo.
 * La detección antifraude (HU-23) guarda un voto sospechoso con is_quarantined y no lo suma. Aquí el
 * SuperAdmin ve el contexto (IP, cuántos votos salieron de esa IP, huella del dispositivo, antigüedad de la
 * cuenta) y decide: Aceptar (suma como voto verificado y su reseña se ve) o Rechazar (no cuenta y su reseña
 * queda oculta). Siempre con motivo, que queda en la bitácora. Con el torneo cerrado ya no se revisa.
 */
import { useState } from "react";
import { Badge, Button, Icon } from "../components/ui";
import {
  type AdminTournamentRow,
  type QuarantinedVote,
  describeApiError,
  fetchQuarantine,
  formatDate,
  reviewQuarantinedVote,
} from "./adminApi";

export function QuarantineReview({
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
  const [open, setOpen] = useState(false);
  const [votes, setVotes] = useState<QuarantinedVote[] | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);
  const locked = tournament.status === "CLOSED";

  const load = async () => {
    try {
      const data = await fetchQuarantine(tournament.id);
      setVotes(data.votes);
    } catch (error) {
      notifyError("No se pudieron cargar los votos en cuarentena", error instanceof Error ? error : new Error(describeApiError(error)));
    }
  };

  const toggle = () => {
    const next = !open;
    setOpen(next);
    if (next) void load();
  };

  const decide = async (vote: QuarantinedVote, decision: "ACCEPT" | "REJECT") => {
    const verb = decision === "ACCEPT" ? "aceptar" : "rechazar";
    const reason = window.prompt(`Motivo para ${verb} el voto de @${vote.voter} (queda en la bitácora):`);
    if (reason === null) return;
    if (reason.trim().length < 5) {
      notifyError("No se guardó la decisión", new Error("Escribe un motivo de al menos 5 caracteres."));
      return;
    }
    setBusyId(vote.vote_id);
    try {
      await reviewQuarantinedVote(vote.vote_id, decision, reason.trim());
      notify(
        decision === "ACCEPT"
          ? `Voto de @${vote.voter} aceptado: ya cuenta para "${vote.work_title}".`
          : `Voto de @${vote.voter} rechazado: no cuenta y su reseña quedó oculta.`,
        decision === "ACCEPT" ? "VOTE_QUARANTINE_ACCEPTED" : "VOTE_QUARANTINE_REJECTED",
        `@${vote.voter}`,
      );
      await load();
      onChanged();
    } catch (error) {
      notifyError("No se pudo guardar la decisión", error instanceof Error ? error : new Error(describeApiError(error)));
    } finally {
      setBusyId(null);
    }
  };

  const pending = votes ? votes.filter((v) => v.status === "PENDING").length : tournament.quarantinePending;

  return (
    <div className="quarantine-box">
      <div className="quarantine-head">
        <span>
          <Icon name="ban" size={15} /> <b>Votos en cuarentena</b>{" "}
          {pending > 0 ? <Badge tone="gold">{pending} por revisar</Badge> : <small className="block-muted">ninguno por revisar</small>}
        </span>
        <Button onClick={toggle}>{open ? "Ocultar" : "Revisar"}</Button>
      </div>
      {open && (
        <div className="quarantine-list">
          {votes === null ? (
            <p className="mod-meta">Cargando…</p>
          ) : votes.length === 0 ? (
            <p className="mod-meta">
              Ningún voto de este torneo está en cuarentena. La detección antifraude (HU-23) los marca solos cuando hay
              ráfagas desde una misma IP o el mismo dispositivo.
            </p>
          ) : (
            votes.map((v) => (
              <div className="quarantine-row" key={v.vote_id}>
                <div>
                  <b>@{v.voter}</b> votó {v.stars.toFixed(1)}★ por <b>{v.work_title}</b>
                  {v.chapter_number ? ` (cap. ${v.chapter_number})` : ""}{" "}
                  {v.status === "REJECTED" && <Badge tone="danger">Rechazado</Badge>}
                  <small className="block-muted">
                    {formatDate(v.created_at)} · IP {v.ip_address ?? "—"} ({v.votes_from_same_ip} {v.votes_from_same_ip === 1 ? "voto" : "votos"} desde esa IP)
                    {v.device_fingerprint ? ` · dispositivo ${v.device_fingerprint.slice(0, 16)}…` : ""}
                    {v.voter_created_at ? ` · cuenta creada ${formatDate(v.voter_created_at)}` : ""}
                  </small>
                  {v.review_text && <small className="block-muted">“{v.review_text}”</small>}
                </div>
                {v.status === "PENDING" && (
                  <div className="quarantine-actions">
                    <Button primary disabled={locked || busyId === v.vote_id} onClick={() => void decide(v, "ACCEPT")}>
                      Aceptar
                    </Button>
                    <Button disabled={locked || busyId === v.vote_id} onClick={() => void decide(v, "REJECT")}>
                      Rechazar
                    </Button>
                  </div>
                )}
              </div>
            ))
          )}
          {locked && <p className="mod-meta">El torneo ya cerró: sus votos ya no se pueden revisar.</p>}
        </div>
      )}
    </div>
  );
}
