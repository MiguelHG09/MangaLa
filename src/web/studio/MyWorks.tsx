/**
 * W4 · "Mis obras": las fichas del autor con su estado de moderación, la portada (HU-12/13)
 * y la inscripción al Torneo Mensual (HU-21, POST /api/works/{id}/enroll).
 */
import { useEffect, useRef, useState } from "react";
import { Badge, Icon } from "../../components/ui";
import {
  ApiError,
  enrollWork,
  fetchEnrollmentOptions,
  uploadWorkCover,
  type EnrollmentOption,
  type StudioWorkEntry,
} from "../../api/client";

const STATUS: Record<string, { label: string; tone: "jade" | "gold" | "dark" | "danger" | "success" | "muted" }> = {
  PUBLISHED: { label: "Publicada", tone: "success" },
  IN_REVIEW: { label: "En revisión", tone: "jade" },
  DRAFT: { label: "Borrador", tone: "muted" },
  REJECTED: { label: "Rechazada", tone: "danger" },
  SUSPENDED: { label: "Suspendida", tone: "danger" },
};

const FORMAT_LABEL: Record<string, string> = {
  MANGA_COMIC: "Manga",
  WEBTOON_VERTICAL: "Webtoon",
  NOVELA_LIGERA: "Novela ligera",
  ONE_SHOT: "One-shot",
  ALL: "Todos los formatos",
};

const LEAGUE_LABEL: Record<string, string> = {
  NOVATOS: "Liga Novatos",
  SERIALIZADOS: "Liga Serializados",
  ABIERTA: "Liga Abierta",
};
const fmtDay = new Intl.DateTimeFormat("es-HN", { day: "numeric", month: "short" });

const COVER_TYPES = ["image/jpeg", "image/png", "image/webp"];
const COVER_MAX_BYTES = 8 * 1024 * 1024;

function errorText(e: unknown, fallback: string) {
  return e instanceof ApiError ? e.message : fallback;
}

