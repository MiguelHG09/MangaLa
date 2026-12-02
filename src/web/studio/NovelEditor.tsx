/**
 * W5B · HU-16: editor de novela ligera con formato Markdown e ilustraciones.
 * La ilustración se sube con POST /api/works/{id}/illustrations (media.py: JPG/PNG/WebP, sin EXIF, WebP)
 * y su `markdown` se inserta donde está el cursor. El texto se guarda como `novel_content_md` del capítulo.
 */
import { Fragment, useRef, useState, type ReactNode } from "react";
import { Icon } from "../../components/ui";
import { ApiError, uploadNovelIllustration } from "../../api/client";

const MAX_CHARS = 200_000;
const ILLUSTRATION_TYPES = ["image/jpeg", "image/png", "image/webp"];
const ILLUSTRATION_MAX_BYTES = 15 * 1024 * 1024;

type Tool = { icon: string; label: string; apply: (sel: string) => { text: string; caret?: number } ; block?: boolean };

const TOOLS: Tool[] = [
  { icon: "heading", label: "Subtítulo", block: true, apply: (s) => ({ text: `## ${s || "Subtítulo"}` }) },
  { icon: "bold", label: "Negrita", apply: (s) => ({ text: `**${s || "texto"}**` }) },
  { icon: "italic", label: "Cursiva", apply: (s) => ({ text: `*${s || "texto"}*` }) },
  { icon: "quote", label: "Cita o diálogo interno", block: true, apply: (s) => ({ text: `> ${s || "cita"}` }) },
  { icon: "minus", label: "Separador de escena", block: true, apply: () => ({ text: "* * *" }) },
];

export function NovelEditor({
  workId,
  value,
  onChange,
}: {
  workId: number | null;
  value: string;
  onChange: (next: string) => void;
}) {
  const area = useRef<HTMLTextAreaElement>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState<{ tone: "ok" | "error"; text: string } | null>(null);

  const insert = (build: (selected: string) => string, block = false) => {
    const el = area.current;
    const start = el?.selectionStart ?? value.length;
    const end = el?.selectionEnd ?? value.length;
    const selected = value.slice(start, end);
    let snippet = build(selected);
    if (block) {
      const before = value.slice(0, start);
      if (before && !before.endsWith("\n\n")) snippet = (before.endsWith("\n") ? "\n" : "\n\n") + snippet;
      snippet += "\n\n";
    }
    const next = value.slice(0, start) + snippet + value.slice(end);
    onChange(next.slice(0, MAX_CHARS));
    requestAnimationFrame(() => {
      el?.focus();
      const caret = start + snippet.length;
      el?.setSelectionRange(caret, caret);
    });
  };

  const uploadIllustration = async (file: File) => {
    if (!workId) return;
    if (!ILLUSTRATION_TYPES.includes(file.type)) {
      setStatus({ tone: "error", text: "La ilustración debe ser JPG, PNG o WebP." });
      return;
    }
    if (file.size > ILLUSTRATION_MAX_BYTES) {
      setStatus({ tone: "error", text: "La ilustración pesa más de 15 MB." });
      return;
    }
    setUploading(true);
    setStatus(null);
    try {
      const res = await uploadNovelIllustration(workId, file);
      insert(() => res.markdown, true);
      setStatus({ tone: "ok", text: `Ilustración insertada (${res.width}×${res.height}, guardada como WebP).` });
    } catch (e) {
      setStatus({ tone: "error", text: e instanceof ApiError ? e.message : "No se pudo subir la ilustración." });
    } finally {
      setUploading(false);
    }
  };

  const words = value.trim() ? value.trim().split(/\s+/).length : 0;

  return (
    <div className="novel-editor">
      <div className="editor-toolbar" role="toolbar" aria-label="Formato del texto">
        {TOOLS.map((t) => (
          <button
            key={t.label}
            type="button"
            aria-label={t.label}
            title={t.label}
            onClick={() => insert((s) => t.apply(s).text, t.block)}
          >
            <Icon name={t.icon} size={16} />
          </button>
        ))}
        <span className="toolbar-sep" aria-hidden="true" />
        <button
          type="button"
          className="toolbar-wide"
          disabled={!workId || uploading}
          onClick={() => fileInput.current?.click()}
        >
          <Icon name="image" size={16} /> {uploading ? "Subiendo…" : "Ilustración"}
        </button>
        <input
          ref={fileInput}
          type="file"
          accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
          hidden
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void uploadIllustration(file);
            e.target.value = "";
          }}
        />
      </div>
      <label className="sr-only" htmlFor="novel-text">
        Texto del capítulo
      </label>
      <textarea
        id="novel-text"
        ref={area}
        name="novel-text"
        value={value}
        maxLength={MAX_CHARS}
        onChange={(e) => onChange(e.target.value)}
        placeholder="La noche había caído sobre Copán, pero las piedras no dormían…"
      />
      {status && (
        <p className={`inline-status ${status.tone === "error" ? "is-error" : "is-ok"}`} role="status" aria-live="polite">
          {status.text}
        </p>
      )}
      <small>
        {words.toLocaleString("es-HN")} palabras · {Math.max(1, Math.round(words / 200))} min de lectura estimada ·
        Markdown: ## subtítulo, **negrita**, *cursiva*, &gt; cita
      </small>
    </div>
  );
}

/** Formato en línea: **negrita** y *cursiva*. Sin HTML crudo: todo se arma con nodos de React. */
function inline(text: string, key: string): ReactNode[] {
  const out: ReactNode[] = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let i = 0;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    const tok = m[0];
    out.push(
      tok.startsWith("**") ? <strong key={`${key}-${i++}`}>{tok.slice(2, -2)}</strong> : <em key={`${key}-${i++}`}>{tok.slice(1, -1)}</em>,
    );
    last = m.index + tok.length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

/** Vista previa del capítulo tal como la verá el lector (subconjunto de Markdown del lector M5B). */
export function NovelPreview({ markdown, limit = 12 }: { markdown: string; limit?: number }) {
  const blocks = markdown
    .split(/\n{2,}/)
    .map((b) => b.trim())
    .filter(Boolean)
    .slice(0, limit);
  return (
    <>
      {blocks.map((b, i) => {
        const img = /^!\[([^\]]*)\]\(([^)\s]+)\)$/.exec(b);
        if (img && (img[2].startsWith("/media/") || img[2].startsWith("https://"))) {
          return <img key={i} src={img[2]} alt={img[1] || "Ilustración"} loading="lazy" />;
        }
        if (b === "* * *" || b === "---") return <hr key={i} />;
        if (b.startsWith("#")) {
          return <h4 key={i}>{inline(b.replace(/^#+\s*/, ""), `h${i}`)}</h4>;
        }
        if (b.startsWith(">")) {
          return <blockquote key={i}>{inline(b.replace(/^>\s?/gm, ""), `q${i}`)}</blockquote>;
        }
        return (
          <p key={i}>
            {b.split("\n").map((line, j) => (
              <Fragment key={j}>
                {j > 0 && <br />}
                {inline(line, `p${i}-${j}`)}
              </Fragment>
            ))}
          </p>
        );
      })}
    </>
  );
}
