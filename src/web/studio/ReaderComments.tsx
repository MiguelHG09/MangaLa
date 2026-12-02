/**
 * W5 · HU-20: comentarios de los lectores en las páginas de la obra (vista del autor).
 * GET /api/works/{id}/comments y botón para reportarlos (POST /api/reports, PAGE_COMMENT).
 */
import { useEffect, useState } from "react";
import { Icon } from "../../components/ui";
import { fetchAuthorWorkComments, type ReaderPageComment } from "../../api/client";
import { ReportDialog } from "./ReportDialog";

const PAGE_SIZE = 20;
const fmtWhen = new Intl.DateTimeFormat("es-HN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

export function ReaderComments({ workId, workTitle }: { workId: number | null; workTitle?: string }) {
  const [comments, setComments] = useState<ReaderPageComment[]>([]);
  const [state, setState] = useState<"idle" | "loading" | "ready" | "error">("idle");
  const [hasMore, setHasMore] = useState(false);
  const [reporting, setReporting] = useState<ReaderPageComment | null>(null);
  const [reported, setReported] = useState<Set<number>>(new Set());
  const [revealed, setRevealed] = useState<Set<number>>(new Set());

  const load = async (offset: number) => {
    if (!workId) return;
    setState("loading");
    try {
      const res = await fetchAuthorWorkComments(workId, PAGE_SIZE, offset);
      setComments((prev) => (offset === 0 ? res.comments : [...prev, ...res.comments]));
      setHasMore(res.comments.length === PAGE_SIZE);
      setState("ready");
    } catch {
      setState("error");
    }
  };

  useEffect(() => {
    setComments([]);
    setReported(new Set());
    void load(0);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [workId]);

  return (
    <section className="card reader-comments" aria-labelledby="comments-title">
      <div className="panel-title">
        <div>
          <small>COMUNIDAD · HU-20</small>
          <h2 id="comments-title">Comentarios de lectores{workTitle ? ` en ${workTitle}` : ""}</h2>
        </div>
        <button type="button" className="chip-btn ghost" onClick={() => void load(0)} disabled={state === "loading"}>
          <Icon name="refresh" size={14} /> Actualizar
        </button>
      </div>

      {state === "error" && (
        <p className="block-muted" role="alert">
          No se pudieron cargar los comentarios. Pulsa Actualizar para intentarlo de nuevo.
        </p>
      )}
      {state === "ready" && comments.length === 0 && (
        <div className="empty-block">
          <Icon name="message-square" size={22} />
          <b>Sin comentarios todavía</b>
          <span>Los lectores comentan página por página desde la App. Aquí verás los más recientes.</span>
        </div>
      )}

      <ul className="comment-list">
        {comments.map((c) => {
          const hidden = c.has_spoilers && !revealed.has(c.id);
          return (
            <li key={c.id}>
              <div className="comment-meta">
                <b>@{c.author.username ?? "lector"}</b>
                <span>
                  Cap. {c.chapter_number} · Pág. {c.page_number} · {fmtWhen.format(new Date(c.created_at))}
                </span>
              </div>
              {hidden ? (
                <button
                  type="button"
                  className="spoiler-reveal"
                  onClick={() => setRevealed((s) => new Set(s).add(c.id))}
                >
                  <Icon name="eye-off" size={14} /> Marcado como spoiler · Mostrar
                </button>
              ) : (
                <p>{c.text}</p>
              )}
              <div className="comment-foot">
                <span>
                  <Icon name="heart" size={13} /> {c.likes_count}
                </span>
                {c.is_mine ? (
                  <span>Tu comentario</span>
                ) : reported.has(c.id) ? (
                  <span className="comment-reported">
                    <Icon name="check" size={13} /> Reportado
                  </span>
                ) : (
                  <button type="button" className="chip-btn ghost" onClick={() => setReporting(c)}>
                    <Icon name="flag" size={14} /> Reportar
                  </button>
                )}
              </div>
            </li>
          );
        })}
      </ul>
      {state === "loading" && (
        <p className="block-muted" role="status">
          Cargando comentarios…
        </p>
      )}
      {hasMore && state === "ready" && (
        <button type="button" className="btn btn-secondary load-more" onClick={() => void load(comments.length)}>
          Ver más comentarios
        </button>
      )}

      {reporting && (
        <ReportDialog
          targetType="PAGE_COMMENT"
          targetId={reporting.id}
          excerpt={reporting.text}
          onClose={() => setReporting(null)}
          onDone={() => {
            setReported((s) => new Set(s).add(reporting.id));
            setReporting(null);
          }}
        />
      )}
    </section>
  );
}
