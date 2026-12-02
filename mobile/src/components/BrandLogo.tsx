/** Logo de MangaLa: cara de Balam (imagen oficial) + nombre en la paleta activa. */
import React from "react";
import { Image, StyleSheet, Text, View } from "react-native";
import { fonts } from "../theme/fonts";
import { colors } from "../theme/palettes";

export function BrandLogo({ size = 20 }: { size?: number }) {
  return (
    <View style={styles.row}>
      {colors.logoImage ? (
        <Image source={colors.logoImage} style={{ width: size * 1.6, height: size * 1.6, borderRadius: size * 0.4 }} />
      ) : null}
      <Text style={[styles.text, { fontSize: size }]}>
        Manga<Text style={styles.accent}>La</Text>
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: 8 },
  text: { color: colors.text, fontFamily: fonts.display },
  accent: { color: colors.mode === "dark" ? colors.primaryBright : colors.accent },
});
