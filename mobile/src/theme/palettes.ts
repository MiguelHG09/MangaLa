/**
 * Paletas de color de la App Móvil MangaLa.
 *
 * Toda la app toma sus colores de `colors` (al final de este archivo), así que cambiar
 * de paleta es cambiar UNA línea: ACTIVE_PALETTE.
 *
 * - "jade":  Jade Ancestral Inmersivo — manual de marca actual (fondo oscuro). PREDETERMINADA.
 * - "crema": propuesta de Sofía — fondo crema predominante, café espresso y ámbar, con el
 *            el mismo logo de Balam (assets/brand/). Pendiente de aprobación porque cambia
 *            el manual de marca y ya no coincidiría con los mockups.
 *
 * Al cambiar a "crema" revisa también app.json: "userInterfaceStyle": "light" y
 * "backgroundColor": "#F7EBDB".
 */
import type { ImageSourcePropType } from "react-native";

export type PaletteName = "jade" | "crema";

/** Logo oficial (cara de Balam); se regenera con scripts/generar_marca.py. */
const BALAM_MARK: ImageSourcePropType = require("../../assets/brand/balam-mark.png");

export const ACTIVE_PALETTE: PaletteName = "jade";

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
  logoImage: BALAM_MARK,
};

/** Colores tomados del logo de Balam crema: crema #F6E2C9, espresso #2D1C15, ámbar #E49A37. */
const crema: Palette = {
  mode: "light",
  background: "#F7EBDB",
  surface: "#FFF8EF",
  surfaceElevated: "#F6E2C9",
  header: "#FFF8EF",
  border: "#E2CBAA",
  input: "#FFFDF8",
  text: "#2D1C15",
  textMuted: "#7A5F4C",
  primary: "#2D1C15",
  primaryBright: "#6B4226",
  onPrimary: "#F6E2C9",
  primarySoft: "rgba(45, 28, 21, 0.10)",
  accent: "#E49A37",
  accentText: "#9A5B0C",
  onAccent: "#2D1C15",
  accentSoft: "rgba(228, 154, 55, 0.22)",
  coral: "#D9481A",
  danger: "#C62828",
  logoImage: BALAM_MARK,
};

export const palettes: Record<PaletteName, Palette> = { jade, crema };

/** Paleta activa: impórtala como `colors` en cualquier pantalla o componente. */
export const colors: Palette = palettes[ACTIVE_PALETTE];

/** Temas del lector (M5A/M5B); son independientes de la paleta de la app. */
export const readerThemes = {
  OLED: { bg: "#050D0C", text: "#F4FBF7" },
  SEPIA: { bg: "#2B2118", text: "#F6EBD3" },
  PAPEL: { bg: "#F6EBD3", text: "#142623" },
} as const;

export type ReaderThemeName = keyof typeof readerThemes;
