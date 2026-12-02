/**
 * M1 · Inicio de sesión nativo (sin OAuth2) — HU-03.
 * Ya no existe el "inicio de sesión falso": si el servidor rechaza las credenciales se muestra el motivo.
 * ¿Sin cuenta? "Crear cuenta" abre el registro con candado de edad (+16) y #Tags favoritos (HU-01/HU-02).
 */
import { router } from "expo-router";
import React, { useState } from "react";
import { ActivityIndicator, KeyboardAvoidingView, Platform, ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";
import { ApiError } from "../api/client";
import { BrandLogo } from "../components/BrandLogo";
import { useSession } from "../session/SessionProvider";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

export default function M1LoginScreen() {
  const { signIn } = useSession();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const canSubmit = identifier.trim().length > 0 && password.length > 0 && !loading;

  const handleLogin = async () => {
    if (!canSubmit) return;
    setLoading(true);
    setError("");
    try {
      await signIn(identifier, password);
      // Al iniciar sesión, el layout raíz muestra automáticamente las pestañas (M2).
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "No pudimos iniciar sesión. Inténtalo de nuevo.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView style={ui.screen} behavior={Platform.OS === "ios" ? "padding" : undefined}>
      <ScrollView contentContainerStyle={[ui.content, { paddingTop: 72 }]} keyboardShouldPersistTaps="handled">
        <View style={{ alignItems: "center", marginBottom: 8 }}>
          <BrandLogo size={30} />
        </View>
        <View style={ui.cardAccent}>
          <Text style={ui.kicker}>M1 · PASAPORTE LECTOR (SIN OAUTH2)</Text>
          <Text style={ui.h1}>El manga que nace aquí. De la pantalla al papel.</Text>
          <Text style={ui.muted}>Inicia sesión con tu cuenta de MangaLa.</Text>

          <Text style={ui.label}>Usuario o correo</Text>
          <TextInput
            style={ui.input}
            value={identifier}
            onChangeText={setIdentifier}
            placeholder="usuario o correo@ejemplo.com"
            placeholderTextColor={colors.textMuted}
            autoCapitalize="none"
            autoCorrect={false}
            keyboardType="email-address"
            textContentType="username"
            returnKeyType="next"
          />

          <Text style={ui.label}>Contraseña</Text>
          <TextInput
            style={ui.input}
            value={password}
            onChangeText={setPassword}
            placeholder="Contraseña"
            placeholderTextColor={colors.textMuted}
            secureTextEntry
            textContentType="password"
            returnKeyType="go"
            onSubmitEditing={handleLogin}
          />

          {error ? <Text style={ui.errorText}>{error}</Text> : null}

          <TouchableOpacity
            style={[ui.btnPrimary, !canSubmit && ui.btnDisabled]}
            onPress={handleLogin}
            disabled={!canSubmit}
            accessibilityRole="button"
          >
            {loading ? <ActivityIndicator color={colors.onPrimary} /> : <Text style={ui.btnPrimaryText}>Entrar al catálogo y al torneo →</Text>}
          </TouchableOpacity>

          <TouchableOpacity style={ui.btnSecondary} onPress={() => router.push("/register")} accessibilityRole="button">
            <Text style={ui.btnSecondaryText}>¿Aún no tienes cuenta? Crear cuenta</Text>
          </TouchableOpacity>

          <TouchableOpacity onPress={() => router.push("/forgot-password")} accessibilityRole="link" style={{ alignSelf: "center", padding: 6 }}>
            <Text style={ui.link}>¿Olvidaste tu contraseña?</Text>
          </TouchableOpacity>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}
