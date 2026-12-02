/**
 * Componentes base compartidos de MangaLa (sistema de diseno Jade Ancestral).
 * Usados por el Web Studio (W1-W7), la Consola SuperAdmin (SA1-SA5) y los simuladores moviles.
 */
import type { ReactNode } from "react";

export function Icon({ name, size = 20 }: { name: string; size?: number }) {
  const paths: Record<string, ReactNode> = {
    home: (
      <>
        <path d="M3 11 12 3l9 8" />
        <path d="M5 10v10h14V10M9 20v-6h6v6" />
      </>
    ),
    trophy: (
      <>
        <path d="M8 4h8v4c0 4-2 6-4 6s-4-2-4-6V4Z" />
        <path d="M8 6H4v2c0 3 2 4 5 4M16 6h4v2c0 3-2 4-5 4M12 14v4M8 21h8M9 18h6" />
      </>
    ),
    book: (
      <>
        <path d="M4 4h6a2 2 0 0 1 2 2v15a3 3 0 0 0-3-3H4V4Z" />
        <path d="M20 4h-6a2 2 0 0 0-2 2v15a3 3 0 0 1 3-3h5V4Z" />
      </>
    ),
    user: (
      <>
        <circle cx="12" cy="8" r="4" />
        <path d="M4 21c1-5 4-7 8-7s7 2 8 7" />
      </>
    ),
    search: (
      <>
        <circle cx="10" cy="10" r="6" />
        <path d="m15 15 5 5" />
      </>
    ),
    bookmark: <path d="M6 3h12v18l-6-4-6 4V3Z" />,
    upload: (
      <>
        <path d="M12 16V4m0 0L7 9m5-5 5 5" />
        <path d="M4 15v5h16v-5" />
      </>
    ),
    check: <path d="m5 12 4 4L19 6" />,
    lock: (
      <>
        <rect x="5" y="10" width="14" height="11" rx="2" />
        <path d="M8 10V7a4 4 0 0 1 8 0v3" />
      </>
    ),
    star: <path d="m12 2 3 6 7 .9-5 4.8 1.3 6.8L12 17l-6.3 3.5L7 13.7 2 8.9 9 8l3-6Z" />,
    phone: (
      <>
        <rect x="6" y="2" width="12" height="20" rx="3" />
        <path d="M10 5h4M11 19h2" />
      </>
    ),
    eye: (
      <>
        <path d="M2 12s4-6 10-6 10 6 10 6-4 6-10 6S2 12 2 12Z" />
        <circle cx="12" cy="12" r="2.5" />
      </>
    ),
    clock: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 7v5l4 2" />
      </>
    ),
    menu: (
      <>
        <path d="M4 7h16M4 12h16M4 17h16" />
      </>
    ),
    shield: (
      <>
        <path d="M12 2 4 5v6c0 5 3 9 8 11 5-2 8-6 8-11V5l-8-3Z" />
        <path d="m8 12 3 3 5-6" />
      </>
    ),
    coins: (
      <>
        <ellipse cx="9" cy="7" rx="6" ry="3" />
        <path d="M3 7v4c0 1.7 2.7 3 6 3 1 0 2-.1 2.8-.4M3 11v4c0 1.7 2.7 3 6 3h1" />
        <ellipse cx="16" cy="15" rx="5" ry="3" />
        <path d="M11 15v4c0 1.7 2.2 3 5 3s5-1.3 5-3v-4" />
      </>
    ),
    "credit-card": (
      <>
        <rect x="2" y="5" width="20" height="14" rx="2" />
        <path d="M2 10h20M6 15h4" />
        <rect x="15" y="13" width="3" height="2.5" rx=".5" />
      </>
    ),
    wallet: (
      <>
        <path d="M4 6h14a2 2 0 0 1 2 2v11H4a2 2 0 0 1-2-2V6a3 3 0 0 1 3-3h12v3" />
        <path d="M15 11h7v5h-7a2.5 2.5 0 0 1 0-5Z" />
      </>
    ),
    "shopping-bag": (
      <>
        <path d="M4 8h16l-1 13H5L4 8Z" />
        <path d="M8 10V6a4 4 0 0 1 8 0v4" />
      </>
    ),
    package: (
      <>
        <path d="m3 7 9-4 9 4-9 4-9-4Z" />
        <path d="M3 7v10l9 4 9-4V7M12 11v10M7 5l9 4" />
      </>
    ),
    tag: (
      <>
        <path d="M20 13 11 22 2 13V3h10l8 8a1.5 1.5 0 0 1 0 2Z" />
        <circle cx="7" cy="8" r="1.5" />
      </>
    ),
    award: (
      <>
        <circle cx="12" cy="9" r="6" />
        <path d="m8 14-2 8 6-3 6 3-2-8M12 6v6M9 9h6" />
      </>
    ),
    sparkles: (
      <>
        <path d="m12 2 1.4 4.6L18 8l-4.6 1.4L12 14l-1.4-4.6L6 8l4.6-1.4L12 2Z" />
        <path d="m19 14 .8 2.2L22 17l-2.2.8L19 20l-.8-2.2L16 17l2.2-.8L19 14ZM5 13l.7 2.3L8 16l-2.3.7L5 19l-.7-2.3L2 16l2.3-.7L5 13Z" />
      </>
    ),
    heart: (
      <path d="M20.8 5.8a5.5 5.5 0 0 0-7.8 0L12 6.9l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 22l8.8-8.4a5.5 5.5 0 0 0 0-7.8Z" />
    ),
    "alert-triangle": (
      <>
        <path d="M10.3 3.6 1.8 18.2A2 2 0 0 0 3.5 21h17a2 2 0 0 0 1.7-2.8L13.7 3.6a2 2 0 0 0-3.4 0Z" />
        <path d="M12 9v4M12 17h.01" />
      </>
    ),
    "bar-chart": (
      <>
        <path d="M4 20V10h4v10M10 20V4h4v16M16 20v-7h4v7M2 20h20" />
      </>
    ),
    unlock: (
      <>
        <rect x="5" y="10" width="14" height="11" rx="2" />
        <path d="M9 10V7a4 4 0 0 1 7.5-2" />
      </>
    ),
    mail: (
      <>
        <rect x="2" y="4" width="20" height="16" rx="2" />
        <path d="m3 6 9 7 9-7" />
      </>
    ),
    key: (
      <>
        <circle cx="8" cy="15" r="4" />
        <path d="m11 12 9-9M16 7l3 3M14 9l2 2" />
      </>
    ),
    "eye-off": (
      <>
        <path d="M3 3 21 21M10.6 10.7a2 2 0 0 0 2.7 2.7M9.9 4.3A10.7 10.7 0 0 1 12 4c6 0 10 8 10 8a17 17 0 0 1-2.1 3M6.6 6.6C3.8 8.4 2 12 2 12s4 8 10 8c1.3 0 2.5-.4 3.5-1" />
      </>
    ),
    laptop: (
      <>
        <rect x="4" y="4" width="16" height="12" rx="1.5" />
        <path d="M2 19h20M8 19l1-3h6l1 3" />
      </>
    ),
    crop: (
      <>
        <path d="M4 2v15a3 3 0 0 0 3 3h15M2 4h15a3 3 0 0 1 3 3v15" />
        <path d="M8 8h8v8H8z" />
      </>
    ),
    share: (
      <>
        <circle cx="18" cy="5" r="3" />
        <circle cx="6" cy="12" r="3" />
        <circle cx="18" cy="19" r="3" />
        <path d="m8.7 10.7 6.6-4.2M8.7 13.3l6.6 4.2" />
      </>
    ),
    download: (
      <>
        <path d="M12 3v12M7 10l5 5 5-5" />
        <path d="M4 18v3h16v-3" />
      </>
    ),
    users: (
      <>
        <circle cx="9" cy="8" r="4" />
        <path d="M2 21c.8-5 3.2-7 7-7s6.2 2 7 7M16 4a4 4 0 0 1 0 8M17 14c3 .5 4.5 2.7 5 6" />
      </>
    ),
    "pause-circle": (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M9 8v8M15 8v8" />
      </>
    ),
    // Iconos de la Consola SuperAdmin (SA1-SA5)
    settings: (
      <>
        <circle cx="12" cy="12" r="3" />
        <path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1" />
      </>
    ),
    plus: <path d="M12 5v14M5 12h14" />,
    trash: (
      <>
        <path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13" />
        <path d="M10 11v6M14 11v6" />
      </>
    ),
    edit: (
      <>
        <path d="M4 20h4L19 9l-4-4L4 16v4Z" />
        <path d="m13.5 6.5 4 4" />
      </>
    ),
    "log-out": (
      <>
        <path d="M9 21H5V3h4" />
        <path d="m16 17 5-5-5-5M21 12H9" />
      </>
    ),
    refresh: (
      <>
        <path d="M20 11a8 8 0 0 0-14.6-4.5L3 9" />
        <path d="M3 4v5h5M4 13a8 8 0 0 0 14.6 4.5L21 15" />
        <path d="M21 20v-5h-5" />
      </>
    ),
    ban: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="m5.6 5.6 12.8 12.8" />
      </>
    ),
    calendar: (
      <>
        <rect x="3" y="5" width="18" height="16" rx="2" />
        <path d="M3 10h18M8 3v4M16 3v4" />
      </>
    ),
    layers: (
      <>
        <path d="m12 3 9 5-9 5-9-5 9-5Z" />
        <path d="m3 13 9 5 9-5" />
      </>
    ),
    flag: <path d="M5 21V4M5 4h11l-2 4 2 4H5" />,
    "message-square": <path d="M4 5h16v11H9l-5 4V5Z" />,
    bold: <path d="M7 5h6a3.5 3.5 0 0 1 0 7H7zM7 12h7a3.5 3.5 0 0 1 0 7H7z" />,
    italic: <path d="M10 5h8M6 19h8M14 5l-4 14" />,
    heading: <path d="M6 5v14M18 5v14M6 12h12" />,
    quote: <path d="M5 17c0-4 1-7 5-9M14 17c0-4 1-7 5-9M5 17h4v-4H5M14 17h4v-4h-4" />,
    minus: <path d="M5 12h14" />,
    image: (
      <>
        <rect x="3" y="5" width="18" height="14" rx="2" />
        <path d="m3 16 5-5 5 5 3-3 5 5" />
      </>
    ),
  };
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
    >
      {paths[name] ?? paths.book}
    </svg>
  );
}

