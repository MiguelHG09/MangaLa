/**
 * W5A / W5B · HU-03.2 y HU-03.3 (matriz MoSCoW):
 * - PublishOptions: publicar ya, programar el estreno o guardar como borrador, y la mini-encuesta opcional.
 * - NovelStats: palabras, tiempo de lectura y si el capítulo cuenta para el torneo (mínimo 800 palabras).
 * - UnreleasedChapters: borradores y estrenos programados de la obra, para publicarlos, reprogramarlos o borrarlos.
 * - PreviewThemeSwitch: temas Noche / Sepia / Papel del simulador de novela.
 */
import { useState } from "react";
import { Icon } from "../../components/ui";
import {
  ApiError,
  type PublishMode,
  type StudioWorkEntry,
  deleteUnreleasedChapter,
  updateChapterPublication,
} from "../../api/client";

export const NOVEL_MIN_WORDS = 800;
const WORDS_PER_MINUTE = 200;
export const POLL_MAX_OPTIONS = 4;

/** Mismo conteo que el servidor: sin ilustraciones ni marcas de Markdown. */
export function countWords(markdown: string): number {
  return (markdown.replace(/!\[[^\]]*\]\([^)]*\)/g, " ").match(/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu) ?? []).length;
}

export function readingMinutes(words: number): number {
  return words ? Math.max(1, Math.ceil(words / WORDS_PER_MINUTE)) : 0;
}

/** "2026-12-10T19:30" (hora local del autor) → ISO con zona horaria para el servidor. */
export function localToIso(local: string): string | null {
  if (!local) return null;
  const date = new Date(local);
  return Number.isNaN(date.getTime()) ? null : date.toISOString();
}

