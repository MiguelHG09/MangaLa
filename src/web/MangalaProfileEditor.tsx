/**
 * W2P · HU-04 (DoD-2 y DoD-3): "Mi perfil Mangala" en el Web Studio.
 * Edita solo los campos editables (pseudónimo, nombre, rol, dupla, bio, avatar, banner, redes y cuenta de
 * cobro). La verificación KYC, los saldos y las estadísticas no se pueden editar (el backend los rechaza).
 * Cambiar la cuenta de cobro de un perfil verificado lo devuelve a revisión KYC antes del próximo retiro.
 */
import { useContext, useEffect, useState } from "react";
import {
  ApiError,
  fetchMyProfile,
  updateMangalaProfile,
  type CollabStatus,
  type CreatorRole,
  type MangalaProfileData,
} from "../api/client";
import { Badge, Button, Icon } from "../components/ui";
import {
  BANKS_BY_COUNTRY,
  COLLAB_OPTIONS,
  CURRENCY_LABEL,
  PHONE_PREFIX,
  ROLES,
  SETTLEMENT_CURRENCY,
} from "./MangalaActivation";
import { ImageUploadField } from "./ImageUploadField";
import { ChangePasswordForm } from "./PasswordForms";
import { PhoneOtp } from "./PhoneOtp";
import { StudioSession, StudioSidebar, type WebView } from "./StudioViews";

const SOCIAL: { key: string; label: string; placeholder: string }[] = [
  { key: "instagram", label: "Instagram", placeholder: "@tu_usuario" },
  { key: "tiktok", label: "TikTok", placeholder: "@tu_usuario" },
  { key: "x", label: "X", placeholder: "@tu_usuario" },
  { key: "youtube", label: "YouTube", placeholder: "@tu_canal" },
  { key: "facebook", label: "Facebook", placeholder: "tu.pagina" },
  { key: "web", label: "Página web", placeholder: "https://…" },
];
const KYC: Record<string, { label: string; tone: "jade" | "gold" | "danger" }> = {
  VERIFIED: { label: "KYC verificado", tone: "jade" },
  PENDING: { label: "KYC en revisión", tone: "gold" },
  REJECTED: { label: "KYC rechazado", tone: "danger" },
};

function describe(error: unknown) {
  if (error instanceof ApiError) return error.message;
  return "No pudimos guardar los cambios. Inténtalo de nuevo.";
}

