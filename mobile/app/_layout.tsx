/**
 * Layout raíz (expo-router). Sin sesión solo existen el login (M1), el registro y la recuperación de
 * contraseña; con sesión, las pestañas y las pantallas de detalle. Si la cuenta entró con una contraseña
 * temporal del SuperAdmin (HU-03), solo queda disponible "Cambiar contraseña" hasta que elija la suya.
 * Stack.Protected hace el cambio automáticamente.
 */
import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import React from "react";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { LoadingView } from "../src/components/StateViews";
import { SessionProvider, useSession } from "../src/session/SessionProvider";
import { fonts, useBrandFonts } from "../src/theme/fonts";
import { colors } from "../src/theme/palettes";

export default function RootLayout() {
  // Las fuentes de marca cargan en milisegundos (van dentro de la App); si fallan, sigue con la del sistema.
  const fontsReady = useBrandFonts();
  if (!fontsReady) return null;
  return (
    <SafeAreaProvider>
      <SessionProvider>
        <StatusBar style={colors.mode === "dark" ? "light" : "dark"} />
        <RootNavigator />
      </SessionProvider>
    </SafeAreaProvider>
  );
}

function RootNavigator() {
  const { status, user } = useSession();
  if (status === "loading") return <LoadingView message="Abriendo MangaLa…" />;
  const signedIn = status === "signedIn";
  const mustChangePassword = signedIn && Boolean(user?.must_change_password);

  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: colors.header },
        headerTintColor: colors.text,
        headerTitleStyle: { fontFamily: fonts.display },
        contentStyle: { backgroundColor: colors.background },
        headerBackTitle: "Atrás",
      }}
    >
      <Stack.Protected guard={mustChangePassword}>
        <Stack.Screen name="change-password" options={{ title: "Elige tu contraseña", headerBackVisible: false }} />
      </Stack.Protected>
      <Stack.Protected guard={signedIn && !mustChangePassword}>
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="work/[id]" options={{ title: "Obra" }} />
        <Stack.Screen name="reader/[workId]/[chapterId]" options={{ title: "Lector" }} />
        <Stack.Screen name="vote" options={{ title: "Voto verificado" }} />
        <Stack.Screen name="author/[id]" options={{ title: "Perfil del Mangala" }} />
        <Stack.Screen name="vault" options={{ title: "Bóveda offline" }} />
        <Stack.Screen name="account-password" options={{ title: "Cambiar contraseña" }} />
      </Stack.Protected>
      <Stack.Protected guard={!signedIn}>
        <Stack.Screen name="login" options={{ headerShown: false }} />
        <Stack.Screen name="register" options={{ title: "Crear cuenta" }} />
        <Stack.Screen name="forgot-password" options={{ title: "Recuperar contraseña" }} />
      </Stack.Protected>
    </Stack>
  );
}
