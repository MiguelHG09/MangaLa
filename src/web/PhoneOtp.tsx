/**
 * HU-04 · Verificación del teléfono por código OTP (1 teléfono = 1 cuenta).
 * Se usa en la activación del perfil Mangala (W2) y al cambiar el teléfono desde "Mi perfil".
 * Sin proveedor de SMS, el backend trabaja en modo de prueba y devuelve el código para mostrarlo aquí.
 */
import { useEffect, useState } from "react";
import { ApiError, requestPhoneOtp, verifyPhoneOtp } from "../api/client";
import { Button, Icon } from "../components/ui";

function describe(error: unknown) {
  if (error instanceof ApiError) return error.message;
  return "No pudimos contactar al servidor. Inténtalo de nuevo.";
}

export function PhoneOtp({
  prefix,
  verifiedPhone,
  onVerified,
}: {
  /** Código de país, p. ej. "+504". */
  prefix: string;
  /** Teléfono ya verificado (E.164) o null. */
  verifiedPhone: string | null;
  onVerified: (phoneE164: string | null) => void;
}) {
  const [local, setLocal] = useState("");
  const [code, setCode] = useState("");
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [demoCode, setDemoCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [cooldown, setCooldown] = useState(0);

  useEffect(() => {
    if (cooldown <= 0) return;
    const id = window.setTimeout(() => setCooldown((s) => s - 1), 1000);
    return () => window.clearTimeout(id);
  }, [cooldown]);

  const digits = local.replace(/\D/g, "");
  const phone = `${prefix}${digits}`;

  const send = async () => {
    if (digits.length !== 8 || busy) return;
    setBusy(true);
    setError("");
    try {
      const res = await requestPhoneOtp(phone);
      setSentTo(res.phone_e164);
      setDemoCode(res.demo_code ?? "");
      setCode("");
      setCooldown(60);
    } catch (e) {
      setError(describe(e));
    } finally {
      setBusy(false);
    }
  };

  const verify = async () => {
    if (!sentTo || !/^\d{6}$/.test(code) || busy) return;
    setBusy(true);
    setError("");
    try {
      const res = await verifyPhoneOtp(sentTo, code);
      onVerified(res.phone_e164);
    } catch (e) {
      setError(describe(e));
    } finally {
      setBusy(false);
    }
  };

  if (verifiedPhone) {
    return (
      <div className="web-field">
        <span>Teléfono móvil</span>
        <p className="otp-verified">
          <Icon name="check" size={14} /> {verifiedPhone} verificado
          <button
            type="button"
            className="link-button"
            onClick={() => {
              onVerified(null);
              setSentTo(null);
              setLocal("");
            }}
          >
            Cambiar número
          </button>
        </p>
      </div>
    );
  }

  return (
    <div className="web-field">
      <span>Teléfono móvil (te enviaremos un código)</span>
      <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
        <span className="prefix-input" style={{ flex: "1 1 180px" }}>
          <b aria-hidden="true">{prefix}</b>
          <input
            type="tel"
            inputMode="numeric"
            autoComplete="tel-national"
            placeholder="9900-1122"
            value={local}
            onChange={(e) => setLocal(e.target.value)}
            aria-label="Teléfono móvil sin código de país"
          />
        </span>
        <Button onClick={() => void send()} disabled={digits.length !== 8 || busy || cooldown > 0}>
          {cooldown > 0 ? `Reenviar en ${cooldown}s` : sentTo ? "Reenviar código" : "Enviar código"}
        </Button>
      </div>
      {digits.length > 0 && digits.length !== 8 && <small>El número debe tener 8 dígitos.</small>}

      {sentTo && (
        <>
          <small>
            Escribe el código de 6 dígitos que enviamos a ****{sentTo.slice(-4)}. Vence en 10 minutos.
          </small>
          {demoCode && (
            <small className="otp-demo">
              <Icon name="phone" size={12} /> Modo de prueba (aún sin SMS): tu código es <b>{demoCode}</b>
            </small>
          )}
          <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
            <input
              inputMode="numeric"
              maxLength={6}
              placeholder="000000"
              value={code}
              onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
              onKeyDown={(e) => {
                if (e.key === "Enter") void verify();
              }}
              aria-label="Código de verificación"
              style={{ maxWidth: "160px", letterSpacing: "4px" }}
            />
            <Button primary onClick={() => void verify()} disabled={code.length !== 6 || busy}>
              {busy ? "Verificando…" : "Verificar"}
            </Button>
          </div>
        </>
      )}
      {error && (
        <small className="field-error" role="alert">
          <Icon name="alert-triangle" size={11} /> {error}
        </small>
      )}
    </div>
  );
}
