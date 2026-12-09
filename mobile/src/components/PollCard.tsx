/** M5A / M5B · HU-03.2: mini-encuesta del autor al final del capítulo. Los resultados se ven después de responder. */
import Ionicons from "@expo/vector-icons/Ionicons";
import React, { useState } from "react";
import { Text, TouchableOpacity, View } from "react-native";
import { ApiError, voteChapterPoll } from "../api/client";
import type { ChapterPoll } from "../api/types";
import { fonts } from "../theme/fonts";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

export function PollCard({
  poll,
  workId,
  chapterId,
  textColor,
  mutedColor,
  cardStyle,
}: {
  poll: ChapterPoll;
  workId: number;
  chapterId: number;
  textColor: string;
  mutedColor: string;
  cardStyle: object;
}) {
  const [state, setState] = useState(poll);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const answered = state.my_vote !== null && state.counts !== null;
  const total = state.total_votes ?? 0;

  const vote = async (index: number) => {
    if (busy || answered) return;
    setBusy(true);
    setProblem(null);
    try {
      setState(await voteChapterPoll(workId, chapterId, index));
    } catch (e) {
      setProblem(e instanceof ApiError ? e.message : "No se pudo enviar tu respuesta.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={[ui.card, cardStyle]}>
      <Text style={ui.kicker}>ENCUESTA DEL AUTOR</Text>
      <Text style={[ui.h2, { color: textColor }]}>{state.question}</Text>
      {state.options.map((option, i) => {
        const count = state.counts?.[i] ?? 0;
        const pct = total ? Math.round((count / total) * 100) : 0;
        const mine = state.my_vote === i;
        return answered ? (
          <View key={i} style={{ gap: 4 }} accessibilityLabel={`${option}: ${pct} %`}>
            <View style={{ flexDirection: "row", justifyContent: "space-between", gap: 8 }}>
              <Text style={[ui.body, { color: textColor, flex: 1, fontFamily: mine ? fonts.bodyBold : fonts.body }]}>
                {mine ? "✓ " : ""}
                {option}
              </Text>
              <Text style={[ui.muted, { color: mutedColor }]}>{pct} %</Text>
            </View>
            <View style={ui.track}>
              <View style={[ui.trackFill, { width: `${pct}%` }, mine && { backgroundColor: colors.accent }]} />
            </View>
          </View>
        ) : (
          <TouchableOpacity
            key={i}
            disabled={busy}
            onPress={() => void vote(i)}
            style={[ui.chip, { alignSelf: "stretch", paddingVertical: 12, borderColor: textColor, backgroundColor: "transparent" }]}
            accessibilityRole="button"
          >
            <Text style={[ui.chipText, { color: textColor }]}>{option}</Text>
          </TouchableOpacity>
        );
      })}
      {answered ? (
        <Text style={[ui.muted, { color: mutedColor }]}>
          {total} {total === 1 ? "respuesta" : "respuestas"} · gracias por responder
        </Text>
      ) : (
        <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
          <Ionicons name="eye-outline" size={14} color={mutedColor} />
          <Text style={[ui.muted, { color: mutedColor }]}>Verás los resultados después de responder.</Text>
        </View>
      )}
      {problem ? <Text style={ui.errorText}>{problem}</Text> : null}
    </View>
  );
}
