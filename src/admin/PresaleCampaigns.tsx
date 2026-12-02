/**
 * SA1 (HU-34 / HU-07) — Preventas físicas en Balam Escrow, todas en una lista.
 *
 * Cada campaña muestra su avance hacia la meta y su fecha de cierre. "Cerrar campaña" se habilita
 * cuando llega a la meta (→ orden a la imprenta) o cuando vence sin llegar (→ reembolso del 100 %).
 * Las preventas vencidas también las cierra sola la tarea automática `preventas_vencidas`.
 */
import { useState } from "react";
import { Badge, Button, Icon } from "../components/ui";
import { lempiras } from "../components/money";
import { type EscrowCampaign, formatDate, settlePresale } from "./adminApi";

const STATUS: Record<string, { text: string; tone: "jade" | "gold" | "dark" | "danger" }> = {
  COLLECTING_IN_ESCROW: { text: "Fondos retenidos", tone: "gold" },
  IN_PRINTING: { text: "Meta alcanzada: en imprenta", tone: "jade" },
  REFUNDED: { text: "Reembolsada", tone: "dark" },
};


function isExpired(closesAt: string | null) {
  return closesAt !== null && new Date(`${closesAt.replace(/Z$/, "")}Z`) <= new Date();
}

export function PresaleCampaigns({
  campaigns,
  notify,
  notifyError,
  onSettled,
}: {
  campaigns: EscrowCampaign[];
  notify: (msg: string, actionCode: string, target: string) => void;
  notifyError: (context: string, error: unknown) => void;
  onSettled: () => void;
}) {
  const [busyId, setBusyId] = useState<number | null>(null);
  const progress = (c: EscrowCampaign) => c.reservedCopies / Math.max(1, c.goalCopies);
  const ordered = [...campaigns].sort(
    (a, b) =>
      Number(b.status === "COLLECTING_IN_ESCROW") - Number(a.status === "COLLECTING_IN_ESCROW") || progress(b) - progress(a),
  );

  const settle = async (c: EscrowCampaign) => {
    if (c.id === null) return;
    const reached = c.reservedCopies >= c.goalCopies;
    const ok = window.confirm(
      reached
        ? `¿Cerrar la preventa "${c.title}" y enviar la orden a la imprenta? No se puede deshacer.`
        : `La preventa "${c.title}" no llegó a la meta. ¿Cerrarla y REEMBOLSAR el 100 % a los compradores? No se puede deshacer.`,
    );
    if (!ok) return;
    setBusyId(c.id);
    try {
      const res = await settlePresale(c.id);
      notify(
        res.status === "IN_PRINTING"
          ? `Preventa "${c.title}" cerrada: orden enviada a la imprenta (${res.orders_affected} pedidos).`
          : `Preventa "${c.title}" cerrada sin meta: se reembolsaron ${lempiras(res.refunded_usd)}.`,
        "PRESALE_SETTLED",
        c.title,
      );
      onSettled();
    } catch (error) {
      notifyError("No se pudo cerrar la preventa", error);
    } finally {
      setBusyId(null);
    }
  };

  if (ordered.length === 0) {
    return <p className="mod-empty">Todavía no hay preventas. Se abren al certificar un ganador en Concursos y Torneos.</p>;
  }

  return (
    <div className="presale-list">
      {ordered.map((c) => {
        const reached = c.reservedCopies >= c.goalCopies;
        const open = c.status === "COLLECTING_IN_ESCROW";
        const canSettle = open && (reached || isExpired(c.closesAt));
        const status = STATUS[c.status] ?? { text: c.status, tone: "dark" as const };
        return (
          <article key={c.id ?? c.title} className="presale-row">
            <div className="presale-head">
              <Badge tone={status.tone}>{status.text}</Badge>
              <b>{c.title}</b>
            </div>
            <div
              className="presale-bar"
              role="progressbar"
              aria-valuemin={0}
              aria-valuemax={c.goalCopies}
              aria-valuenow={c.reservedCopies}
              aria-label={`${c.reservedCopies} de ${c.goalCopies} copias`}
            >
              <span style={{ width: `${Math.min(100, progress(c) * 100)}%` }} />
            </div>
            <small className="mod-meta">
              {c.reservedCopies} / {c.goalCopies} copias · {lempiras(c.unitPriceUsd)} c/u · {lempiras(c.reservedCopies * c.unitPriceUsd)} en escrow
              {c.closesAt ? ` · cierra el ${formatDate(c.closesAt)}` : ""} · {c.partner}
            </small>
            {open && (
              <div className="mod-actions">
                <Button gold={reached} disabled={!canSettle || busyId === c.id} onClick={() => void settle(c)}>
                  <Icon name={reached ? "package" : "refresh"} size={14} />{" "}
                  {busyId === c.id ? "Cerrando…" : reached ? "Cerrar y enviar a imprenta" : "Cerrar y reembolsar"}
                </Button>
                {!canSettle && (
                  <small className="mod-meta">Se puede cerrar al llegar a la meta o al vencer el plazo.</small>
                )}
              </div>
            )}
          </article>
        );
      })}
    </div>
  );
}
