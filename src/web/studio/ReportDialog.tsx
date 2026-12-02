/**
 * Diálogo para reportar una reseña o un comentario (POST /api/reports → cola de moderación SA2).
 * Usa <dialog> nativo: foco atrapado, Escape para cerrar y fondo inerte.
 */
import { useEffect, useRef, useState } from "react";
import { ApiError, reportContent, type ReportReason } from "../../api/client";

const REASONS: { value: ReportReason; label: string }[] = [
  { value: "SPOILER_SIN_MARCAR", label: "Spoiler sin marcar" },
  { value: "ACOSO", label: "Acoso u ofensa" },
  { value: "PLAGIO", label: "Plagio" },
  { value: "CONTENIDO_PROHIBIDO", label: "Contenido prohibido" },
  { value: "OTRO", label: "Otro motivo" },
];

export function ReportDialog({
  targetType,
  targetId,
  excerpt,
  onClose,
  onDone,
}: {
  targetType: "REVIEW" | "PAGE_COMMENT";
  targetId: number;
  excerpt: string;
  onClose: () => void;
  onDone: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [reason, setReason] = useState<ReportReason>("SPOILER_SIN_MARCAR");
  const [details, setDetails] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const dialog = ref.current;
    if (dialog && !dialog.open) dialog.showModal();
  }, []);

  const needsDetails = reason === "OTRO" && details.trim().length < 10;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (needsDetails) {
      setError("Cuéntanos qué pasa (mínimo 10 caracteres) cuando el motivo es «Otro».");
      return;
    }
    setSending(true);
    setError("");
    try {
      await reportContent(targetType, targetId, reason, details.trim());
      onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo enviar el reporte. Intenta de nuevo.");
    } finally {
      setSending(false);
    }
  };

  return (
    <dialog ref={ref} className="studio-dialog" aria-labelledby="report-title" onClose={onClose}>
      <form onSubmit={submit}>
        <h2 id="report-title">Reportar {targetType === "REVIEW" ? "reseña" : "comentario"}</h2>
        <blockquote>{excerpt.length > 180 ? `${excerpt.slice(0, 180)}…` : excerpt}</blockquote>
        <fieldset className="report-reasons">
          <legend>Motivo</legend>
          {REASONS.map((r) => (
            <label key={r.value}>
              <input
                type="radio"
                name="report-reason"
                value={r.value}
                checked={reason === r.value}
                onChange={() => setReason(r.value)}
              />
              {r.label}
            </label>
          ))}
        </fieldset>
        <label className="web-field">
          <span>Detalle {reason === "OTRO" ? "(obligatorio)" : "(opcional)"}</span>
          <textarea
            value={details}
            maxLength={500}
            rows={3}
            name="report-details"
            onChange={(e) => setDetails(e.target.value)}
            placeholder="Qué página o frase, y por qué rompe las reglas…"
          />
        </label>
        {error && (
          <p className="inline-status is-error" role="alert">
            {error}
          </p>
        )}
        <div className="dialog-actions">
          <button type="button" className="btn btn-secondary" onClick={() => ref.current?.close()}>
            Cancelar
          </button>
          <button type="submit" className="btn btn-primary" disabled={sending}>
            {sending ? "Enviando…" : "Enviar reporte"}
          </button>
        </div>
      </form>
    </dialog>
  );
}
