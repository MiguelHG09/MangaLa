/**
 * W7 · HU-26: glosario oficial sin spoilers. Crear, editar y borrar términos
 * (POST / PUT / DELETE /api/works/{id}/glossary). El lector ve cada término desde `min_chapter_number`.
 */
import { useEffect, useRef, useState } from "react";
import { Icon } from "../../components/ui";
import {
  ApiError,
  createGlossaryTerm,
  deleteGlossaryTerm,
  updateGlossaryTerm,
  type GlossaryTerm,
} from "../../api/client";

const TERM_MAX = 80;
const DEFINITION_MAX = 600;

interface Draft {
  term: string;
  definition: string;
  min: number;
}

const EMPTY: Draft = { term: "", definition: "", min: 1 };

function initialsOf(text: string) {
  return text
    .split(/[\s_-]+/)
    .map((p) => p[0] ?? "")
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

export function GlossaryEditor({
  workId,
  terms,
  chapterCount,
}: {
  workId: number | null;
  terms: GlossaryTerm[];
  chapterCount: number;
}) {
  const [items, setItems] = useState<GlossaryTerm[]>(terms);
  const [editingId, setEditingId] = useState<number | "new" | null>(null);
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [confirmDelete, setConfirmDelete] = useState<GlossaryTerm | null>(null);
  const termInput = useRef<HTMLInputElement>(null);

  // Solo se reinicia al cambiar de obra o cuando el servidor trae otra lista (no en cada render).
  const termsKey = terms.map((t) => `${t.id}:${t.term}:${t.min_chapter_number}`).join("|");
  useEffect(() => {
    setItems(terms);
    setEditingId(null);
    setError("");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [workId, termsKey]);

  useEffect(() => {
    if (editingId !== null) termInput.current?.focus();
  }, [editingId]);

  const sorted = [...items].sort((a, b) => a.min_chapter_number - b.min_chapter_number || a.term.localeCompare(b.term, "es"));

  const startNew = () => {
    setDraft(EMPTY);
    setEditingId("new");
    setError("");
  };

  const startEdit = (t: GlossaryTerm) => {
    setDraft({ term: t.term, definition: t.definition, min: t.min_chapter_number });
    setEditingId(t.id);
    setError("");
  };

  const validate = () => {
    if (!draft.term.trim()) return "Escribe el término.";
    if (!draft.definition.trim()) return "Escribe la definición.";
    if (draft.min < 1) return "El capítulo debe ser 1 o mayor.";
    const dup = items.some(
      (t) => t.id !== editingId && t.term.toLocaleLowerCase("es") === draft.term.trim().toLocaleLowerCase("es"),
    );
    if (dup) return `«${draft.term.trim()}» ya está en el glosario.`;
    return "";
  };

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!workId || busy) return;
    const problem = validate();
    if (problem) {
      setError(problem);
      return;
    }
    setBusy(true);
    setError("");
    const payload = { term: draft.term.trim(), definition: draft.definition.trim(), min_chapter_number: draft.min };
    try {
      if (editingId === "new") {
        const res = await createGlossaryTerm(workId, payload);
        setItems((list) => [...list, res.term]);
      } else if (typeof editingId === "number") {
        const res = await updateGlossaryTerm(workId, editingId, payload);
        setItems((list) => list.map((t) => (t.id === editingId ? res.term : t)));
      }
      setEditingId(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo guardar el término.");
    } finally {
      setBusy(false);
    }
  };

  const remove = async (t: GlossaryTerm) => {
    if (!workId) return;
    setBusy(true);
    setError("");
    try {
      await deleteGlossaryTerm(workId, t.id);
      setItems((list) => list.filter((x) => x.id !== t.id));
      setConfirmDelete(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo borrar el término.");
    } finally {
      setBusy(false);
    }
  };

  const form = (
    <form className="glossary-form" onSubmit={save}>
      <div className="glossary-form-row">
        <label className="web-field">
          <span>Término</span>
          <input
            ref={termInput}
            name="glossary-term"
            value={draft.term}
            maxLength={TERM_MAX}
            placeholder="Ej. Nahual…"
            autoComplete="off"
            onChange={(e) => setDraft({ ...draft, term: e.target.value })}
          />
        </label>
        <label className="web-field glossary-chapter">
          <span>Visible desde cap.</span>
          <input
            name="glossary-chapter"
            type="number"
            min={1}
            inputMode="numeric"
            value={draft.min}
            onChange={(e) => setDraft({ ...draft, min: Math.max(1, Math.floor(Number(e.target.value) || 1)) })}
          />
        </label>
      </div>
      <label className="web-field">
        <span>
          Definición <em className="char-count">{draft.definition.length}/{DEFINITION_MAX}</em>
        </span>
        <textarea
          name="glossary-definition"
          rows={3}
          value={draft.definition}
          maxLength={DEFINITION_MAX}
          placeholder="Qué significa en tu historia, sin adelantar giros de capítulos posteriores…"
          onChange={(e) => setDraft({ ...draft, definition: e.target.value })}
        />
      </label>
      {draft.min > chapterCount && chapterCount > 0 && (
        <small className="form-hint">
          Tu obra tiene {chapterCount} capítulos: el término quedará oculto hasta que publiques el {draft.min}.
        </small>
      )}
      {error && (
        <p className="inline-status is-error" role="alert">
          {error}
        </p>
      )}
      <div className="glossary-form-actions">
        <button type="button" className="chip-btn ghost" onClick={() => setEditingId(null)} disabled={busy}>
          Cancelar
        </button>
        <button type="submit" className="chip-btn is-on" disabled={busy}>
          <Icon name="check" size={14} /> {busy ? "Guardando…" : editingId === "new" ? "Añadir término" : "Guardar cambios"}
        </button>
      </div>
    </form>
  );

  return (
    <section className="card lore-panel" aria-labelledby="glossary-title">
      <div className="panel-title">
        <div>
          <small>VINCULADO AL LECTOR MÓVIL</small>
          <h2 id="glossary-title">Glosario oficial sin spoilers</h2>
        </div>
        <button type="button" className="chip-btn" onClick={startNew} disabled={!workId || editingId === "new"}>
          <Icon name="plus" size={14} /> Añadir término
        </button>
      </div>

      {editingId === "new" && form}

      {sorted.length === 0 && editingId !== "new" ? (
        <div className="empty-block">
          <Icon name="book" size={22} />
          <b>Glosario vacío</b>
          <span>Explica nombres, lugares o criaturas de tu mundo. El lector los ve sin salir del capítulo.</span>
        </div>
      ) : (
        <ul className="glossary-list">
          {sorted.map((t) =>
            editingId === t.id ? (
              <li key={t.id} className="is-editing">
                {form}
              </li>
            ) : (
              <li key={t.id}>
                <span className="glossary-initials" aria-hidden="true">
                  {initialsOf(t.term)}
                </span>
                <div>
                  <h3>{t.term}</h3>
                  <p>{t.definition}</p>
                  <small>Visible desde el cap. {t.min_chapter_number}</small>
                </div>
                <div className="glossary-actions">
                  <button type="button" className="icon-btn" aria-label={`Editar ${t.term}`} onClick={() => startEdit(t)}>
                    <Icon name="edit" size={15} />
                  </button>
                  <button
                    type="button"
                    className="icon-btn danger"
                    aria-label={`Borrar ${t.term}`}
                    onClick={() => setConfirmDelete(t)}
                  >
                    <Icon name="trash" size={15} />
                  </button>
                </div>
                {confirmDelete?.id === t.id && (
                  <div className="confirm-inline glossary-confirm" role="alertdialog" aria-labelledby={`glossary-del-${t.id}`}>
                    <p id={`glossary-del-${t.id}`}>¿Borrar «{t.term}» del glosario? Los lectores dejarán de verlo.</p>
                    <div>
                      <button type="button" className="chip-btn ghost" onClick={() => setConfirmDelete(null)} disabled={busy}>
                        Cancelar
                      </button>
                      <button type="button" className="chip-btn danger" onClick={() => void remove(t)} disabled={busy}>
                        <Icon name="trash" size={14} /> {busy ? "Borrando…" : "Borrar término"}
                      </button>
                    </div>
                  </div>
                )}
              </li>
            ),
          )}
        </ul>
      )}
      <small className="block-muted">
        El lector solo ve cada término a partir del capítulo indicado, para evitar spoilers.
      </small>

    </section>
  );
}
