/**
 * M7 · Comunidad, #Tags y Joyas Ocultas — HU-27, HU-28, HU-29.
 * "Joyas ocultas" (< 300 lecturas verificadas) viene de GET /api/works?hidden_gems_only=true.
 * FASE 1 (pendiente): buscador por #Tags, reseñas reales (getWorkReviews) y listas curadas.
 */
import { router } from "expo-router";
import React, { useState } from "react";
import { ScrollView, Text, TouchableOpacity, View } from "react-native";
import { listWorks } from "../api/client";
import { useAsync } from "../components/useAsync";
import { ui } from "../theme/styles";

export default function M7CommunityScreen() {
  const [revealSpoiler, setRevealSpoiler] = useState(false);
  const { data: gems, error, reload } = useAsync(() => listWorks({ hiddenGemsOnly: true }), []);

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={ui.card}>
        <Text style={ui.kicker}>M7 · COMUNIDAD, #TAGS Y JOYAS OCULTAS</Text>
        <Text style={ui.h1}>Explora por #Tags y reseñas</Text>
        <View style={ui.row}>
          <Text style={ui.badgePrimary}>#MitologíaMaya</Text>
          <Text style={ui.badgePrimary}>#Nahual</Text>
          <Text style={ui.badgeAccent}>Joyas ocultas (&lt; 300 lecturas)</Text>
        </View>
      </View>

      {error ? (
        <TouchableOpacity onPress={reload}>
          <Text style={ui.errorText}>{error} Toca para reintentar.</Text>
        </TouchableOpacity>
      ) : null}

      {(gems ?? []).map(({ work, author, category }) => (
        <View key={work.id} style={ui.card}>
          <Text style={ui.h2}>
            {work.title} <Text style={ui.muted}>· {work.verified_readers_count} lecturas</Text>
          </Text>
          <Text style={ui.muted}>
            {author?.pen_name ?? ""} · {category?.name ?? ""}
          </Text>
          <TouchableOpacity style={ui.btnSecondary} onPress={() => router.push(`/work/${work.id}`)}>
            <Text style={ui.btnSecondaryText}>Descubrir obra →</Text>
          </TouchableOpacity>
        </View>
      ))}

      <View style={ui.cardAccent}>
        <Text style={ui.kicker}>RESEÑA CON VELO ANTI-SPOILERS (DEMOSTRACIÓN)</Text>
        <Text style={ui.muted}>@carlos_hn · 5.0 ★ · Capítulo 4</Text>
        {revealSpoiler ? (
          <Text style={ui.body}>
            Cuando el jaguar revela que el verdadero sello estaba bajo la estela del decimosexto rey quedé sin palabras.
          </Text>
        ) : (
          <TouchableOpacity style={ui.btnSecondary} onPress={() => setRevealSpoiler(true)}>
            <Text style={ui.btnSecondaryText}>Alerta de spoiler · Toca para revelar</Text>
          </TouchableOpacity>
        )}
      </View>
    </ScrollView>
  );
}
