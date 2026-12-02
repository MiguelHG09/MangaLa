/**
 * Paletas de color de la App Móvil MangaLa.
 *
 * Toda la app toma sus colores de `colors` (al final de este archivo), así que cambiar
 * de paleta es cambiar UNA línea: ACTIVE_PALETTE.
 *
 * - "jade":  Jade Ancestral Inmersivo, la paleta original (fondo oscuro). Queda como alternativa.
 * - "crema": la de Sofía y la ACTIVA — fondo crema, café espresso y ámbar, como el manual de marca
 *            que usa la web (papel, crema, cacao y ámbar). Logo: la cara de Balam (assets/brand/).
 *
 * Si se cambia de paleta, revisa también app.json: "userInterfaceStyle" ("light" para crema,
 * "dark" para jade) y "backgroundColor".
 */
import type { ImageSourcePropType } from "react-native";

export type PaletteName = "jade" | "crema";

/** Logo oficial (cara de Balam); se regenera con scripts/generar_marca.py. */
const BALAM_MARK: ImageSourcePropType = require("../../assets/brand/balam-mark.png");

export const ACTIVE_PALETTE: PaletteName = "crema";

export interface Palette {
  /** "dark" usa barra de estado clara; "light", oscura. */
  mode: "dark" | "light";
  background: string;
  surface: string;
  surfaceElevated: string;
  header: string;
  border: string;
  input: string;
  text: string;
  textMuted: string;
  /** Botones principales y estados activos. */
  primary: string;
  /** Etiquetas, enlaces y pestaña activa. */
  primaryBright: string;
  onPrimary: string;
  primarySoft: string;
  /** Acento dorado/ámbar: preventas, Tokens, avisos destacados. */
  accent: string;
  /** Texto en color de acento sobre el fondo (con buen contraste). */
  accentText: string;
  onAccent: string;
  accentSoft: string;
  coral: string;
  danger: string;
  /** Hoja: éxito, meta alcanzada, lectura verificada. */
  success: string;
  successText: string;
  /** Arena: reembolsado o desactivado. */
  neutral: string;
  /** Cara de Balam junto al nombre (null = solo el texto "MangaLa"). */
  logoImage: ImageSourcePropType | null;
}

const jade: Palette = {
  mode: "dark",
  background: "#061816",
  surface: "#102E29",
  surfaceElevated: "#133832",
  header: "#0A1F1C",
  border: "#275E55",
  input: "#0A1F1C",
  text: "#F4FBF7",
  textMuted: "#A7C4BC",
  primary: "#2E9E7B",
  primaryBright: "#5CC4A4",
  onPrimary: "#F4FBF7",
  primarySoft: "rgba(46, 158, 123, 0.22)",
  accent: "#D99B26",
  accentText: "#F0B849",
  onAccent: "#061816",
  accentSoft: "rgba(217, 155, 38, 0.22)",
  coral: "#E8561E",
  danger: "#E5484D",
  success: "#2E9E7B",
  successText: "#5CC4A4",
  neutral: "#A7C4BC",
  logoImage: BALAM_MARK,
};

/**
 * Manual de marca v2.1 ("La marca en la app"): fondo Papel, superficies en Crema, texto e íconos en Cacao y
 * UNA sola acción principal en Ámbar por pantalla (con texto cacao). Tostado para texto ámbar sobre claro.
 */
const crema: Palette = {
  mode: "light",
  background: "#FBF4E8", // Papel
  surface: "#F5E5CB", // Crema
  surfaceElevated: "#EEDAB8",
  header: "#FBF4E8",
  border: "rgba(44, 29, 22, 0.14)",
  input: "#FBF4E8",
  text: "#2C1D16", // Cacao
  textMuted: "#735A48",
  primary: "#2C1D16",
  primaryBright: "#2C1D16",
  onPrimary: "#F5E5CB",
  primarySoft: "rgba(44, 29, 22, 0.08)",
  accent: "#E59E36", // Ámbar
  accentText: "#9A5A0C", // Tostado
  onAccent: "#2C1D16",
  accentSoft: "rgba(229, 158, 54, 0.22)",
  coral: "#C8452B",
  danger: "#C8452B", // Achiote
  success: "#6F9A5A", // Hoja
  successText: "#4A6E3C",
  neutral: "#B7A590", // Arena
  logoImage: BALAM_MARK,
};

export const palettes: Record<PaletteName, Palette> = { jade, crema };

/** Paleta activa: impórtala como `colors` en cualquier pantalla o componente. */
export const colors: Palette = palettes[ACTIVE_PALETTE];

/**
 * Temas del lector (M5A/M5B), independientes de la paleta de la app. "OLED" es el modo noche del manual:
 * se invierte la proporción y manda el cacao (fondo casi negro para pantallas OLED, tarjetas en Corteza).
 */
export const readerThemes = {
  OLED: { bg: "#140D0A", text: "#F5E5CB", card: "#4A3328", muted: "#C9B79F" },
  SEPIA: { bg: "#EEDAB8", text: "#2C1D16", card: "#F5E5CB", muted: "#5B4436" },
  PAPEL: { bg: "#FBF4E8", text: "#2C1D16", card: "#F5E5CB", muted: "#735A48" },
} as const;

export const READER_THEME_LABEL = { OLED: "Noche", SEPIA: "Sepia", PAPEL: "Papel" } as const;

export type ReaderThemeName = keyof typeof readerThemes;
