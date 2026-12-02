/** Saldo de Tokens en el encabezado; abre la Billetera (M10). */
import { router } from "expo-router";
import React from "react";
import { StyleSheet, Text, TouchableOpacity } from "react-native";
import { useSession } from "../session/SessionProvider";
import { fonts } from "../theme/fonts";
import { colors } from "../theme/palettes";

export function TokenPill() {
  const { tokenBalance } = useSession();
  return (
    <TouchableOpacity style={styles.pill} onPress={() => router.push("/wallet")} accessibilityLabel="Abrir billetera de Tokens">
      <Text style={styles.text}>{tokenBalance} Tokens +</Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  pill: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: 999, backgroundColor: colors.accent, marginRight: 12 },
  text: { color: colors.onAccent, fontSize: 12, fontFamily: fonts.bodyBold },
});
