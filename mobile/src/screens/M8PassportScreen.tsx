/**
 * M8 · Pasaporte lector — HU-31.
 * Muestra la cuenta real de la sesión y permite cerrar sesión.
 * FASE 1 (pendiente): Top 4 favoritas, medallas e historial reales desde GET /api/auth/me.
 */
import { router } from "expo-router";
import React from "react";
import { Alert, ScrollView, Text, TouchableOpacity, View } from "react-native";
import { useSession } from "../session/SessionProvider";
import { ui } from "../theme/styles";

const ROLE_LABEL: Record<string, string> = { READER: "Lector", MANGALA: "Mangala (creador)", SUPERADMIN: "SuperAdmin" };

export default function M8PassportScreen() {
  const { user, tokenBalance, signOut } = useSession();

  const confirmSignOut = () =>
    Alert.alert("Cerrar sesión", "¿Quieres salir de tu cuenta en este teléfono?", [
      { text: "Cancelar", style: "cancel" },
      { text: "Cerrar sesión", style: "destructive", onPress: () => void signOut() },
    ]);

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={ui.cardAccent}>
        <Text style={ui.kicker}>M8 · PASAPORTE LECTOR</Text>
        <Text style={ui.h1}>
          @{user?.username} [{user?.country_code}]
        </Text>
        <Text style={ui.muted}>
          {user?.full_name} · {ROLE_LABEL[user?.role ?? "READER"]} · {tokenBalance} Tokens
          {user?.has_mangala_pass ? " · MangaLa Pass activo" : ""}
        </Text>
      </View>

      <View style={ui.card}>
        <Text style={ui.h2}>Mis 4 obras favoritas (Top 4)</Text>
        <Text style={ui.muted}>Muy pronto podrás elegirlas desde la ficha de cada obra.</Text>
      </View>

      <TouchableOpacity style={ui.btnPrimary} onPress={() => router.push("/vault")}>
        <Text style={ui.btnPrimaryText}>Abrir bóveda offline y tomos digitales (M11) →</Text>
      </TouchableOpacity>

      <TouchableOpacity style={ui.btnSecondary} onPress={confirmSignOut}>
        <Text style={ui.btnSecondaryText}>Cerrar sesión</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}
