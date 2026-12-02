/**
 * HU-03 · Contraseñas en la App:
 * - ForgotPasswordScreen (desde M1): pide un código de 6 dígitos y elige una contraseña nueva. El código
 *   nunca viene en la respuesta del servidor; si no llega, el equipo de MangaLa puede dar una temporal.
 * - ChangePasswordScreen (desde M8, o sola después de entrar con una contraseña temporal del SuperAdmin):
 *   pide la actual y la nueva. Al cambiarla se cierran las sesiones en otros dispositivos.
 */
import { router } from "expo-router";
import React, { useState } from "react";
import { ActivityIndicator, Alert, KeyboardAvoidingView, Platform, ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";
import { ApiError, requestPasswordReset, resetPasswordWithCode } from "../api/client";
import { useSession } from "../session/SessionProvider";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

/** Mismas reglas que el servidor: 8+ caracteres, letras y números. */
export function passwordProblem(password: string, confirm: string, username = ""): string {
  if (password.length < 8) return "La contraseña debe tener al menos 8 caracteres.";
  if (!/[A-Za-zÁÉÍÓÚáéíóúÑñ]/.test(password) || !/\d/.test(password)) return "La contraseña debe combinar letras y números.";
  if (username && password.toLowerCase() === username.toLowerCase()) return "La contraseña no puede ser igual a tu usuario.";
  if (password !== confirm) return "Las dos contraseñas no coinciden.";
  return "";
}

const message = (e: unknown) => (e instanceof ApiError ? e.message : "Ocurrió un error inesperado. Inténtalo de nuevo.");

function Field(props: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  secure?: boolean;
  placeholder?: string;
  numeric?: boolean;
  contentType?: "password" | "newPassword" | "username" | "oneTimeCode";
}) {
  return (
    <>
      <Text style={ui.label}>{props.label}</Text>
      <TextInput
        style={ui.input}
        value={props.value}
        onChangeText={props.onChange}
        placeholder={props.placeholder}
        placeholderTextColor={colors.textMuted}
        secureTextEntry={props.secure}
        autoCapitalize="none"
        autoCorrect={false}
        keyboardType={props.numeric ? "number-pad" : "default"}
        textContentType={props.contentType}
      />
    </>
  );
}

