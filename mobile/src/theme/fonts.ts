/**
 * Tipografías del manual de marca (las mismas que la web):
 * - Títulos y cabeceras: RocknRoll One.
 * - Interfaz y lectura: Zen Maru Gothic (regular y negrita), como pide el manual de marca v2.1.
 *
 * Van dentro de la App (assets/fonts/) recortadas a los caracteres del español: ~190 KB en lugar de ~10 MB,
 * porque las originales traen también el alfabeto japonés. Licencia SIL Open Font License 1.1 (OFL-*.txt).
 * Para regenerarlas: pyftsubset <fuente.ttf> --unicodes="U+0020-007E,U+00A0-00FF,U+0100-017F,U+2010-2027,
 * U+2030-203A,U+20AC,U+2122,U+2190-2193,U+2605-2606,U+2713" --layout-features='*'.
 *
 * Se cargan una sola vez en app/_layout.tsx con useBrandFonts(). En React Native una fuente propia no
 * se "engrosa" con fontWeight: para negrita usa fonts.bodyBold en lugar de fontWeight: "700".
 */
import { useFonts } from "expo-font";

export const fonts = {
  display: "RocknRollOne",
  body: "ZenMaruGothic",
  bodyBold: "ZenMaruGothicBold",
} as const;

/** true cuando las fuentes ya cargaron (o fallaron: entonces la App sigue con la fuente del sistema). */
export function useBrandFonts(): boolean {
  const [loaded, error] = useFonts({
    [fonts.display]: require("../../assets/fonts/RocknRollOne-Regular.ttf"),
    [fonts.body]: require("../../assets/fonts/ZenMaruGothic-Regular.ttf"),
    [fonts.bodyBold]: require("../../assets/fonts/ZenMaruGothic-Bold.ttf"),
  });
  return loaded || Boolean(error);
}
