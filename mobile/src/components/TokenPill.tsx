/** Saldo de Plumas en el encabezado; abre la Billetera (M10). */
import Feather from "@expo/vector-icons/Feather";
import { router } from "expo-router";
import React from "react";
import { StyleSheet, Text, TouchableOpacity } from "react-native";
import { useSession } from "../session/SessionProvider";
import { fonts } from "../theme/fonts";
import { colors } from "../theme/palettes";

export function TokenPill() {
  const { tokenBalance } = useSession();
  return (
    <TouchableOpacity style={styles.pill} onPress={() => router.push("/wallet")} accessibilityLabel="Abrir billetera de Plumas">
      <Feather name="feather" size={13} color={colors.onAccent} />
      <Text style={styles.text}>{tokenBalance} plumas</Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  pill: { flexDirection: "row", alignItems: "center", gap: 5, paddingHorizontal: 12, paddingVertical: 6, borderRadius: 999, backgroundColor: colors.accent, marginRight: 12 },
  text: { color: colors.onAccent, fontSize: 12, fontFamily: fonts.bodyBold },
});
