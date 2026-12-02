/**
 * M3 · Arena del Torneo Mensual — HU-21.
 * Ranking real por liga (GET /api/reader/tournament). No hay voto directo: "Leer para votar"
 * lleva a la ficha de la obra, porque el voto exige Proof-of-Read.
 */
import { router } from "expo-router";
import React, { useState } from "react";
import { ScrollView, Text, TouchableOpacity, View } from "react-native";
import { getTournament } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { ui } from "../theme/styles";

type League = "SERIALIZADOS" | "NOVATOS";

export default function M3TournamentScreen() {
  const [league, setLeague] = useState<League>("SERIALIZADOS");
  const { data, error, loading, reload } = useAsync(() => getTournament({ league }), [league]);

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={ui.cardAccent}>
        <Text style={ui.kicker}>M3 · TORNEO MENSUAL PROOF-OF-READ</Text>
        <Text style={ui.h1}>Ranking auditado por lectura real</Text>
        {data ? <Text style={ui.badgeAccent}>{data.phase.label}</Text> : null}
        <Text style={ui.muted}>
          Para votar necesitas leer al menos el 75 % del capítulo con 45 segundos de lectura activa.
        </Text>
        <View style={ui.row}>
          {(["SERIALIZADOS", "NOVATOS"] as League[]).map((option) => (
            <TouchableOpacity
              key={option}
              style={[ui.chip, league === option && ui.chipActive]}
              onPress={() => setLeague(option)}
            >
              <Text style={[ui.chipText, league === option && ui.chipTextActive]}>
                {option === "SERIALIZADOS" ? "Liga Serializados" : "Liga Novatos"}
              </Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>

      {loading && !data ? <LoadingView message="Cargando ranking…" /> : null}
      {error ? <ErrorView message={error} onRetry={reload} /> : null}

      {data?.editions.length === 0 ? <Text style={ui.muted}>No hay un torneo activo en esta liga.</Text> : null}

      {data?.editions.map((edition) => (
        <View key={edition.id} style={{ gap: 12 }}>
          <Text style={ui.h2}>{edition.name}</Text>
          <Text style={ui.muted}>
            Quedan {edition.days_left} días · Premio: {edition.prize_description}
          </Text>
          {edition.ranking.length === 0 ? <Text style={ui.muted}>Todavía no hay obras inscritas.</Text> : null}
          {edition.ranking.map((row) => (
            <View key={row.work.id} style={ui.card}>
              <Text style={ui.kicker}>
                #{row.rank} · {row.final_score.toFixed(1)} PTS · {row.verified_votes} VOTOS VERIFICADOS
              </Text>
              <Text style={ui.h2}>{row.work.title}</Text>
              <Text style={ui.muted}>
                {row.work.author_pen_name ?? ""} · {row.verified_readers} lectores certificados
              </Text>
              <TouchableOpacity style={ui.btnPrimary} onPress={() => router.push(`/work/${row.work.id}`)}>
                <Text style={ui.btnPrimaryText}>Leer para votar →</Text>
              </TouchableOpacity>
            </View>
          ))}
        </View>
      ))}
    </ScrollView>
  );
}
