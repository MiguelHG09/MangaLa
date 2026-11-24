/**
 * Paletas de color de la App Móvil MangaLa.
 *
 * Toda la app toma sus colores de `colors` (al final de este archivo).
 *
 * La paleta se elige SIN tocar código con la variable EXPO_PUBLIC_PALETA al arrancar Expo
 * (ver mobile/README.md, "Probar la paleta crema"). Si no se indica, se usa "jade".
 * app.config.js lee la misma variable y ajusta los colores del sistema (modo claro/oscuro).
 *
 * - "jade":  Jade Ancestral Inmersivo — manual de marca actual (fondo oscuro). PREDETERMINADA.
 * - "crema": propuesta de Sofía — fondo crema predominante, café espresso y ámbar, con el
 *            logo de Balam en crema (assets/brand/). Pendiente de aprobación porque cambia
 *            el manual de marca y ya no coincidiría con los mockups.
 */
import type { ImageSourcePropType } from "react-native";

export type PaletteName = "jade" | "crema";

/** Lee EXPO_PUBLIC_PALETA ("jade" o "crema"); cualquier otro valor o ninguno → "jade". */
function paletteFromEnv(): PaletteName {
  // Expo incrusta EXPO_PUBLIC_* al empaquetar: hay que escribir process.env.EXPO_PUBLIC_PALETA tal cual.
  const value = (process.env.EXPO_PUBLIC_PALETA ?? "").trim().toLowerCase();
  return value === "crema" ? "crema" : "jade";
}

export const ACTIVE_PALETTE: PaletteName = paletteFromEnv();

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
  /** Etiquetas y enlaces. */
  primaryBright: string;
  /** Ícono y texto de la pestaña activa (debe distinguirse bien de textMuted, que usan las inactivas). */
  tabActive: string;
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
  /** Logo en imagen (null = logo de texto "MangaLa"). */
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
  tabActive: "#5CC4A4",
  onPrimary: "#F4FBF7",
  primarySoft: "rgba(46, 158, 123, 0.22)",
  accent: "#D99B26",
  accentText: "#F0B849",
  onAccent: "#061816",
  accentSoft: "rgba(217, 155, 38, 0.22)",
  coral: "#E8561E",
  danger: "#E5484D",
  logoImage: null,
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
  tabActive: "#2D1C15",
  onPrimary: "#F6E2C9",
  primarySoft: "rgba(45, 28, 21, 0.10)",
  accent: "#E49A37",
  accentText: "#925609",
  onAccent: "#2D1C15",
  accentSoft: "rgba(228, 154, 55, 0.22)",
  coral: "#D9481A",
  danger: "#C62828",
  logoImage: require("../../assets/brand/balam-crema-ambar.png"),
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
