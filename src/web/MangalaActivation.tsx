/**
 * W2 · HU-04: Activación del perfil de creador Mangala (KYC + Declaración Jurada).
 * Se muestra después de iniciar sesión (o de crear la cuenta) cuando todavía no hay perfil Mangala.
 * 1) Verifica el teléfono con un código OTP (1 teléfono = 1 cuenta). 2) POST /api/auth/activate-mangala.
 * El perfil queda con KYC en revisión hasta que el SuperAdmin lo apruebe en SA5.
 */
import { useState } from "react";
import { Badge, Button, Icon } from "../components/ui";
import { ApiError, activateMangala, type ActivateMangalaPayload, type CollabStatus } from "../api/client";
import type { SessionUser } from "../admin/SuperAdmin";
import { PhoneOtp } from "./PhoneOtp";

export const COLLAB_OPTIONS: { value: CollabStatus; label: string }[] = [
  { value: "CERRADO", label: "No busco dupla por ahora" },
  { value: "ABIERTO_GUIONISTA", label: "Busco guionista" },
  { value: "ABIERTO_ILUSTRADOR", label: "Busco ilustrador" },
];

export const PHONE_PREFIX: Record<string, string> = {
  HN: "+504",
  GT: "+502",
  SV: "+503",
  NI: "+505",
  CR: "+506",
  PA: "+507",
};

export const BANKS_BY_COUNTRY: Record<string, string[]> = {
  HN: ["Banco Atlántida (HN)", "BAC Credomatic (HN)", "Banco Ficohsa (HN)", "Banpaís (HN)", "Banco de Occidente (HN)"],
  GT: ["Banrural (GT)", "Banco Industrial (GT)", "BAC Credomatic (GT)"],
  SV: ["Banco Agrícola (SV)", "Banco Cuscatlán (SV)", "BAC Credomatic (SV)"],
  NI: ["BANPRO (NI)", "Lafise Bancentro (NI)", "BAC Credomatic (NI)"],
  CR: ["Banco Nacional (CR)", "Banco de Costa Rica (CR)", "BAC Credomatic (CR)"],
  PA: ["Banco General (PA)", "Banistmo (PA)", "BAC Credomatic (PA)"],
};

/** Las regalías se liquidan siempre en Lempiras. */
export const SETTLEMENT_CURRENCY = "HNL";
export const CURRENCY_LABEL: Record<string, string> = {
  HNL: "Lempira hondureño (HNL)",
  USD: "Dólar (USD)",
  GTQ: "Quetzal (GTQ)",
  NIO: "Córdoba (NIO)",
  CRC: "Colón (CRC)",
};


export const ROLES: { value: ActivateMangalaPayload["creator_role"]; label: string; hint: string }[] = [
  { value: "INTEGRAL", label: "Integral", hint: "Guion e ilustración" },
  { value: "ILUSTRADOR", label: "Ilustrador", hint: "Dibujas en dupla" },
  { value: "ESCRITOR", label: "Escritor", hint: "Novela ligera o guion" },
];

interface Draft {
  penName: string;
  displayName: string;
  role: ActivateMangalaPayload["creator_role"];
  collab: CollabStatus;
  bank: string;
  accountLast4: string;
  currency: string;
  bio: string;
  oath: boolean;
}

type Errors = Partial<Record<keyof Draft, string>>;

function validate(d: Draft): Errors {
  const e: Errors = {};
  const pen = d.penName.replace(/^@/, "");
  if (!pen) e.penName = "Escribe tu pseudónimo público.";
  else if (!/^[a-z0-9_]{3,24}$/i.test(pen))
    e.penName = "Usa de 3 a 24 letras, números o guion bajo, sin espacios.";
  if (d.displayName.trim().length < 3) e.displayName = "Escribe tu nombre como aparecerá en tus obras.";
  if (!/^\d{4}$/.test(d.accountLast4)) e.accountLast4 = "Escribe los últimos 4 dígitos de tu cuenta.";
  if (d.bio.length > 280) e.bio = "La biografía admite hasta 280 caracteres.";
  if (!d.oath) e.oath = "Debes aceptar la Declaración Jurada para activar tu Estudio.";
  return e;
}

