/**
 * Montos en Lempiras (HNL) para toda la web.
 *
 * El backend guarda y cobra en dólares (`*_usd`); la interfaz siempre muestra Lempiras con la
 * tasa oficial de SA4 (`EXCHANGE_RATE_HNL`). Cada vista que recibe la tasa del servidor la
 * guarda con `rememberHnlRate` y las demás la reutilizan.
 */
import { useEffect, useState } from "react";

export const DEFAULT_HNL_RATE = 24.75;
let currentRate = DEFAULT_HNL_RATE;

const fmt = new Intl.NumberFormat("es-HN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** Guarda la tasa que mandó el servidor (ignora valores vacíos o inválidos). */
export function rememberHnlRate(rate: unknown) {
  const n = Number(rate);
  if (Number.isFinite(n) && n > 0) currentRate = n;
}

export function hnlRate() {
  return currentRate;
}

/** Monto en dólares del backend → texto en Lempiras: "L 1,234.50". */
export function lempiras(amountUsd: number, rate: number = currentRate) {
  return `L ${fmt.format((Number(amountUsd) || 0) * rate)}`;
}

/** Monto que ya está en Lempiras → "L 1,234.50". */
export function lempirasExact(amountHnl: number) {
  return `L ${fmt.format(Number(amountHnl) || 0)}`;
}

/** Lempiras escritos por la persona → dólares para el backend (centavos de dólar). */
export function usdFromLempiras(amountHnl: number, rate: number = currentRate) {
  return Math.round((amountHnl / rate) * 100) / 100;
}

/** Lempiras con 2 decimales (para precargar campos de formulario). */
export function toLempirasValue(amountUsd: number, rate: number = currentRate) {
  return (Math.round((Number(amountUsd) || 0) * rate * 100) / 100).toFixed(2);
}

/**
 * Campo de precio en Lempiras para un valor que el backend guarda en dólares.
 * Mientras se escribe no reescribe el texto; solo se sincroniza si el valor cambia desde fuera
 * (carga inicial o cambio de tasa).
 */
export function LempiraInput({
  usd,
  rate,
  onChangeUsd,
  ariaLabel,
}: {
  usd: number;
  rate: number;
  onChangeUsd: (usd: number) => void;
  ariaLabel?: string;
}) {
  const [text, setText] = useState(() => toLempirasValue(usd, rate));
  useEffect(() => {
    const typed = Number(text);
    if (!Number.isFinite(typed) || Math.abs(typed / rate - usd) > 0.0001) {
      setText(toLempirasValue(usd, rate));
    }
    // Solo reacciona a cambios externos del precio o de la tasa.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [usd, rate]);
  return (
    <input
      type="number"
      inputMode="decimal"
      min="0"
      step="0.01"
      aria-label={ariaLabel}
      value={text}
      onChange={(e) => {
        setText(e.target.value);
        const n = Number(e.target.value);
        // 4 decimales en dólares para que el precio en Lempiras quede exacto al guardarlo.
        if (Number.isFinite(n) && n >= 0) onChangeUsd(Math.round((n / rate) * 10000) / 10000);
      }}
    />
  );
}
