/** Vistas de carga y error reutilizables (mensajes en español para el lector). */
import React from "react";
import { ActivityIndicator, Text, TouchableOpacity, View } from "react-native";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

export function LoadingView({ message = "Cargando…" }: { message?: string }) {
  return (
    <View style={[ui.screen, ui.center]}>
      <ActivityIndicator color={colors.primaryBright} size="large" />
      <Text style={ui.muted}>{message}</Text>
    </View>
  );
}

export function ErrorView({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <View style={[ui.screen, ui.center]}>
      <Text style={[ui.errorText, { textAlign: "center" }]}>{message}</Text>
      {onRetry ? (
        <TouchableOpacity style={ui.btnSecondary} onPress={onRetry}>
          <Text style={ui.btnSecondaryText}>Reintentar</Text>
        </TouchableOpacity>
      ) : null}
    </View>
  );
}