function Shell({ kicker, title, subtitle, children }: { kicker: string; title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <KeyboardAvoidingView style={ui.screen} behavior={Platform.OS === "ios" ? "padding" : undefined}>
      <ScrollView contentContainerStyle={ui.content} keyboardShouldPersistTaps="handled">
        <View style={ui.cardAccent}>
          <Text style={ui.kicker}>{kicker}</Text>
          <Text style={ui.h1}>{title}</Text>
          <Text style={ui.muted}>{subtitle}</Text>
          {children}
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

export function ForgotPasswordScreen() {
  const [step, setStep] = useState<"request" | "reset">("request");
  const [identifier, setIdentifier] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [info, setInfo] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const send = async () => {
    setBusy(true);
    setError("");
    try {
      const res = await requestPasswordReset(identifier);
      setInfo(res.detail);
      setStep("reset");
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  };

  const reset = async () => {
    const problem = passwordProblem(password, confirm);
    if (problem) return setError(problem);
    setBusy(true);
    setError("");
    try {
      const res = await resetPasswordWithCode(identifier, code, password);
      Alert.alert("Contraseña cambiada", res.detail);
      router.back();
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Shell
      kicker="M1 · RECUPERAR CONTRASEÑA"
      title={step === "request" ? "¿Olvidaste tu contraseña?" : "Escribe el código"}
      subtitle={step === "request" ? "Te enviaremos un código de 6 dígitos." : "Y elige tu contraseña nueva."}
    >
      {step === "request" ? (
        <Field label="Usuario o correo" value={identifier} onChange={setIdentifier} placeholder="usuario o correo@ejemplo.com" contentType="username" />
      ) : (
        <>
          {info ? <Text style={[ui.muted, { marginTop: 8 }]}>{info}</Text> : null}
          <Field label="Código de 6 dígitos" value={code} onChange={(v) => setCode(v.replace(/\D/g, "").slice(0, 6))} placeholder="123456" numeric contentType="oneTimeCode" />
          <Field label="Contraseña nueva" value={password} onChange={setPassword} secure contentType="newPassword" />
          <Field label="Repite la contraseña nueva" value={confirm} onChange={setConfirm} secure contentType="newPassword" />
        </>
      )}
      {error ? <Text style={ui.errorText}>{error}</Text> : null}
      {step === "request" ? (
        <TouchableOpacity style={[ui.btnPrimary, (busy || !identifier.trim()) && ui.btnDisabled]} disabled={busy || !identifier.trim()} onPress={send}>
          {busy ? <ActivityIndicator color={colors.onPrimary} /> : <Text style={ui.btnPrimaryText}>Enviar código</Text>}
        </TouchableOpacity>
      ) : (
        <>
          <TouchableOpacity style={[ui.btnPrimary, (busy || code.length !== 6) && ui.btnDisabled]} disabled={busy || code.length !== 6} onPress={reset}>
            {busy ? <ActivityIndicator color={colors.onPrimary} /> : <Text style={ui.btnPrimaryText}>Cambiar contraseña</Text>}
          </TouchableOpacity>
          <TouchableOpacity style={ui.btnSecondary} disabled={busy} onPress={send}>
            <Text style={ui.btnSecondaryText}>Reenviar código</Text>
          </TouchableOpacity>
        </>
      )}
      <Text style={[ui.muted, { marginTop: 10 }]}>
        ¿No te llega el código? Escríbele al equipo de MangaLa: puede darte una contraseña temporal.
      </Text>
    </Shell>
  );
}

export function ChangePasswordScreen() {
  const { user, changePassword, signOut } = useSession();
  const forced = Boolean(user?.must_change_password);
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const save = async () => {
    const problem = passwordProblem(password, confirm, user?.username);
    if (problem) return setError(problem);
    setBusy(true);
    setError("");
    try {
      await changePassword(current, password);
      // Con contraseña temporal, el layout abre la App sola al cambiarla; si no, se vuelve al Pasaporte.
      if (!forced) {
        Alert.alert("Contraseña cambiada", "Cerramos tus sesiones en otros dispositivos.");
        router.back();
      }
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Shell
      kicker={forced ? "CONTRASEÑA TEMPORAL" : "M8 · TU CUENTA"}
      title={forced ? "Elige tu propia contraseña" : "Cambiar contraseña"}
      subtitle={
        forced
          ? "Entraste con una contraseña temporal del equipo de MangaLa. Cámbiala para seguir."
          : "Al cambiarla se cierran tus sesiones en otros dispositivos."
      }
    >
      <Field label={forced ? "Contraseña temporal" : "Contraseña actual"} value={current} onChange={setCurrent} secure contentType="password" />
      <Field label="Contraseña nueva" value={password} onChange={setPassword} secure contentType="newPassword" />
      <Field label="Repite la contraseña nueva" value={confirm} onChange={setConfirm} secure contentType="newPassword" />
      <Text style={[ui.muted, { marginTop: 6 }]}>Mínimo 8 caracteres, con letras y números.</Text>
      {error ? <Text style={ui.errorText}>{error}</Text> : null}
      <TouchableOpacity style={[ui.btnPrimary, (busy || !current || !password) && ui.btnDisabled]} disabled={busy || !current || !password} onPress={save}>
        {busy ? <ActivityIndicator color={colors.onPrimary} /> : <Text style={ui.btnPrimaryText}>{forced ? "Guardar y entrar →" : "Cambiar contraseña"}</Text>}
      </TouchableOpacity>
      {forced ? (
        <TouchableOpacity style={ui.btnSecondary} onPress={() => void signOut()}>
          <Text style={ui.btnSecondaryText}>Salir</Text>
        </TouchableOpacity>
      ) : null}
    </Shell>
  );
}