export function Balam({ size = 44 }: { size?: number }) {
  return (
    <svg
      className="balam"
      width={size}
      height={size}
      viewBox="0 0 64 64"
      aria-label="Balam, jaguar de MangaLa"
    >
      {/* Cabeza de jaguar según el manual de marca v2.1 */}
      <g stroke="#2C1D16" strokeWidth="2.4" strokeLinejoin="round">
        <path fill="#F5E5CB" d="M12 22c-2-7 0-13 4-14 4-1 8 3 10 6 4-1 8-1 12 0 2-3 6-7 10-6 4 1 6 7 4 14 3 4 4 9 3 14-2 13-14 20-23 20S11 49 9 36c-1-5 0-10 3-14Z" />
        <path fill="#E59E36" d="M15 18c-1-4 0-7 2-7s5 2 6 4c-3 1-6 2-8 3Zm34 0c1-4 0-7-2-7s-5 2-6 4c3 1 6 2 8 3Z" />
      </g>
      <g fill="#2C1D16">
        <circle cx="21" cy="21" r="2" />
        <circle cx="27" cy="17.5" r="1.6" />
        <circle cx="37" cy="17.5" r="1.6" />
        <circle cx="43" cy="21" r="2" />
        <circle cx="14" cy="33" r="1.7" />
        <circle cx="50" cy="33" r="1.7" />
        <circle cx="17" cy="42" r="1.4" />
        <circle cx="47" cy="42" r="1.4" />
      </g>
      <g stroke="#2C1D16" strokeWidth="2">
        <ellipse cx="24" cy="31" rx="5.2" ry="5.8" fill="#E59E36" />
        <ellipse cx="40" cy="31" rx="5.2" ry="5.8" fill="#E59E36" />
      </g>
      <circle cx="24.5" cy="32" r="3" fill="#2C1D16" />
      <circle cx="39.5" cy="32" r="3" fill="#2C1D16" />
      <circle cx="23" cy="29.6" r="1.5" fill="#FFFFFF" />
      <circle cx="38" cy="29.6" r="1.5" fill="#FFFFFF" />
      <path fill="#E59E36" stroke="#2C1D16" strokeWidth="1.8" strokeLinejoin="round" d="M28.5 39.5h7c0 2-1.8 3.6-3.5 3.6s-3.5-1.6-3.5-3.6Z" />
      <path fill="none" stroke="#2C1D16" strokeWidth="1.8" strokeLinecap="round" d="M32 43v2.2c-1 1.6-3 2-4.5 1M32 45.2c1 1.6 3 2 4.5 1" />
    </svg>
  );
}

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <span className={`logo ${compact ? "logo-compact" : ""}`}>
      <b>M</b>anga<b>L</b>a
    </span>
  );
}

