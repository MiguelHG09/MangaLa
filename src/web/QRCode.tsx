/**
 * Código QR real (escaneable) generado en el navegador con la librería "qrcode".
 * Lo usa la landing W1 (HU-01.1) para abrir la descarga de la App desde el celular.
 */
import { useEffect, useState } from "react";
import QRCodeLib from "qrcode";

export function QRCode({ value, size = 148, label }: { value: string; size?: number; label: string }) {
  const [svg, setSvg] = useState("");

  useEffect(() => {
    let cancelled = false;
    QRCodeLib.toString(value, {
      type: "svg",
      margin: 1,
      errorCorrectionLevel: "M",
      color: { dark: "#2c1d16", light: "#fbf4e8" },
    })
      .then((markup) => {
        if (!cancelled) setSvg(markup);
      })
      .catch(() => {
        if (!cancelled) setSvg("");
      });
    return () => {
      cancelled = true;
    };
  }, [value]);

  if (!svg) {
    return (
      <a className="qr-fallback" href={value} style={{ width: size, height: size }}>
        {label}
      </a>
    );
  }
  return (
    <div
      className="qr-real"
      role="img"
      aria-label={label}
      style={{ width: size, height: size }}
      // SVG generado localmente por la librería a partir de una URL propia (no hay contenido de terceros).
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}