export function W2P({ go }: { go: (v: WebView) => void }) {
  const { user, updateUser } = useContext(StudioSession);
  const [profile, setProfile] = useState<MangalaProfileData | null>(null);
  const [loadError, setLoadError] = useState("");
  const [penName, setPenName] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [role, setRole] = useState<CreatorRole>("INTEGRAL");
  const [collab, setCollab] = useState<CollabStatus>("CERRADO");
  const [bio, setBio] = useState("");
  const [avatarUrl, setAvatarUrl] = useState("");
  const [bannerUrl, setBannerUrl] = useState("");
  const [social, setSocial] = useState<Record<string, string>>({});
  const [bank, setBank] = useState("");
  const [last4, setLast4] = useState("");
  const [currency, setCurrency] = useState("HNL");
  const [changingPhone, setChangingPhone] = useState(false);
  const [newPhone, setNewPhone] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ tone: "ok" | "warn" | "error"; text: string } | null>(null);

  const country = user?.countryCode && PHONE_PREFIX[user.countryCode] ? user.countryCode : "HN";

  const apply = (p: MangalaProfileData) => {
    setProfile(p);
    setPenName(p.pen_name.replace(/^@/, ""));
    setDisplayName(p.display_name);
    setRole(p.creator_role);
    setCollab(p.collab_status);
    setBio(p.bio || "");
    setAvatarUrl(p.avatar_url || "");
    setBannerUrl(p.banner_url || "");
    setSocial(p.social_links || {});
    setBank(p.bank_name);
    setLast4("");
    setCurrency(p.bank_currency);
    setChangingPhone(false);
    setNewPhone(null);
  };

  useEffect(() => {
    fetchMyProfile()
      .then((me) => (me.mangala_profile ? apply(me.mangala_profile) : setLoadError("Tu cuenta aún no tiene perfil Mangala.")))
      .catch((e) => setLoadError(describe(e)));
  }, []);

  const save = async () => {
    if (!profile || busy) return;
    if (last4 && !/^\d{4}$/.test(last4)) {
      setMessage({ tone: "error", text: "Escribe solo los últimos 4 dígitos de la cuenta." });
      return;
    }
    setBusy(true);
    setMessage(null);
    try {
      const res = await updateMangalaProfile({
        pen_name: `@${penName.replace(/^@/, "")}`,
        display_name: displayName.trim(),
        creator_role: role,
        collab_status: collab,
        bio: bio.trim(),
        avatar_url: avatarUrl.trim() || null,
        banner_url: bannerUrl.trim() || null,
        social_links: Object.fromEntries(Object.entries(social).filter(([, v]) => v.trim())),
        bank_name: bank,
        bank_currency: currency,
        ...(last4 ? { bank_account_last4: last4 } : {}),
        ...(newPhone ? { phone_e164: newPhone } : {}),
      });
      apply(res.mangala_profile);
      updateUser?.({ penName: res.mangala_profile.pen_name, fullName: res.mangala_profile.display_name });
      setMessage(
        res.kyc_reset
          ? { tone: "warn", text: "Guardado. Cambiaste tu cuenta de cobro: tu KYC vuelve a revisión antes del próximo retiro." }
          : { tone: "ok", text: "Tu perfil se guardó." },
      );
    } catch (e) {
      setMessage({ tone: "error", text: describe(e) });
    } finally {
      setBusy(false);
    }
  };

  const kyc = profile ? KYC[profile.verification_status] ?? KYC.PENDING : null;
  const banks = Array.from(new Set([...(BANKS_BY_COUNTRY[country] ?? []), bank].filter(Boolean)));

  return (
    <div className="web-page studio-layout">
      <StudioSidebar active="profile" go={go} />
      <main className="studio-main">
        <header className="workspace-head">
          <div>
            <button>Perfil público</button>
            <h1>Mi perfil Mangala</h1>
            {kyc && <Badge tone={kyc.tone}>{kyc.label}</Badge>}
          </div>
        </header>

        {loadError && (
          <div className="form-alert form-alert-error" role="alert">
            <Icon name="alert-triangle" size={18} />
            <div>
              <b>No pudimos cargar tu perfil</b>
              <span>{loadError}</span>
            </div>
          </div>
        )}

        {profile?.verification_status === "REJECTED" && (
          <div className="form-alert form-alert-error" role="status">
            <Icon name="alert-triangle" size={18} />
            <div>
              <b>Tu verificación KYC fue rechazada</b>
              <span>
                {profile.kyc_review_note
                  ? `Motivo: ${profile.kyc_review_note}`
                  : "El equipo de MangaLa no pudo verificar tus datos."}{" "}
                Corrige tu cuenta bancaria o tu teléfono aquí y tu KYC volverá a revisión.
              </span>
            </div>
          </div>
        )}

        {profile && (
          <section className="card login-card">
            <div className="login-column">
              <div className="column-title">
                <span>01</span>
                <div>
                  <h2>Así te ven los lectores</h2>
                  <p>App móvil y Torneo</p>
                </div>
              </div>
              <label className="web-field">
                <span>Pseudónimo público</span>
                <span className="prefix-input">
                  <b aria-hidden="true">@</b>
                  <input value={penName} onChange={(e) => setPenName(e.target.value.trim())} spellCheck={false} />
                </span>
              </label>
              <label className="web-field">
                <span>Nombre de autor</span>
                <input value={displayName} onChange={(e) => setDisplayName(e.target.value)} maxLength={80} />
              </label>
              <div className="two-fields">
                <label className="web-field">
                  <span>Rol creativo</span>
                  <select value={role} onChange={(e) => setRole(e.target.value as CreatorRole)}>
                    {ROLES.map((r) => (
                      <option key={r.value} value={r.value}>
                        {r.label} · {r.hint}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="web-field">
                  <span>Dupla creativa</span>
                  <select value={collab} onChange={(e) => setCollab(e.target.value as CollabStatus)}>
                    {COLLAB_OPTIONS.map((o) => (
                      <option key={o.value} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <label className="web-field">
                <span>Biografía</span>
                <textarea rows={3} value={bio} onChange={(e) => setBio(e.target.value)} maxLength={280} />
                <small>{bio.length}/280</small>
              </label>
              <div className="two-fields">
                <ImageUploadField label="Avatar" kind="avatar" target="mangala" value={avatarUrl} onChange={setAvatarUrl} />
                <ImageUploadField label="Banner" kind="banner" target="mangala" value={bannerUrl} onChange={setBannerUrl} />
              </div>
              <div className="two-fields">
                {SOCIAL.map((s) => (
                  <label className="web-field" key={s.key}>
                    <span>{s.label}</span>
                    <input
                      value={social[s.key] ?? ""}
                      placeholder={s.placeholder}
                      onChange={(e) => setSocial((prev) => ({ ...prev, [s.key]: e.target.value }))}
                    />
                  </label>
                ))}
              </div>
            </div>

            <div className="login-column">
              <div className="column-title">
                <span>02</span>
                <div>
                  <h2>Contacto y cobros</h2>
                  <p>Privado · Solo tú y el SuperAdmin</p>
                </div>
              </div>
              {changingPhone ? (
                <PhoneOtp prefix={PHONE_PREFIX[country]} verifiedPhone={newPhone} onVerified={setNewPhone} />
              ) : (
                <div className="web-field">
                  <span>Teléfono verificado</span>
                  <p className="otp-verified">
                    <Icon name="phone" size={14} /> {profile.phone_sms_verified}
                    <button type="button" className="link-button" onClick={() => setChangingPhone(true)}>
                      Cambiar teléfono
                    </button>
                  </p>
                </div>
              )}
              <div className="two-fields">
                <label className="web-field">
                  <span>Banco o billetera</span>
                  <select value={bank} onChange={(e) => setBank(e.target.value)}>
                    {banks.map((b) => (
                      <option key={b}>{b}</option>
                    ))}
                  </select>
                </label>
                <label className="web-field">
                  <span>Moneda</span>
                  <select value={currency} onChange={(e) => setCurrency(e.target.value)}>
                    {/* Solo Lempiras; una cuenta antigua en otra moneda se sigue mostrando hasta cambiarla. */}
                    {Array.from(new Set([SETTLEMENT_CURRENCY, currency])).map((c) => (
                      <option key={c} value={c}>
                        {CURRENCY_LABEL[c] ?? c}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <label className="web-field">
                <span>Cuenta actual: {profile.bank_account_masked}. ¿Nueva cuenta? Últimos 4 dígitos</span>
                <span className="prefix-input">
                  <b aria-hidden="true">****-</b>
                  <input
                    inputMode="numeric"
                    maxLength={4}
                    placeholder="(sin cambios)"
                    value={last4}
                    onChange={(e) => setLast4(e.target.value.replace(/\D/g, ""))}
                  />
                </span>
                <small>Si cambias la cuenta, el SuperAdmin vuelve a revisar tu KYC antes del próximo retiro.</small>
              </label>
              <div className="withdraw-summary">
                <span>Datos que gestiona MangaLa</span>
                <small>
                  Verificación KYC, saldos, lecturas verificadas, retención, posiciones en torneos y reseñas de lectores
                  no se pueden editar.
                </small>
              </div>
            </div>

            {message && (
              <div
                className={`form-alert ${message.tone === "error" ? "form-alert-error" : ""} activation-alert`}
                role={message.tone === "error" ? "alert" : "status"}
              >
                <Icon name={message.tone === "ok" ? "check" : "alert-triangle"} size={18} />
                <div>
                  <span>{message.text}</span>
                </div>
              </div>
            )}

            <div className="login-action">
              <span>
                <Icon name="shield" /> Los cambios se guardan en tu perfil público al instante.
              </span>
              <Button primary onClick={() => void save()} disabled={busy || (changingPhone && !newPhone)}>
                {busy ? "Guardando…" : "Guardar cambios"}
              </Button>
            </div>
          </section>
        )}

        {/* HU-03: cambiar la contraseña con sesión iniciada. */}
        <section className="card" style={{ marginTop: 18 }}>
          <ChangePasswordForm username={user?.username} onChanged={() => undefined} />
        </section>
      </main>
    </div>
  );
}
