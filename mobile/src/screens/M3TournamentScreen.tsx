/**
 * M3 · Arena del Torneo Mensual — HU-21.
 * Ranking real por liga (GET /api/reader/tournament), ordenado por el puntaje oficial, y los votos que le
 * quedan al lector este mes (user_vote_status). No hay voto directo: "Leer para votar" lleva a la ficha de
 * la obra, porque para votar hay que leer el capítulo (75 % y 45 segundos).
 */
import { router } from "expo-router";
import React, { useState } from "react";
import { Image, ScrollView, Text, TouchableOpacity, View } from "react-native";
import { getTournament, mediaUrl } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { fonts } from "../theme/fonts";
import { ui } from "../theme/styles";

type League = "SERIALIZADOS" | "NOVATOS";

export default function M3TournamentScreen() {
  const [league, setLeague] = useState<League>("SERIALIZADOS");
  const { data, error, loading, reload } = useAsync(() => getTournament({ league }), [league]);

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={ui.cardAccent}>
        <Text style={ui.kicker}>TORNEO MENSUAL</Text>
        <Text style={ui.h1}>Ranking auditado por lectura real</Text>
        {data ? <Text style={ui.badgeAccent}>{data.phase.label}</Text> : null}
        <Text style={ui.muted}>
          Para votar necesitas leer al menos el 75 % del capítulo con 45 segundos de lectura activa.
        </Text>
        {data?.user_vote_status ? (
          <View style={{ gap: 6 }}>
            <Text style={ui.body}>
              Te quedan <Text style={{ fontFamily: fonts.bodyBold }}>{data.user_vote_status.monthly_remaining}</Text> de{" "}
              {data.user_vote_status.monthly_limit} votos este mes
              {data.user_vote_status.has_pass ? " (incluye los extra de tu Pase MangaLa)" : ""}.
            </Text>
            <View style={ui.track}>
              <View
                style={[
                  ui.trackFill,
                  {
                    width: `${Math.round(
                      (data.user_vote_status.monthly_remaining / Math.max(1, data.user_vote_status.monthly_limit)) * 100,
                    )}%`,
                  },
                ]}
              />
            </View>
          </View>
        ) : null}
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
            <View key={row.work.id} style={[ui.card, { flexDirection: "row", gap: 12 }]}>
              {row.work.cover_url ? (
                <Image source={{ uri: mediaUrl(row.work.cover_url) }} style={[ui.cover, { width: 72 }]} accessibilityLabel={`Portada de ${row.work.title}`} />
              ) : null}
              <View style={{ flex: 1, gap: 4 }}>
                <Text style={ui.kicker}>
                  #{row.rank} · {row.final_score.toFixed(1)} PTS{row.is_winner ? " · GANADORA" : ""}
                </Text>
                <Text style={ui.h2}>{row.work.title}</Text>
                <Text style={ui.muted}>
                  {row.work.author_pen_name ?? ""} · {row.verified_votes} votos verificados · {row.verified_readers} lectores
                </Text>
                <TouchableOpacity style={ui.btnSecondary} onPress={() => router.push(`/work/${row.work.id}`)}>
                  <Text style={ui.btnSecondaryText}>Leer para votar</Text>
                </TouchableOpacity>
              </View>
            </View>
          ))}
        </View>
      ))}
    </ScrollView>
  );
}
