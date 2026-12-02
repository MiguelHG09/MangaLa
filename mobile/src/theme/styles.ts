/**
 * Estilos compartidos de la App Móvil, construidos con la paleta activa (palettes.ts).
 * Usa `ui.card`, `ui.h1`, `ui.btnPrimary`, etc. en lugar de repetir estilos en cada pantalla.
 */
import { StyleSheet } from "react-native";
import { fonts } from "./fonts";
import { colors } from "./palettes";

const pill = {
  fontSize: 11,
  fontFamily: fonts.bodyBold,
  paddingHorizontal: 10,
  paddingVertical: 4,
  borderRadius: 999,
  overflow: "hidden" as const,
};

const button = {
  borderRadius: 14,
  paddingVertical: 13,
  paddingHorizontal: 14,
  alignItems: "center" as const,
  marginTop: 6,
};

export const ui = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  content: { padding: 16, paddingBottom: 36, gap: 14 },
  card: {
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 16,
    padding: 16,
    gap: 8,
  },
  /** Tarjeta destacada ("Seguir leyendo", saldo, preventa): crema más cálida con borde ámbar. */
  cardAccent: {
    backgroundColor: colors.surfaceElevated,
    borderColor: colors.accent,
    borderWidth: 1,
    borderRadius: 16,
    padding: 16,
    gap: 8,
  },
  kicker: { color: colors.accentText, fontSize: 11, fontFamily: fonts.bodyBold, letterSpacing: 0.8 },
  h1: { color: colors.text, fontSize: 22, fontFamily: fonts.display, letterSpacing: -0.35 },
  h2: { color: colors.text, fontSize: 17, fontFamily: fonts.display, letterSpacing: -0.25 },
  body: { color: colors.text, fontSize: 14, lineHeight: 21, fontFamily: fonts.body },
  muted: { color: colors.textMuted, fontSize: 13, lineHeight: 19, fontFamily: fonts.body },
  label: { color: colors.primaryBright, fontSize: 12, fontFamily: fonts.bodyBold, marginTop: 6 },
  input: {
    backgroundColor: colors.input,
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 10,
    color: colors.text,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    fontFamily: fonts.body,
  },
  row: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginVertical: 4 },
  badgePrimary: { ...pill, backgroundColor: colors.primarySoft, color: colors.primaryBright },
  badgeAccent: { ...pill, backgroundColor: colors.accentSoft, color: colors.accentText },
  badgeSuccess: { ...pill, backgroundColor: "rgba(111, 154, 90, 0.18)", color: colors.successText },
  badgeDanger: { ...pill, backgroundColor: "rgba(200, 69, 43, 0.14)", color: colors.danger },
  badgeNeutral: { ...pill, backgroundColor: "rgba(183, 165, 144, 0.28)", color: colors.textMuted },
  chip: {
    borderColor: colors.border,
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 6,
    backgroundColor: colors.input,
  },
  chipActive: { backgroundColor: colors.primary, borderColor: colors.primary },
  chipText: { color: colors.text, fontSize: 12, fontFamily: fonts.bodyBold },
  chipTextActive: { color: colors.onPrimary },
  btnPrimary: { ...button, backgroundColor: colors.primary },
  btnPrimaryText: { color: colors.onPrimary, fontFamily: fonts.bodyBold, fontSize: 14 },
  btnAccent: { ...button, backgroundColor: colors.accent },
  btnAccentText: { color: colors.onAccent, fontFamily: fonts.bodyBold, fontSize: 14 },
  btnSecondary: {
    ...button,
    paddingVertical: 10,
    borderColor: colors.primary,
    borderWidth: 1.5,
  },
  btnSecondaryText: { color: colors.primaryBright, fontFamily: fonts.bodyBold, fontSize: 13 },
  btnDisabled: { opacity: 0.55 },
  sectionHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginVertical: 4,
  },
  link: { color: colors.accentText, fontSize: 13, fontFamily: fonts.bodyBold },
  listRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingVertical: 10,
    borderBottomColor: colors.border,
    borderBottomWidth: 1,
    gap: 8,
  },
  errorText: { color: colors.danger, fontSize: 13, fontFamily: fonts.bodyBold },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: 24, gap: 12 },
  /** Barra de progreso (lectura, preventa, cupo de votos). */
  track: { height: 8, borderRadius: 4, backgroundColor: colors.primarySoft, overflow: "hidden" },
  trackFill: { height: 8, borderRadius: 4, backgroundColor: colors.accent },
  sectionTitle: { color: colors.text, fontSize: 18, fontFamily: fonts.display, letterSpacing: -0.3, marginTop: 4 },
  /** Portada de la obra (proporción 2:3, como un tomo). */
  cover: { width: 84, aspectRatio: 2 / 3, borderRadius: 10, backgroundColor: colors.surfaceElevated },
  coverLarge: { width: 150, aspectRatio: 2 / 3, borderRadius: 14, alignSelf: "center", backgroundColor: colors.surfaceElevated },
});
