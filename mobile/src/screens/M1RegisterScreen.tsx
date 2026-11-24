/**
 * M1 · Registro nativo con candado de edad (+16) y #Tags favoritos — HU-01, HU-02.
 * - Correo, usuario y contraseña segura (letras y números, mínimo 8).
 * - Fecha de nacimiento: el servidor calcula la edad; NO se puede cambiar después.
 *   Menores de 16 no ven obras +16 (el backend filtra el catálogo).
 * - País de Centroamérica y al menos 3 #Tags del catálogo oficial.
 * Al terminar, la sesión queda iniciada y el layout muestra las pestañas.
 */
import React, { useState } from "react";
import { Alert, KeyboardAvoidingView, Platform, ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";
import { ApiError, getAuthOptions } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { useSession } from "../session/SessionProvider";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

/** Convierte DD/MM/AAAA en AAAA-MM-DD; null si la fecha no existe. */
function toIsoDate(day: string, month: string, year: string): string | null {
  const d = Number(day), m = Number(month), y = Number(year);
  if (!d || !m || year.length !== 4) return null;
  const date = new Date(Date.UTC(y, m - 1, d));
  if (date.getUTCFullYear() !== y || date.getUTCMonth() !== m - 1 || date.getUTCDate() !== d) return null;
  return `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
}

function ageFrom(iso: string): number {
  const [y, m, d] = iso.split("-").map(Number);
  const now = new Date();
  let age = now.getFullYear() - y;
  if (now.getMonth() + 1 < m || (now.getMonth() + 1 === m && now.getDate() < d)) age -= 1;
  return age;
}

export default function M1RegisterScreen() {
  const { signUp } = useSession();
  const { data: options, error: loadError, loading, reload } = useAsync(() => getAuthOptions(), []);
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [day, setDay] = useState("");
  const [month, setMonth] = useState("");
  const [year, setYear] = useState("");
  const [country, setCountry] = useState("HN");
  const [tags, setTags] = useState<string[]>([]);
  const [showErrors, setShowErrors] = useState(false);
  const [busy, setBusy] = useState(false);
  const [apiError, setApiError] = useState("");

  if (loading && !options) return <LoadingView message="Preparando el registro…" />;
  if (loadError || !options) return <ErrorView message={loadError ?? "No se pudo cargar el registro."} onRetry={reload} />;

  const { min_favorite_tags: minTags, max_favorite_tags: maxTags, password_min_length: minPass, min_age: minAge } = options.rules;
  const birth = toIsoDate(day, month, year);
  const errors: string[] = [];
  if (!/^[A-Za-z0-9_]{3,30}$/.test(username)) errors.push("Usuario: de 3 a 30 letras, números o guion bajo.");
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) errors.push("Escribe un correo válido.");
  if (password.length < minPass || !/[A-Za-zÁÉÍÓÚáéíóúÑñ]/.test(password) || !/\d/.test(password))
    errors.push(`Contraseña: mínimo ${minPass} caracteres, con letras y números.`);
  if (password2 !== password) errors.push("Las contraseñas no coinciden.");
  if (!birth) errors.push("Escribe una fecha de nacimiento válida (DD/MM/AAAA).");
  else if (ageFrom(birth) < minAge) errors.push(`Debes tener al menos ${minAge} años.`);
  if (tags.length < minTags) errors.push(`Elige al menos ${minTags} #Tags (${tags.length}/${minTags}).`);

  const toggleTag = (slug: string) =>
    setTags((prev) => (prev.includes(slug) ? prev.filter((t) => t !== slug) : prev.length >= maxTags ? prev : [...prev, slug]));

  const submit = async () => {
    setShowErrors(true);
    setApiError("");
    if (errors.length || busy || !birth) return;
    setBusy(true);
    try {
      const { isOver16 } = await signUp({
        username: username.trim(),
        email: email.trim(),
        password,
        full_name: "",
        birth_date: birth,
        country_code: country,
        favorite_tags: tags,
      });
      if (!isOver16) {
        Alert.alert("¡Bienvenido a MangaLa!", "Por tu edad, las obras marcadas +16 no aparecerán en tu catálogo.");
      }
    } catch (e) {
      setApiError(e instanceof ApiError ? e.message : "No pudimos crear tu cuenta. Inténtalo de nuevo.");
    } finally {
      setBusy(false);
    }
  };

  const dateInput = (value: string, set: (v: string) => void, placeholder: string, max: number) => (
    <TextInput
      style={[ui.input, { flex: max === 4 ? 1.4 : 1, textAlign: "center" }]}
      value={value}
      onChangeText={(v) => set(v.replace(/\D/g, "").slice(0, max))}
      placeholder={placeholder}
      placeholderTextColor={colors.textMuted}
      keyboardType="number-pad"
      maxLength={max}
    />
  );

  return (
    <KeyboardAvoidingView style={ui.screen} behavior={Platform.OS === "ios" ? "padding" : undefined}>
      <ScrollView contentContainerStyle={ui.content} keyboardShouldPersistTaps="handled">
        <View style={ui.cardAccent}>
          <Text style={ui.kicker}>M1 · CREAR CUENTA (SIN OAUTH2)</Text>
          <Text style={ui.h2}>Una sola cuenta para leer, votar y publicar</Text>

          <Text style={ui.label}>Usuario</Text>
          <TextInput style={ui.input} value={username} onChangeText={(v) => setUsername(v.trim())} autoCapitalize="none"
            autoCorrect={false} placeholder="tu_usuario" placeholderTextColor={colors.textMuted} textContentType="username" />

          <Text style={ui.label}>Correo</Text>
          <TextInput style={ui.input} value={email} onChangeText={setEmail} autoCapitalize="none" autoCorrect={false}
            keyboardType="email-address" placeholder="correo@ejemplo.com" placeholderTextColor={colors.textMuted} textContentType="emailAddress" />

          <Text style={ui.label}>Contraseña</Text>
          <TextInput style={ui.input} value={password} onChangeText={setPassword} secureTextEntry
            placeholder={`Mínimo ${minPass}, letras y números`} placeholderTextColor={colors.textMuted} textContentType="newPassword" />
          <TextInput style={ui.input} value={password2} onChangeText={setPassword2} secureTextEntry
            placeholder="Repite la contraseña" placeholderTextColor={colors.textMuted} textContentType="newPassword" />
        </View>

        <View style={ui.card}>
          <Text style={ui.h2}>Fecha de nacimiento</Text>
          <Text style={ui.muted}>No se puede cambiar después. Menores de 16 no verán obras +16.</Text>
          <View style={{ flexDirection: "row", gap: 8 }}>
            {dateInput(day, setDay, "DD", 2)}
            {dateInput(month, setMonth, "MM", 2)}
            {dateInput(year, setYear, "AAAA", 4)}
          </View>

          <Text style={ui.h2}>País</Text>
          <View style={ui.row}>
            {options.countries.map((c) => (
              <TouchableOpacity key={c.code} style={[ui.chip, country === c.code && ui.chipActive]} onPress={() => setCountry(c.code)}>
                <Text style={[ui.chipText, country === c.code && ui.chipTextActive]}>{c.name}</Text>
              </TouchableOpacity>
            ))}
          </View>

          <Text style={ui.h2}>Tus #Tags favoritos ({tags.length}/{maxTags})</Text>
          <Text style={ui.muted}>Elige al menos {minTags} para armar tu catálogo.</Text>
          <View style={ui.row}>
            {options.tags.map((t) => (
              <TouchableOpacity key={t.slug} style={[ui.chip, tags.includes(t.slug) && ui.chipActive]} onPress={() => toggleTag(t.slug)}>
                <Text style={[ui.chipText, tags.includes(t.slug) && ui.chipTextActive]}>{t.display_name}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        {showErrors && errors.length ? (
          <View style={ui.card}>
            {errors.map((e) => (
              <Text key={e} style={ui.errorText}>• {e}</Text>
            ))}
          </View>
        ) : null}
        {apiError ? <Text style={ui.errorText}>{apiError}</Text> : null}

        <TouchableOpacity style={[ui.btnPrimary, busy && ui.btnDisabled]} onPress={submit} disabled={busy} accessibilityRole="button">
          <Text style={ui.btnPrimaryText}>{busy ? "Creando tu cuenta…" : "Crear mi cuenta →"}</Text>
        </TouchableOpacity>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}
