/**
 * HU-03 · Contraseñas en la web (W2 y W2P):
 * - PasswordRecovery: "¿Olvidaste tu contraseña?" → código de 6 dígitos → contraseña nueva.
 *   El código nunca viene en la respuesta de la API: hoy llega por el canal del servidor
 *   (PASSWORD_RESET_DELIVERY) y, si no llega, el equipo de MangaLa puede dar una temporal desde SA5.
 * - ChangePasswordForm: cambiar la contraseña con sesión. Con `forced` se usa después de entrar con una
 *   contraseña temporal puesta por el SuperAdmin (hay que cambiarla antes de seguir).
 */
import { useState } from "react";
import { changeMyPassword, requestPasswordReset, resetPasswordWithCode } from "../api/client";
import { Button, Icon } from "../components/ui";

const MIN = 8;

/** Mismas reglas que el servidor (validate_password): 8+ caracteres, letras y números. */
export function passwordProblem(password: string, confirm: string, username = ""): string {
  if (password.length < MIN) return `La contraseña debe tener al menos ${MIN} caracteres.`;
  if (!/[A-Za-zÁÉÍÓÚáéíóúÑñ]/.test(password) || !/\d/.test(password)) return "La contraseña debe combinar letras y números.";
  if (username && password.toLowerCase() === username.toLowerCase()) return "La contraseña no puede ser igual a tu usuario.";
  if (password !== confirm) return "Las dos contraseñas no coinciden.";
  return "";
}

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : "Ocurrió un error inesperado. Inténtalo de nuevo.";
}

function Alert({ tone, title, text }: { tone: "ok" | "error"; title?: string; text: string }) {
  return (
    <div className={`form-alert ${tone === "ok" ? "form-alert-ok" : "form-alert-error"}`} role={tone === "error" ? "alert" : "status"}>
      <Icon name={tone === "ok" ? "shield" : "alert-triangle"} size={18} />
      <div>
        {title && <b>{title}</b>}
        <span>{text}</span>
      </div>
    </div>
  );
}

function PasswordInput({
  label,
  value,
  onChange,
  autoComplete,
  show,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  autoComplete: string;
  show: boolean;
}) {
  return (
    <label className="web-field icon-field">
      <span>{label}</span>
      <span>
        <Icon name="key" size={17} />
        <input
          type={show ? "text" : "password"}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="••••••••"
          autoComplete={autoComplete}
        />
      </span>
    </label>
  );
}