function TournamentOptions({ work, onEnrolled }: { work: StudioWorkEntry; onEnrolled: () => void }) {
  const [options, setOptions] = useState<EnrollmentOption[]>([]);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [busy, setBusy] = useState<number | null>(null);
  const [message, setMessage] = useState<{ tone: "ok" | "error"; text: string } | null>(null);

  const load = async () => {
    setState("loading");
    try {
      const res = await fetchEnrollmentOptions(work.work.id);
      setOptions(res.tournaments);
      setState("ready");
    } catch (e) {
      setMessage({ tone: "error", text: errorText(e, "No se pudieron cargar los torneos.") });
      setState("error");
    }
  };

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [work.work.id]);

  const enroll = async (t: EnrollmentOption) => {
    setBusy(t.id);
    setMessage(null);
    try {
      await enrollWork(work.work.id, t.id);
      setMessage({ tone: "ok", text: `«${work.work.title}» compite en ${t.name}.` });
      await load();
      onEnrolled();
    } catch (e) {
      setMessage({ tone: "error", text: errorText(e, "No se pudo inscribir la obra.") });
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="enroll-panel">
      {message && (
        <p className={`inline-status ${message.tone === "error" ? "is-error" : "is-ok"}`} role="status" aria-live="polite">
          {message.text}
        </p>
      )}
      {state === "loading" && <p className="block-muted">Buscando torneos abiertos…</p>}
      {state === "ready" && options.length === 0 && (
        <p className="block-muted">No hay torneos con inscripción abierta en este momento.</p>
      )}
      <ul>
        {options.map((t) => (
          <li key={t.id}>
            <div>
              <b>{t.name}</b>
              <span>
                {LEAGUE_LABEL[t.league] ?? t.league} · {FORMAT_LABEL[t.format] ?? t.format} ·{" "}
                {t.status === "ACTIVE" ? "En curso" : "Programado"} · inscripciones hasta{" "}
                {fmtDay.format(new Date(t.genre_freeze_at))}
              </span>
              {!t.enrolled && t.reason && <small>{t.reason}</small>}
            </div>
            {t.enrolled ? (
              <Badge tone={t.is_disqualified ? "danger" : "success"}>
                {t.is_disqualified ? "Descalificada" : "Inscrita"}
              </Badge>
            ) : (
              <button
                type="button"
                className="btn btn-primary enroll-btn"
                disabled={!t.can_enroll || busy !== null}
                onClick={() => void enroll(t)}
              >
                {busy === t.id ? "Inscribiendo…" : "Inscribir"}
              </button>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

function WorkRow({
  entry,
  onChanged,
  onUpload,
}: {
  entry: StudioWorkEntry;
  onChanged: () => void;
  onUpload: (workId: number) => void;
}) {
  const [open, setOpen] = useState(false);
  const [coverUrl, setCoverUrl] = useState(entry.work.cover_url || "");
  const [coverBusy, setCoverBusy] = useState(false);
  const [coverMsg, setCoverMsg] = useState<{ tone: "ok" | "error"; text: string } | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const status = STATUS[entry.work.moderation_status] ?? { label: entry.work.moderation_status, tone: "dark" as const };
  const published = entry.work.moderation_status === "PUBLISHED";
  const enrolledCount = entry.tournament_enrollments?.length ?? 0;

  const changeCover = async (file: File) => {
    if (!COVER_TYPES.includes(file.type) || file.size > COVER_MAX_BYTES) {
      setCoverMsg({ tone: "error", text: "La portada debe ser JPG, PNG o WebP de hasta 8 MB." });
      return;
    }
    setCoverBusy(true);
    setCoverMsg(null);
    try {
      const res = await uploadWorkCover(entry.work.id, file);
      setCoverUrl(`${res.cover_url}${res.cover_url.includes("?") ? "&" : "?"}v=${Date.now()}`);
      setCoverMsg({ tone: "ok", text: "Portada actualizada." });
    } catch (e) {
      setCoverMsg({ tone: "error", text: errorText(e, "No se pudo subir la portada.") });
    } finally {
      setCoverBusy(false);
    }
  };

  return (
    <li className="my-work">
      <div className="my-work-row">
        <div className="my-work-cover">
          {coverUrl ? <img src={coverUrl} alt="" width={44} height={62} loading="lazy" decoding="async" /> : <Icon name="book" size={20} />}
        </div>
        <div className="my-work-info">
          <b>{entry.work.title}</b>
          <span>
            {FORMAT_LABEL[entry.work.format] ?? entry.work.format} · {entry.chapters.length}{" "}
            {entry.chapters.length === 1 ? "capítulo" : "capítulos"}
            {enrolledCount ? ` · en ${enrolledCount} ${enrolledCount === 1 ? "torneo" : "torneos"}` : ""}
          </span>
        </div>
        <Badge tone={status.tone}>{status.label}</Badge>
        <div className="my-work-actions">
          <button type="button" className="chip-btn" disabled={coverBusy} onClick={() => input.current?.click()}>
            <Icon name="image" size={14} /> {coverBusy ? "Subiendo…" : coverUrl ? "Portada" : "Subir portada"}
          </button>
          <input
            ref={input}
            type="file"
            hidden
            accept={COVER_TYPES.join(",")}
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) void changeCover(f);
              e.target.value = "";
            }}
          />
          <button type="button" className="chip-btn" onClick={() => onUpload(entry.work.id)}>
            <Icon name="upload" size={14} /> Capítulo
          </button>
          <button
            type="button"
            className={`chip-btn ${open ? "is-on" : ""}`}
            aria-expanded={open}
            disabled={!published}
            title={published ? undefined : "Solo las obras publicadas pueden competir"}
            onClick={() => setOpen((v) => !v)}
          >
            <Icon name="trophy" size={14} /> Torneo
          </button>
        </div>
      </div>
      {coverMsg && (
        <p className={`inline-status ${coverMsg.tone === "error" ? "is-error" : "is-ok"}`} role="status">
          {coverMsg.text}
        </p>
      )}
      {open && published && <TournamentOptions work={entry} onEnrolled={onChanged} />}
    </li>
  );
}

export function MyWorks({
  works,
  state,
  onChanged,
  onUpload,
}: {
  works: StudioWorkEntry[];
  state: "loading" | "ready" | "error";
  onChanged: () => void;
  onUpload: (workId: number) => void;
}) {
  return (
    <section className="card my-works" aria-labelledby="my-works-title">
      <div className="panel-title">
        <div>
          <small>TU CATÁLOGO</small>
          <h2 id="my-works-title">Mis obras</h2>
        </div>
        <span>{state === "ready" ? `${works.length} ${works.length === 1 ? "obra" : "obras"}` : ""}</span>
      </div>
      {state === "loading" && <p className="block-muted">Cargando tus obras…</p>}
      {state === "error" && <p className="block-muted">No pudimos cargar tus obras.</p>}
      {state === "ready" && works.length === 0 && (
        <div className="empty-block">
          <Icon name="book" size={22} />
          <b>Todavía no tienes obras</b>
          <span>Completa la ficha de abajo: la obra entra a revisión y aquí podrás seguir su estado.</span>
        </div>
      )}
      <ul className="my-works-list">
        {works.map((w) => (
          <WorkRow key={w.work.id} entry={w} onChanged={onChanged} onUpload={onUpload} />
        ))}
      </ul>
      <p className="my-works-note">
        <Icon name="trophy" size={14} /> Una obra puede competir en el Torneo Mensual cuando el equipo editorial la
        publica. La Liga Novatos es para tu primera obra o tus primeros 3 meses como Mangala.
      </p>
    </section>
  );
}
