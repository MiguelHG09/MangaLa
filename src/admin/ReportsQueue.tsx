/**
 * SA2 (HU-35) — Cola de reportes de la comunidad.
 *
 * Muestra lo que reportaron los lectores (reseñas, comentarios en página, obras y listas curadas)
 * con una vista previa del contenido. El SuperAdmin decide con un motivo obligatorio:
 *  - Ocultar: reseña o comentario ocultos, obra SUSPENDED o lista privada.
 *  - Mantener: el contenido queda igual.
 * La decisión cierra todos los reportes abiertos del mismo contenido y queda en security_audit_logs.
 */
import { useEffect, useState } from "react";
import { Badge, Button, Icon } from "../components/ui";
import { type ContentReportRow, describeApiError, fetchReports, resolveReport } from "./adminApi";

type Filter = "OPEN" | "RESOLVED";

const HIDE_LABEL: Record<ContentReportRow["targetType"], string> = {
  REVIEW: "Ocultar reseña",
  PAGE_COMMENT: "Ocultar comentario",
  WORK: "Suspender obra",
  CURATED_LIST: "Volver privada la lista",
};

const RESOLVED_LABEL: Record<string, { text: string; tone: "jade" | "gold" | "danger" }> = {
  RESOLVED_HIDDEN: { text: "Contenido ocultado", tone: "danger" },
  RESOLVED_KEPT: { text: "Contenido mantenido", tone: "jade" },
};

export function ReportsQueue({
  notify,
  onResolved,
}: {
  notify: (msg: string, actionCode: string, target: string) => void;
  /** Recarga el catálogo y la bitácora (una obra suspendida cambia SA2 y SA5). */
  onResolved: () => void;
}) {
  const [filter, setFilter] = useState<Filter>("OPEN");
  const [rows, setRows] = useState<ContentReportRow[]>([]);
  const [openCount, setOpenCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notes, setNotes] = useState<Record<number, string>>({});
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = async (which: Filter) => {
    setLoading(true);
    try {
      const snapshot = await fetchReports(which);
      setRows(snapshot.reports);
      setOpenCount(snapshot.openCount);
      setError("");
    } catch (err) {
      setError(`No se pudo cargar la cola de reportes: ${describeApiError(err)}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load(filter);
  }, [filter]);

  const decide = async (row: ContentReportRow, decision: "HIDE" | "KEEP") => {
    const note = (notes[row.id] ?? "").trim();
    if (note.length < 5) {
      setError(`Reporte #${row.id}: escribe el motivo de tu decisión (mínimo 5 caracteres). Queda en la bitácora.`);
      return;
    }
    setBusyId(row.id);
    try {
      await resolveReport(row.id, decision, note);
      notify(
        decision === "HIDE"
          ? `${HIDE_LABEL[row.targetType]}: reporte #${row.id} resuelto.`
          : `Reporte #${row.id} resuelto: el contenido se mantiene.`,
        "CONTENT_REPORT_RESOLVED",
        `${row.targetLabel} #${row.targetId}`,
      );
      setNotes((prev) => {
        const next = { ...prev };
        delete next[row.id];
        return next;
      });
      await load(filter);
      onResolved();
    } catch (err) {
      setError(`No se pudo resolver el reporte #${row.id}: ${describeApiError(err)}`);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className="card" style={{ marginBottom: "20px" }}>
      <div className="panel-title">
        <div>
          <small>COLA DE MODERACIÓN DE LA COMUNIDAD (TABLA content_reports)</small>
          <h2>Reportes de reseñas, comentarios, obras y listas</h2>
        </div>
        <Badge tone={openCount ? "gold" : "jade"}>
          {openCount} {openCount === 1 ? "reporte abierto" : "reportes abiertos"}
        </Badge>
      </div>

      <div className="mod-toolbar">
        <div className="mod-filter" role="group" aria-label="Filtrar reportes">
          <button type="button" className={filter === "OPEN" ? "active" : ""} onClick={() => setFilter("OPEN")}>
            Abiertos
          </button>
          <button type="button" className={filter === "RESOLVED" ? "active" : ""} onClick={() => setFilter("RESOLVED")}>
            Resueltos
          </button>
        </div>
        <button type="button" className="mod-link" onClick={() => void load(filter)} disabled={loading}>
          <Icon name="refresh" size={14} /> Actualizar
        </button>
      </div>

      {error && (
        <p className="mod-error" role="alert">
          {error}
        </p>
      )}

      <div className="mod-queue">
        {loading && rows.length === 0 && <p className="mod-empty">Cargando reportes…</p>}
        {!loading && rows.length === 0 && !error && (
          <p className="mod-empty">
            {filter === "OPEN"
              ? "No hay reportes pendientes. Cuando un lector reporte contenido desde la app o el Studio, aparece aquí."
              : "Todavía no hay reportes resueltos."}
          </p>
        )}

        {rows.map((row) => {
          const resolved = RESOLVED_LABEL[row.status];
          return (
            <article key={row.id} className="mod-item">
              <div className="mod-item-head">
                <Badge tone="dark">{row.targetLabel}</Badge>
                <Badge tone="gold">{row.reasonLabel}</Badge>
                {row.status === "OPEN" && row.sameTargetOpen > 1 && (
                  <Badge tone="danger">{row.sameTargetOpen} reportes de este contenido</Badge>
                )}
                <small>
                  #{row.id} · reportado por {row.reporter} · {row.createdAt}
                </small>
              </div>

              {row.target.exists ? (
                <>
                  <blockquote className="mod-quote">{row.target.text || "(sin texto)"}</blockquote>
                  <p className="mod-meta">
                    {row.target.author ? `De ${row.target.author}` : "Autor desconocido"}
                    {row.target.workTitle ? ` · en «${row.target.workTitle}»` : ""}
                    {row.target.context ? ` · ${row.target.context}` : ""}
                    {row.target.hasSpoilers ? " · su autor lo marcó como spoiler" : ""}
                    {row.target.isHidden ? " · ya no es visible para los lectores" : ""}
                  </p>
                </>
              ) : (
                <p className="mod-meta">El contenido reportado ya no existe.</p>
              )}

              {row.details && <p className="mod-meta">Quien reporta dice: «{row.details}»</p>}

              {row.status === "OPEN" ? (
                <div className="mod-actions">
                  <input
                    aria-label={`Motivo de la decisión sobre el reporte ${row.id}`}
                    placeholder="Motivo de tu decisión (queda en la bitácora)"
                    maxLength={300}
                    value={notes[row.id] ?? ""}
                    onChange={(e) => setNotes((prev) => ({ ...prev, [row.id]: e.target.value }))}
                  />
                  <Button gold disabled={busyId === row.id} onClick={() => void decide(row, "HIDE")}>
                    <Icon name="eye-off" size={14} /> {HIDE_LABEL[row.targetType]}
                  </Button>
                  <Button disabled={busyId === row.id} onClick={() => void decide(row, "KEEP")}>
                    <Icon name="eye" size={14} /> Mantener
                  </Button>
                </div>
              ) : (
                <p className="mod-meta">
                  {resolved && <Badge tone={resolved.tone}>{resolved.text}</Badge>}{" "}
                  {row.resolvedBy ? `por ${row.resolvedBy}` : ""}
                  {row.resolutionNote ? `: ${row.resolutionNote}` : ""}
                </p>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}
