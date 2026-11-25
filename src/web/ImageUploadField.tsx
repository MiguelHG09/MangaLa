/**
 * Campo para subir una imagen (avatar o banner) con vista previa.
 * La imagen se sube al elegirla (POST /api/auth/me/media) y el servidor la guarda como WebP limpia.
 * "Quitar" solo la vacía en el formulario: se borra al guardar los cambios.
 */
import { useRef, useState } from "react";
import { Button, Icon } from "../components/ui";
import { ApiError, uploadMyMedia } from "../api/client";

const LIMIT_MB: Record<"avatar" | "banner", number> = { avatar: 5, banner: 8 };

export function ImageUploadField({
  label,
  kind,
  target,
  value,
  onChange,
}: {
  label: string;
  kind: "avatar" | "banner";
  target: "mangala" | "account";
  value: string;
  onChange: (url: string) => void;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const pick = async (file: File | undefined) => {
    if (!file) return;
    setError("");
    if (file.size > LIMIT_MB[kind] * 1024 * 1024) {
      setError(`La imagen pesa más de ${LIMIT_MB[kind]} MB.`);
      return;
    }
    setBusy(true);
    try {
      const res = await uploadMyMedia(file, kind, target);
      onChange(res.url);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo subir la imagen.");
    } finally {
      setBusy(false);
      if (input.current) input.current.value = "";
    }
  };

  return (
    <div className="web-field image-upload">
      <span>{label}</span>
      <div className={`image-upload-preview image-upload-${kind}`}>
        {value ? <img src={value} alt={`${label} actual`} /> : <small>Sin imagen</small>}
      </div>
      <div className="image-upload-actions">
        <input
          ref={input}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="sr-only"
          aria-label={`Elegir ${label.toLowerCase()}`}
          onChange={(e) => void pick(e.target.files?.[0])}
        />
        <Button disabled={busy} onClick={() => input.current?.click()}>
          <Icon name="upload" size={14} /> {busy ? "Subiendo…" : value ? "Cambiar" : "Subir"}
        </Button>
        {value && !busy && (
          <Button onClick={() => onChange("")}>
            <Icon name="trash" size={14} /> Quitar
          </Button>
        )}
      </div>
      <small>JPG, PNG o WebP · hasta {LIMIT_MB[kind]} MB</small>
      {error && (
        <small className="mod-error" role="alert">
          {error}
        </small>
      )}
    </div>
  );
}
