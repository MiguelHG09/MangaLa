/**
 * M6 · Voto verificado Proof-of-Read — HU-23 (+ reseña con spoiler, HU-28).
 * FASE 1 (pendiente): enviar el voto real con castVerifiedVote({ work_id, chapter_id, ... }); el servidor
 * lo rechaza si no hay Proof-of-Read (>= 75 % y >= 45 s) o si el capítulo de estreno no está desbloqueado.
 * Por ahora es la demostración del prototipo: no cambia el saldo real ni registra votos.
 */
import { router } from "expo-router";
import React, { useState } from "react";
import { ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

export default function M6VoteScreen() {
  const [stars, setStars] = useState("5.0 ★");
  const [review, setReview] = useState("");
  const [voted, setVoted] = useState(false);

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={ui.cardAccent}>
        <Text style={ui.kicker}>M6 · VOTO VERIFICADO PROOF-OF-READ</Text>
        <Text style={ui.h1}>Certificado de lectura verificada ✓</Text>
        <Text style={ui.muted}>18/18 páginas leídas (100 %) · 1 min 35 s activos.</Text>

        <Text style={ui.label}>Calificación de la obra ({stars})</Text>
        <View style={ui.row}>
          {["4.0 ★", "4.5 ★", "5.0 ★"].map((option) => (
            <TouchableOpacity key={option} style={[ui.chip, stars === option && ui.chipActive]} onPress={() => setStars(option)}>
              <Text style={[ui.chipText, stars === option && ui.chipTextActive]}>{option}</Text>
            </TouchableOpacity>
          ))}
        </View>

        <Text style={ui.label}>Reseña para la comunidad (M7)</Text>
        <TextInput
          style={[ui.input, { minHeight: 90, textAlignVertical: "top" }]}
          value={review}
          onChangeText={setReview}
          placeholder="¿Qué te pareció el capítulo?"
          placeholderTextColor={colors.textMuted}
          multiline
        />

        <TouchableOpacity style={ui.btnAccent} onPress={() => setVoted(true)}>
          <Text style={ui.btnAccentText}>
            {voted ? "¡Voto registrado! (demostración)" : "Emitir voto verificado + propina de 20 Tokens →"}
          </Text>
        </TouchableOpacity>

        <TouchableOpacity style={ui.btnSecondary} onPress={() => router.push("/tournament")}>
          <Text style={ui.btnSecondaryText}>Ver ranking del torneo (M3)</Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}