export function PasswordRecovery({
  initialIdentifier = "",
  onDone,
  onCancel,
}: {
  initialIdentifier?: string;
  onDone: (message: string) => void;
  onCancel: () => void;
}) {
  const [step, setStep] = useState<"request" | "reset">("request");
  const [identifier, setIdentifier] = useState(initialIdentifier);
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [info, setInfo] = useState("");
  const [error, setError] = useState("");

  const send = async () => {
    setError("");
    setBusy(true);
    try {
      const res = await requestPasswordReset(identifier.trim());
      setInfo(res.detail);
      setStep("reset");
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const reset = async () => {
    const problem = passwordProblem(password, confirm);
    if (problem) {
      setError(problem);
      return;
    }
    setError("");
    setBusy(true);
    try {
      const res = await resetPasswordWithCode(identifier.trim(), code.trim(), password);
      onDone(res.detail);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="card login-card">
      <form className="login-column" onSubmit={(e) => e.preventDefault()}>
        <div className="column-title">
          <span>{step === "request" ? "01" : "02"}</span>
          <div>
            <h2>{step === "request" ? "Recupera tu contraseña" : "Escribe el código"}</h2>
            <p>{step === "request" ? "Te enviaremos un código de 6 dígitos" : "Y elige tu contraseña nueva"}</p>
          </div>
        </div>

        {step === "request" ? (
          <label className="web-field icon-field">
            <span>Usuario o correo electrónico</span>
            <span>
              <Icon name="mail" size={17} />
              <input
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder="tu_usuario o tu@correo.com"
                autoComplete="username"
                spellCheck={false}
              />
            </span>
          </label>
        ) : (
          <>
            {info && <Alert tone="ok" text={info} />}
            <label className="web-field icon-field">
              <span>Código de 6 dígitos</span>
              <span>
                <Icon name="lock" size={17} />
                <input
                  value={code}
                  onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                  placeholder="123456"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                />
              </span>
            </label>
            <PasswordInput label="Contraseña nueva" value={password} onChange={setPassword} autoComplete="new-password" show={show} />
            <PasswordInput label="Repite la contraseña nueva" value={confirm} onChange={setConfirm} autoComplete="new-password" show={show} />
            <label className="mod-meta" style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <input type="checkbox" checked={show} onChange={(e) => setShow(e.target.checked)} /> Mostrar contraseñas
            </label>
          </>
        )}

        {error && <Alert tone="error" title="No se pudo completar" text={error} />}

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          {step === "request" ? (
            <Button primary disabled={busy || !identifier.trim()} onClick={() => void send()}>
              {busy ? "Enviando…" : "Enviar código"}
            </Button>
          ) : (
            <Button primary disabled={busy || code.length !== 6 || !password} onClick={() => void reset()}>
              {busy ? "Guardando…" : "Cambiar contraseña"}
            </Button>
          )}
          {step === "reset" && (
            <Button disabled={busy} onClick={() => void send()}>
              Reenviar código
            </Button>
          )}
          <Button onClick={onCancel}>Volver a iniciar sesión</Button>
        </div>
        <small className="block-muted" style={{ marginTop: 12 }}>
          ¿No te llega el código? Escríbele al equipo de MangaLa: puede darte una contraseña temporal.
        </small>
      </form>
    </section>
  );
}

export function ChangePasswordForm({
  username = "",
  forced = false,
  onChanged,
  onCancel,
}: {
  username?: string;
  forced?: boolean;
  onChanged: (message: string) => void;
  onCancel?: () => void;
}) {
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");

  const save = async () => {
    const problem = passwordProblem(password, confirm, username);
    if (problem) {
      setError(problem);
      return;
    }
    setError("");
    setBusy(true);
    try {
      await changeMyPassword(current, password);
      const message = "Listo: tu contraseña cambió. Cerramos tus sesiones en otros dispositivos.";
      setCurrent("");
      setPassword("");
      setConfirm("");
      setDone(message);
      onChanged(message);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="login-column" onSubmit={(e) => e.preventDefault()}>
      <div className="column-title">
        <span>
          <Icon name="key" size={18} />
        </span>
        <div>
          <h2>{forced ? "Elige tu propia contraseña" : "Cambiar contraseña"}</h2>
          <p>
            {forced
              ? "Entraste con una contraseña temporal del equipo de MangaLa: cámbiala para continuar"
              : "Al cambiarla se cierran tus sesiones en otros dispositivos"}
          </p>
        </div>
      </div>
      <PasswordInput
        label={forced ? "Contraseña temporal" : "Contraseña actual"}
        value={current}
        onChange={setCurrent}
        autoComplete="current-password"
        show={show}
      />
      <PasswordInput label="Contraseña nueva" value={password} onChange={setPassword} autoComplete="new-password" show={show} />
      <PasswordInput label="Repite la contraseña nueva" value={confirm} onChange={setConfirm} autoComplete="new-password" show={show} />
      <label className="mod-meta" style={{ display: "flex", gap: 8, alignItems: "center" }}>
        <input type="checkbox" checked={show} onChange={(e) => setShow(e.target.checked)} /> Mostrar contraseñas
      </label>
      {error && <Alert tone="error" title="No se cambió la contraseña" text={error} />}
      {done && !error && <Alert tone="ok" text={done} />}
      <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
        <Button primary disabled={busy || !current || !password} onClick={() => void save()}>
          {busy ? "Guardando…" : forced ? "Guardar y continuar →" : "Cambiar contraseña"}
        </Button>
        {onCancel && <Button onClick={onCancel}>{forced ? "Salir" : "Cancelar"}</Button>}
      </div>
      <small className="block-muted" style={{ marginTop: 8 }}>
        Mínimo 8 caracteres, con letras y números.
      </small>
    </form>
  );
}
