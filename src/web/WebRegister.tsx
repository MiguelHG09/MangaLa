/**
 * W2 · HU-01 / HU-02: Crear cuenta desde la web (correo, contraseña segura, fecha de nacimiento,
 * país y al menos 3 #Tags). La edad (+16) la calcula el servidor y la fecha de nacimiento ya no se
 * puede cambiar después. Al terminar, la sesión queda iniciada y sigue la activación Mangala (HU-04).
 */
import { useEffect, useState } from "react";
import {
  ApiError,
  fetchAuthOptions,
  registerAccount,
  saveSessionToken,
  type AuthOptions,
} from "../api/client";
import type { SessionUser } from "../admin/SuperAdmin";
import { Button, Icon } from "../components/ui";

function describe(error: unknown) {
  if (error instanceof ApiError) return error.message;
  return "No pudimos crear tu cuenta. Revisa tu conexión e inténtalo de nuevo.";
}

export function WebRegister({ onRegistered }: { onRegistered: (user: SessionUser) => void }) {
  const [options, setOptions] = useState<AuthOptions | null>(null);
  const [loadError, setLoadError] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [birthDate, setBirthDate] = useState("");
  const [country, setCountry] = useState("HN");
  const [tags, setTags] = useState<string[]>([]);
  const [showErrors, setShowErrors] = useState(false);
  const [busy, setBusy] = useState(false);
  const [apiError, setApiError] = useState("");

  useEffect(() => {
    fetchAuthOptions()
      .then(setOptions)
      .catch((e) => setLoadError(describe(e)));
  }, []);

  const rules = options?.rules;
  const minTags = rules?.min_favorite_tags ?? 3;
  const maxTags = rules?.max_favorite_tags ?? 10;
  const minPass = rules?.password_min_length ?? 8;

  const errors: Record<string, string> = {};
  if (!/^[A-Za-z0-9_]{3,30}$/.test(username)) errors.username = "De 3 a 30 letras, números o guion bajo, sin espacios.";
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) errors.email = "Escribe un correo válido.";
  if (password.length < minPass || !/[A-Za-zÁÉÍÓÚáéíóúÑñ]/.test(password) || !/\d/.test(password))
    errors.password = `Mínimo ${minPass} caracteres, con letras y números.`;
  else if (password.toLowerCase() === username.toLowerCase()) errors.password = "No puede ser igual a tu usuario.";
  if (password2 !== password) errors.password2 = "Las contraseñas no coinciden.";
  if (!birthDate) errors.birthDate = "Escribe tu fecha de nacimiento.";
  if (tags.length < minTags) errors.tags = `Elige al menos ${minTags} géneros o #Tags.`;
  const show = (key: string) => (showErrors ? errors[key] : undefined);

  const toggleTag = (slug: string) =>
    setTags((prev) =>
      prev.includes(slug) ? prev.filter((t) => t !== slug) : prev.length >= maxTags ? prev : [...prev, slug],
    );

  const submit = async () => {
    setShowErrors(true);
    setApiError("");
    if (Object.keys(errors).length || busy) return;
    setBusy(true);
    try {
      const res = await registerAccount({
        username: username.trim(),
        email: email.trim(),
        password,
        full_name: fullName.trim(),
        birth_date: birthDate,
        country_code: country,
        favorite_tags: tags,
      });
      saveSessionToken(res.access_token);
      onRegistered({
        username: res.user.username,
        email: res.user.email,
        fullName: res.user.full_name || res.user.username,
        role: res.user.role,
        penName: undefined,
        countryCode: res.user.country_code || country,
      });
    } catch (e) {
      setApiError(describe(e));
    } finally {
      setBusy(false);
    }
  };

  const field = (key: string) =>
    show(key) ? (
      <small className="field-error" role="alert">
        <Icon name="alert-triangle" size={11} /> {show(key)}
      </small>
    ) : null;

  if (loadError) {
    return (
      <div className="form-alert form-alert-error" role="alert">
        <Icon name="alert-triangle" size={18} />
        <div>
          <b>No pudimos cargar el formulario</b>
          <span>{loadError}</span>
        </div>
      </div>
    );
  }

  return (
    <section className="card login-card">
      <form className="login-column" onSubmit={(e) => e.preventDefault()}>
        <div className="column-title">
          <span>01</span>
          <div>
            <h2>Tu cuenta MangaLa</h2>
            <p>Una sola cuenta para la App y el Web Studio</p>
          </div>
        </div>
        <label className="web-field">
          <span>Usuario</span>
          <input value={username} onChange={(e) => setUsername(e.target.value.trim())} autoComplete="username" spellCheck={false} />
          {field("username")}
        </label>
        <label className="web-field">
          <span>Correo electrónico</span>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
          {field("email")}
        </label>
        <label className="web-field">
          <span>Nombre (opcional)</span>
          <input value={fullName} onChange={(e) => setFullName(e.target.value)} autoComplete="name" maxLength={80} />
        </label>
        <div className="two-fields">
          <label className="web-field">
            <span>Contraseña</span>
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />
            {field("password")}
          </label>
          <label className="web-field">
            <span>Repite la contraseña</span>
            <input type="password" value={password2} onChange={(e) => setPassword2(e.target.value)} autoComplete="new-password" />
            {field("password2")}
          </label>
        </div>
      </form>

      <div className="login-column">
        <div className="column-title">
          <span>02</span>
          <div>
            <h2>Edad, país y gustos</h2>
            <p>La fecha de nacimiento no se puede cambiar después</p>
          </div>
        </div>
        <div className="two-fields">
          <label className="web-field">
            <span>Fecha de nacimiento</span>
            <input type="date" value={birthDate} onChange={(e) => setBirthDate(e.target.value)} />
            <small>Menores de 16 no verán obras +16.</small>
            {field("birthDate")}
          </label>
          <label className="web-field">
            <span>País</span>
            <select value={country} onChange={(e) => setCountry(e.target.value)}>
              {(options?.countries ?? [{ code: "HN", name: "Honduras" }]).map((c) => (
                <option key={c.code} value={c.code}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="web-field">
          <span>
            Géneros y #Tags favoritos ({tags.length}/{maxTags}, mínimo {minTags})
          </span>
          <div className="tag-picker">
            {(options?.tags ?? []).map((t) => (
              <button
                type="button"
                key={t.slug}
                className={tags.includes(t.slug) ? "selected" : ""}
                aria-pressed={tags.includes(t.slug)}
                onClick={() => toggleTag(t.slug)}
              >
                {t.display_name}
              </button>
            ))}
          </div>
          {field("tags")}
        </div>
      </div>

      {apiError && (
        <div className="form-alert form-alert-error activation-alert" role="alert">
          <Icon name="alert-triangle" size={18} />
          <div>
            <b>No se creó tu cuenta</b>
            <span>{apiError}</span>
          </div>
        </div>
      )}

      <div className="login-action">
        <span>
          <Icon name="lock" /> Sin redes sociales de terceros · Tu contraseña se guarda cifrada (Bcrypt).
        </span>
        <Button primary onClick={() => void submit()} disabled={busy || !options}>
          {busy ? "Creando cuenta…" : "Crear mi cuenta →"}
        </Button>
      </div>
    </section>
  );
}
