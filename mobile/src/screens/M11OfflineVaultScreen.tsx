/**
 * M11 · Bóveda offline cifrada y tomos digitales — HU-33 (Could Have).
 * FASE 3 (pendiente): descargas cifradas (AES-256 en JS) y bloqueo de capturas con expo-screen-capture,
 * ambos compatibles con Expo Go. Por ahora conserva el contenido de demostración del prototipo.
 */
import { router } from "expo-router";
import React from "react";
import { ScrollView, Text, TouchableOpacity, View } from "react-native";
import { ui } from "../theme/styles";

export default function M11OfflineVaultScreen() {
  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={ui.cardAccent}>
        <Text style={ui.kicker}>M11 · BÓVEDA OFFLINE CIFRADA</Text>
        <Text style={ui.h1}>Capítulos descargados y tomos</Text>
        <Text style={ui.muted}>
          Los capítulos descargados se guardarán cifrados dentro de la app y no serán visibles en la galería del teléfono.
        </Text>
      </View>

      <View style={ui.card}>
        <Text style={ui.h2}>Tomo digital compilado #1 (Caps. 1–8 + bocetos)</Text>
        <Text style={ui.muted}>120 Tokens · 70 % de regalía neta directa al Mangala</Text>
        <TouchableOpacity style={ui.btnAccent} onPress={() => router.push("/wallet")}>
          <Text style={ui.btnAccentText}>Ver mi billetera →</Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}