function toLocalInput(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export function scheduleProblem(local: string): string | null {
  const iso = localToIso(local);
  if (!iso) return "Elige la fecha y hora del estreno.";
  const ms = new Date(iso).getTime() - Date.now();
  if (ms < 5 * 60 * 1000) return "El estreno debe ser al menos 5 minutos en el futuro.";
  if (ms > 90 * 24 * 3600 * 1000) return "El estreno se puede programar hasta 90 días adelante.";
  return null;
}

export function pollProblem(question: string, options: string[]): string | null {
  const q = question.trim();
  const filled = options.map((o) => o.trim()).filter(Boolean);
  if (!q && filled.length === 0) return null;
  if (q.length < 5) return "Escribe la pregunta de la encuesta (5 caracteres o más).";
  if (filled.length < 2) return "La encuesta necesita al menos 2 opciones.";
  if (new Set(filled.map((o) => o.toLowerCase())).size !== filled.length) return "Las opciones de la encuesta no se pueden repetir.";
  return null;
}

export function formatRelease(iso?: string): string {
  if (!iso) return "";
  const date = new Date(iso.endsWith("Z") || /[+-]\d\d:\d\d$/.test(iso) ? iso : `${iso}Z`);
  return date.toLocaleString("es-HN", { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
}

const MODES: { value: PublishMode; label: string; hint: string }[] = [
  { value: "NOW", label: "Publicar ahora", hint: "Los lectores lo ven en cuanto termine la subida." },
  { value: "SCHEDULED", label: "Programar estreno", hint: "Aparece solo en la App en la fecha que elijas." },
  { value: "DRAFT", label: "Guardar borrador", hint: "Nadie lo ve hasta que lo publiques desde esta pantalla." },
];

export function PublishOptions({
  mode,
  onMode,
  scheduledLocal,
  onScheduled,
  pollQuestion,
  onPollQuestion,
  pollOptions,
  onPollOptions,
}: {
  mode: PublishMode;
  onMode: (m: PublishMode) => void;
  scheduledLocal: string;
  onScheduled: (v: string) => void;
  pollQuestion: string;
  onPollQuestion: (v: string) => void;
  pollOptions: string[];
  onPollOptions: (v: string[]) => void;
}) {
  const [pollOpen, setPollOpen] = useState(Boolean(pollQuestion));
  const min = toLocalInput(new Date(Date.now() + 10 * 60 * 1000));
  const max = toLocalInput(new Date(Date.now() + 90 * 24 * 3600 * 1000));
  const problem = mode === "SCHEDULED" ? scheduleProblem(scheduledLocal) : null;
  return (
    <div className="publish-options">
      <label className="segment-label">CUÁNDO SE PUBLICA</label>
      <div className="segments" role="radiogroup" aria-label="Cuándo se publica">
        {MODES.map((m) => (
          <button type="button" key={m.value} role="radio" aria-checked={mode === m.value} className={mode === m.value ? "active" : ""} onClick={() => onMode(m.value)}>
            {m.label}
          </button>
        ))}
      </div>
      <small className="publish-hint">{MODES.find((m) => m.value === mode)?.hint}</small>
      {mode === "SCHEDULED" && (
        <label className="web-field">
          <span>Fecha y hora del estreno (tu hora local)</span>
          <input type="datetime-local" value={scheduledLocal} min={min} max={max} onChange={(e) => onScheduled(e.target.value)} aria-invalid={Boolean(problem)} />
          {problem ? <small className="field-error">{problem}</small> : <small>Se publica solo a esa hora; puedes cambiarla mientras no llegue.</small>}
        </label>
      )}

      <div className="poll-builder">
        <button type="button" className="chip-btn ghost" onClick={() => setPollOpen(!pollOpen)} aria-expanded={pollOpen}>
          <Icon name="bar-chart" size={14} /> {pollOpen ? "Quitar mini-encuesta" : "Agregar mini-encuesta para los lectores (opcional)"}
        </button>
        {pollOpen && (
          <div className="poll-fields">
            <label className="web-field">
              <span>Pregunta</span>
              <input value={pollQuestion} maxLength={140} placeholder="Ej. ¿Quién crees que ayudará a Tulín?" onChange={(e) => onPollQuestion(e.target.value)} />
            </label>
            {pollOptions.map((option, i) => (
              <label className="web-field poll-option" key={i}>
                <span>Opción {i + 1}</span>
                <div className="poll-option-row">
                  <input
                    value={option}
                    maxLength={80}
                    placeholder={i < 2 ? "Obligatoria" : "Opcional"}
                    onChange={(e) => onPollOptions(pollOptions.map((o, j) => (j === i ? e.target.value : o)))}
                  />
                  {pollOptions.length > 2 && (
                    <button type="button" className="chip-btn ghost" aria-label={`Quitar opción ${i + 1}`} onClick={() => onPollOptions(pollOptions.filter((_, j) => j !== i))}>
                      <Icon name="trash" size={13} />
                    </button>
                  )}
                </div>
              </label>
            ))}
            {pollOptions.length < POLL_MAX_OPTIONS && (
              <button type="button" className="chip-btn" onClick={() => onPollOptions([...pollOptions, ""])}>
                + Agregar opción
              </button>
            )}
            <small>Los lectores responden al final del capítulo y ven los resultados después de votar. Tú los ves siempre.</small>
          </div>
        )}
      </div>
    </div>
  );
}

/** Si el capítulo cuenta para el torneo (el editor ya muestra las palabras y el tiempo de lectura). */
export function NovelStats({ words }: { words: number }) {
  const missing = NOVEL_MIN_WORDS - words;
  return (
    <div className={`novel-stats${missing > 0 ? "" : " ok"}`} role="status">
      <span className="novel-stats-tournament">
        <Icon name={missing > 0 ? "alert-triangle" : "trophy"} size={14} />
        {missing > 0 ? `Faltan ${missing} palabras para que cuente en el torneo (mínimo ${NOVEL_MIN_WORDS})` : "Cuenta para el torneo"}
      </span>
    </div>
  );
}

export type PreviewTheme = "OLED" | "SEPIA" | "PAPEL";
export const PREVIEW_THEME_LABEL: Record<PreviewTheme, string> = { OLED: "Noche", SEPIA: "Sepia", PAPEL: "Papel" };

export function PreviewThemeSwitch({ value, onChange }: { value: PreviewTheme; onChange: (t: PreviewTheme) => void }) {
  return (
    <div className="segments preview-themes" role="radiogroup" aria-label="Tema del lector en el simulador">
      {(Object.keys(PREVIEW_THEME_LABEL) as PreviewTheme[]).map((t) => (
        <button type="button" key={t} role="radio" aria-checked={value === t} className={value === t ? "active" : ""} onClick={() => onChange(t)}>
          {PREVIEW_THEME_LABEL[t]}
        </button>
      ))}
    </div>
  );
}

type Chapter = StudioWorkEntry["chapters"][number];

export function UnreleasedChapters({
  workId,
  chapters,
  onUpdated,
  onDeleted,
}: {
  workId: number;
  chapters: Chapter[];
  onUpdated: (chapter: Chapter) => void;
  onDeleted: (chapterId: number) => void;
}) {
  const [busy, setBusy] = useState<number | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [when, setWhen] = useState("");
  const [error, setError] = useState("");
  const pending = chapters.filter((c) => c.publication === "DRAFT" || c.publication === "SCHEDULED").sort((a, b) => a.chapter_number - b.chapter_number);
  if (!pending.length) return null;

  const run = async (chapter: Chapter, action: () => Promise<void>) => {
    setBusy(chapter.id);
    setError("");
    try {
      await action();
      setEditing(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "No se pudo completar. Inténtalo de nuevo.");
    } finally {
      setBusy(null);
    }
  };

  return (
    <section className="card unreleased-card">
      <div className="panel-title">
        <div>
          <small>SIN PUBLICAR</small>
          <h2>Borradores y estrenos programados</h2>
        </div>
        <span>{pending.length}</span>
      </div>
      {error && (
        <div className="form-alert form-alert-error" role="alert">
          <Icon name="alert-triangle" size={16} />
          <span>{error}</span>
        </div>
      )}
      <ul className="unreleased-list">
        {pending.map((c) => (
          <li key={c.id}>
            <div>
              <b>
                Cap. {c.chapter_number} · {c.title}
              </b>
              <small>
                {c.publication === "SCHEDULED" ? (
                  <>
                    <Icon name="calendar" size={12} /> Estreno el {formatRelease(c.published_at)}
                  </>
                ) : (
                  <>
                    <Icon name="edit" size={12} /> Borrador: los lectores no lo ven
                  </>
                )}
                {c.has_poll ? " · con encuesta" : ""}
              </small>
              {editing === c.id && (
                <div className="unreleased-schedule">
                  <input type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} aria-label={`Nueva fecha de estreno del capítulo ${c.chapter_number}`} />
                  <button
                    type="button"
                    className="chip-btn is-on"
                    disabled={busy === c.id || Boolean(scheduleProblem(when))}
                    onClick={() =>
                      void run(c, async () => {
                        const res = await updateChapterPublication(workId, c.id, "SCHEDULED", localToIso(when) ?? undefined);
                        onUpdated(res.chapter);
                      })
                    }
                  >
                    Guardar fecha
                  </button>
                  {scheduleProblem(when) && when ? <small className="field-error">{scheduleProblem(when)}</small> : null}
                </div>
              )}
            </div>
            <div className="unreleased-actions">
              <button
                type="button"
                className="chip-btn is-on"
                disabled={busy === c.id}
                onClick={() =>
                  void run(c, async () => {
                    const res = await updateChapterPublication(workId, c.id, "NOW");
                    onUpdated(res.chapter);
                  })
                }
              >
                Publicar ahora
              </button>
              <button
                type="button"
                className="chip-btn"
                disabled={busy === c.id}
                onClick={() => {
                  setEditing(editing === c.id ? null : c.id);
                  setWhen(toLocalInput(new Date(Date.now() + 24 * 3600 * 1000)));
                }}
              >
                <Icon name="calendar" size={13} /> {c.publication === "SCHEDULED" ? "Cambiar fecha" : "Programar"}
              </button>
              {c.publication === "SCHEDULED" && (
                <button
                  type="button"
                  className="chip-btn ghost"
                  disabled={busy === c.id}
                  onClick={() =>
                    void run(c, async () => {
                      const res = await updateChapterPublication(workId, c.id, "DRAFT");
                      onUpdated(res.chapter);
                    })
                  }
                >
                  Pasar a borrador
                </button>
              )}
              <button
                type="button"
                className="chip-btn ghost danger"
                disabled={busy === c.id}
                onClick={() => {
                  if (!window.confirm(`¿Borrar el capítulo ${c.chapter_number} sin publicar? Esto no se puede deshacer.`)) return;
                  void run(c, async () => {
                    await deleteUnreleasedChapter(workId, c.id);
                    onDeleted(c.id);
                  });
                }}
              >
                <Icon name="trash" size={13} /> Borrar
              </button>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
