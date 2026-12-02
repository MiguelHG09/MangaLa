/**
 * W3 · HU-24: reseñas reales de la obra (GET /api/works/{id}/reviews).
 * El autor (o su dupla) puede destacar hasta 3; la App las muestra primero.
 * También puede reportar una reseña que rompa las reglas (POST /api/reports → cola de SA2).
 */
import { useEffect, useState } from "react";
import { Icon } from "../../components/ui";
import { ApiError, featureReview, fetchWorkReviews, type WorkReview } from "../../api/client";
import { ReportDialog } from "./ReportDialog";

const MAX_FEATURED = 3;
const fmtDate = new Intl.DateTimeFormat("es-HN", { day: "numeric", month: "short" });

function initialsOf(name: string | null) {
  const clean = (name ?? "?").replace(/^@/, "");
  return clean.slice(0, 2).toUpperCase();
}

export function ReviewsPanel({ workId }: { workId: number | null }) {
  const [reviews, setReviews] = useState<WorkReview[]>([]);
  const [average, setAverage] = useState<number | null>(null);
  const [state, setState] = useState<"idle" | "loading" | "ready" | "error">("idle");
  const [busyId, setBusyId] = useState<number | null>(null);
  const [message, setMessage] = useState<{ tone: "ok" | "error"; text: string } | null>(null);
  const [reporting, setReporting] = useState<WorkReview | null>(null);
  const [revealed, setRevealed] = useState<Set<number>>(new Set());

  useEffect(() => {
    if (!workId) return;
    let cancelled = false;
    setState("loading");
    setMessage(null);
    fetchWorkReviews(workId, 30)
      .then((res) => {
        if (cancelled) return;
        setReviews(res.reviews);
        setAverage(typeof res.rating?.average === "number" ? res.rating.average : null);
        setState("ready");
      })
      .catch(() => {
        if (!cancelled) setState("error");
      });
    return () => {
      cancelled = true;
    };
  }, [workId]);

  const featuredCount = reviews.filter((r) => r.is_featured).length;

  const toggleFeatured = async (review: WorkReview) => {
    if (!workId) return;
    setBusyId(review.id);
    setMessage(null);
    try {
      await featureReview(workId, review.id, !review.is_featured);
      setReviews((list) => {
        const next = list.map((r) => (r.id === review.id ? { ...r, is_featured: !review.is_featured } : r));
        // Las destacadas van primero, igual que en la App.
        return [...next].sort((a, b) => Number(b.is_featured) - Number(a.is_featured));
      });
      setMessage({
        tone: "ok",
        text: review.is_featured ? "Quitaste el destacado de la reseña." : "Reseña destacada: la App la muestra primero.",
      });
    } catch (e) {
      setMessage({ tone: "error", text: e instanceof ApiError ? e.message : "No se pudo actualizar la reseña." });
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className="card reader-reviews" aria-labelledby="reviews-title">
      <div className="panel-title">
        <div>
          <small>FEEDBACK CERTIFICADO</small>
          <h2 id="reviews-title">Reseñas de lectores</h2>
        </div>
        {average != null && (
          <span className="reviews-average" aria-label={`Promedio ${average.toFixed(1)} de 5`}>
            {average.toFixed(1)} <Icon name="star" size={14} />
          </span>
        )}
      </div>
      <p className="reviews-hint">
        Destacadas {featuredCount}/{MAX_FEATURED}. Solo cuentan reseñas de lectores con Proof-of-Read; su texto no se puede editar.
      </p>

      {message && (
        <p className={`inline-status ${message.tone === "error" ? "is-error" : "is-ok"}`} role="status" aria-live="polite">
          {message.text}
        </p>
      )}

      {state === "loading" && <p className="block-muted">Cargando reseñas…</p>}
      {state === "error" && <p className="block-muted">No se pudieron cargar las reseñas de esta obra.</p>}
      {state === "ready" && reviews.length === 0 && (
        <div className="empty-block">
          <Icon name="message-square" size={22} />
          <b>Aún no hay reseñas</b>
          <span>Aparecen cuando un lector vota tu obra con reseña después de leerla.</span>
        </div>
      )}

      <div className="reviews-list">
        {reviews.map((r) => {
          const hidden = r.has_spoilers && !revealed.has(r.id);
          return (
            <article key={r.id} className={r.is_featured ? "is-featured" : ""}>
              <div>
                <span className="avatar" aria-hidden="true">
                  {initialsOf(r.author_username)}
                </span>
                <b>
                  @{r.author_username ?? "lector"}
                  {r.reviewer_country ? ` [${r.reviewer_country}]` : ""}
                </b>
                <strong>
                  {r.stars.toFixed(1)} <span aria-hidden="true">★</span>
                </strong>
              </div>
              {hidden ? (
                <button
                  type="button"
                  className="spoiler-reveal"
                  onClick={() => setRevealed((s) => new Set(s).add(r.id))}
                >
                  <Icon name="eye-off" size={14} /> Contiene spoilers · Mostrar
                </button>
              ) : (
                <p>{r.review_text}</p>
              )}
              <small>
                {r.is_featured ? (
                  <>
                    <Icon name="heart" size={13} /> Destacada por ti
                  </>
                ) : (
                  <>
                    <Icon name="check" size={13} /> Lectura verificada
                  </>
                )}
                <span className="review-date">· {fmtDate.format(new Date(r.created_at))}</span>
              </small>
              <div className="review-actions">
                <button
                  type="button"
                  className={`chip-btn ${r.is_featured ? "is-on" : ""}`}
                  aria-pressed={r.is_featured}
                  disabled={busyId === r.id || (!r.is_featured && featuredCount >= MAX_FEATURED)}
                  onClick={() => void toggleFeatured(r)}
                  title={!r.is_featured && featuredCount >= MAX_FEATURED ? "Quita una destacada antes de destacar otra" : undefined}
                >
                  <Icon name="heart" size={14} />
                  {busyId === r.id ? "Guardando…" : r.is_featured ? "Quitar destacado" : "Destacar"}
                </button>
                <button type="button" className="chip-btn ghost" onClick={() => setReporting(r)}>
                  <Icon name="flag" size={14} /> Reportar
                </button>
              </div>
            </article>
          );
        })}
      </div>

      {reporting && (
        <ReportDialog
          targetType="REVIEW"
          targetId={reporting.id}
          excerpt={reporting.review_text}
          onClose={() => setReporting(null)}
          onDone={() => {
            setReporting(null);
            setMessage({ tone: "ok", text: "Reporte enviado. El equipo de moderación lo revisará." });
          }}
        />
      )}
    </section>
  );
}
