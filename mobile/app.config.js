/**
 * Configuración de Expo. Parte de app.json y, si se eligió la paleta "crema" con
 * EXPO_PUBLIC_PALETA, cambia los colores del sistema a modo claro (barra, fondo, alertas).
 * Debe coincidir con la paleta "crema" de src/theme/palettes.ts.
 */
module.exports = ({ config }) => {
  const palette = (process.env.EXPO_PUBLIC_PALETA || "").trim().toLowerCase();
  if (palette !== "crema") return config;

  return {
    ...config,
    userInterfaceStyle: "light",
    backgroundColor: "#F7EBDB",
    primaryColor: "#2D1C15",
    android: {
      ...config.android,
      adaptiveIcon: { ...(config.android && config.android.adaptiveIcon), backgroundColor: "#F7EBDB" },
    },
  };
};