export function Cover({
  title = "El Último Nahual",
  small = false,
  variant = 1,
}: {
  title?: string;
  small?: boolean;
  variant?: number;
}) {
  return (
    <div className={`cover cover-${variant} ${small ? "cover-small" : ""}`}>
      <div className="cover-moon" />
      <div className="cover-temple">
        <i />
        <i />
        <i />
      </div>
      <div className="cover-jaguar">
        <span />
        <b />
      </div>
      <div className="cover-copy">
        <small>MangaLa Original</small>
        <strong>{title}</strong>
      </div>
    </div>
  );
}

export function Badge({
  children,
  tone = "jade",
}: {
  children: ReactNode;
  tone?: "jade" | "gold" | "dark" | "danger" | "success" | "muted";
}) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}

export function Button({
  children,
  onClick,
  primary = false,
  gold = false,
  disabled = false,
  className = "",
}: {
  children: ReactNode;
  onClick?: () => void;
  primary?: boolean;
  gold?: boolean;
  disabled?: boolean;
  className?: string;
}) {
  return (
    <button
      type="button"
      className={`btn ${primary ? "btn-primary" : gold ? "btn-gold" : "btn-secondary"} ${className}`}
      onClick={onClick}
      disabled={disabled}
    >
      {children}
    </button>
  );
}

export function Toast({ children }: { children: ReactNode }) {
  return (
    <div className="toast">
      <Icon name="check" size={18} />
      {children}
    </div>
  );
}