function FieldError({ message, id }: { message?: string; id: string }) {
  if (!message) return null;
  return (
    <small className="field-error" id={id} role="alert">
      <Icon name="alert-triangle" size={11} /> {message}
    </small>
  );
}

function describeActivationError(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 0) return error.message;
    if (error.status === 401) return "Tu sesión expiró. Vuelve a iniciar sesión para activar tu Estudio.";
    return error.message;
  }
  return "Ocurrió un error inesperado al activar tu perfil.";
}

export function MangalaActivation({
  user,
  onActivated,
  onCancel,
}: {
  user: SessionUser;
  onActivated: (user: SessionUser) => void;
  onCancel: () => void;
}) {
  const country = PHONE_PREFIX[user.countryCode] ? user.countryCode : "HN";
  const banks = BANKS_BY_COUNTRY[country];
  const [draft, setDraft] = useState<Draft>({
    penName: user.username.replace(/[^a-z0-9_]/gi, "").slice(0, 24),
    displayName: user.fullName === "Usuario MangaLa" ? "" : user.fullName,
    role: "INTEGRAL",
    collab: "CERRADO",
    bank: banks[0],
    accountLast4: "",
    currency: SETTLEMENT_CURRENCY,
    bio: "",
    oath: false,
  });
  const [showErrors, setShowErrors] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [apiError, setApiError] = useState("");
  const [verifiedPhone, setVerifiedPhone] = useState<string | null>(null);

  const errors = validate(draft);
  const visible = (key: keyof Draft) => (showErrors ? errors[key] : undefined);
  const update = <K extends keyof Draft>(key: K, value: Draft[K]) =>
    setDraft((prev) => ({ ...prev, [key]: value }));

  const submit = async () => {
    setShowErrors(true);
    setApiError("");
    if (Object.keys(errors).length > 0 || submitting) return;
    if (!verifiedPhone) {
      setApiError("Primero verifica tu teléfono con el código que te enviamos.");
      return;
    }
    setSubmitting(true);
    const penName = `@${draft.penName.replace(/^@/, "")}`;
    try {
      const res = await activateMangala({
        pen_name: penName,
        display_name: draft.displayName.trim(),
        creator_role: draft.role,
        phone_e164: verifiedPhone,
        bank_name: draft.bank,
        bank_account_last4: draft.accountLast4,
        bank_currency: draft.currency,
        bio: draft.bio.trim() || undefined,
        collab_status: draft.collab,
        sworn_originality: draft.oath,
      });
      onActivated({
        ...user,
        role: user.role === "READER" ? "MANGALA" : user.role,
        penName: res.mangala_profile?.pen_name || penName,
        fullName: draft.displayName.trim() || user.fullName,
      });
    } catch (error) {
      setApiError(describeActivationError(error));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="card login-card activation-card" aria-labelledby="activation-title">
      <div className="activation-head">
        <div>
          <small>PASO 2 DE 2 · SESIÓN INICIADA COMO @{user.username}</small>
          <h2 id="activation-title">Activa tu Estudio Mangala</h2>
          <p>
            Tu cuenta aún no tiene perfil de creador. Completa estos datos para publicar obras y
            recibir regalías en tu banco local.
          </p>
        </div>
        <Badge tone="gold">KYC · Declaración Jurada</Badge>
      </div>

      <div className="login-column">
        <div className="column-title">
          <span>01</span>
          <div>
            <h2>Identidad pública</h2>
            <p>Así te verán los lectores en la App y en el Torneo</p>
          </div>
        </div>
        <label className="web-field">
          <span>Pseudónimo público</span>
          <span className="prefix-input">
            <b aria-hidden="true">@</b>
            <input
              value={draft.penName.replace(/^@/, "")}
              onChange={(e) => update("penName", e.target.value.trim())}
              autoComplete="nickname"
              spellCheck={false}
              aria-invalid={Boolean(visible("penName"))}
              aria-describedby="err-pen"
            />
          </span>
          <FieldError id="err-pen" message={visible("penName")} />
        </label>
        <label className="web-field">
          <span>Nombre de autor</span>
          <input
            value={draft.displayName}
            onChange={(e) => update("displayName", e.target.value)}
            autoComplete="name"
            placeholder="Ej. Carlos Hernández"
            aria-invalid={Boolean(visible("displayName"))}
            aria-describedby="err-display"
          />
          <FieldError id="err-display" message={visible("displayName")} />
        </label>
        <fieldset className="web-field role-picker">
          <legend>Rol creativo</legend>
          <div role="radiogroup">
            {ROLES.map((r) => (
              <label key={r.value} className={draft.role === r.value ? "selected" : ""}>
                <input
                  type="radio"
                  name="creator_role"
                  value={r.value}
                  checked={draft.role === r.value}
                  onChange={() => update("role", r.value)}
                />
                <b>{r.label}</b>
                <small>{r.hint}</small>
              </label>
            ))}
          </div>
        </fieldset>
        <label className="web-field">
          <span>Dupla creativa</span>
          <select value={draft.collab} onChange={(e) => update("collab", e.target.value as CollabStatus)}>
            {COLLAB_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </label>
        <label className="web-field">
          <span>Biografía corta (opcional)</span>
          <textarea
            rows={3}
            value={draft.bio}
            onChange={(e) => update("bio", e.target.value)}
            placeholder="Qué historias cuentas y de dónde vienes."
            aria-invalid={Boolean(visible("bio"))}
            aria-describedby="err-bio"
          />
          <small>{draft.bio.length}/280</small>
          <FieldError id="err-bio" message={visible("bio")} />
        </label>
      </div>

      <div className="login-column">
        <div className="column-title">
          <span>02</span>
          <div>
            <h2>Verificación y liquidación</h2>
            <p>Un teléfono por cuenta · Retiros a tu banco local</p>
          </div>
        </div>
        <PhoneOtp prefix={PHONE_PREFIX[country]} verifiedPhone={verifiedPhone} onVerified={setVerifiedPhone} />
        <div className="two-fields">
          <label className="web-field">
            <span>Banco</span>
            <select value={draft.bank} onChange={(e) => update("bank", e.target.value)}>
              {banks.map((b) => (
                <option key={b}>{b}</option>
              ))}
            </select>
          </label>
          <label className="web-field">
            <span>Moneda de liquidación</span>
            <select value={draft.currency} onChange={(e) => update("currency", e.target.value)}>
              <option value={SETTLEMENT_CURRENCY}>{CURRENCY_LABEL[SETTLEMENT_CURRENCY]}</option>
            </select>
          </label>
        </div>
        <label className="web-field">
          <span>Últimos 4 dígitos de la cuenta</span>
          <span className="prefix-input">
            <b aria-hidden="true">****-</b>
            <input
              inputMode="numeric"
              maxLength={4}
              placeholder="4821"
              value={draft.accountLast4}
              onChange={(e) => update("accountLast4", e.target.value.replace(/\D/g, ""))}
              aria-invalid={Boolean(visible("accountLast4"))}
              aria-describedby="err-account"
            />
          </span>
          <small>Solo guardamos la cuenta enmascarada.</small>
          <FieldError id="err-account" message={visible("accountLast4")} />
        </label>
        <label className="oath">
          <input
            type="checkbox"
            checked={draft.oath}
            onChange={(e) => update("oath", e.target.checked)}
            aria-describedby="err-oath"
          />
          <span>
            <b>DECLARACIÓN JURADA DE AUTORÍA ORIGINAL</b>Confirmo bajo juramento que las obras que
            publique son 100% originales, sin contenido +18 y cumplen las políticas editoriales de
            MangaLa.
          </span>
        </label>
        <FieldError id="err-oath" message={visible("oath")} />
      </div>

      {apiError && (
        <div className="form-alert form-alert-error activation-alert" role="alert">
          <Icon name="alert-triangle" size={18} />
          <div>
            <b>No se activó tu perfil</b>
            <span>{apiError}</span>
          </div>
        </div>
      )}

      <div className="login-action">
        <span>
          <Icon name="shield" /> El equipo de MangaLa revisa tu verificación KYC.
        </span>
        <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
          <Button onClick={onCancel} disabled={submitting}>
            Ahora no
          </Button>
          <Button primary onClick={() => void submit()} disabled={!draft.oath || !verifiedPhone || submitting}>
            {submitting ? "Activando…" : "Activar mi Estudio Mangala →"}
          </Button>
        </div>
      </div>
    </section>
  );
}
