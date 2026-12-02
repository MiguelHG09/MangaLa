/**
 * M7 · Comunidad, #Tags y Joyas Ocultas — HU-27, HU-28, HU-29.
 * "Joyas ocultas" (< 300 lecturas verificadas) viene de GET /api/works?hidden_gems_only=true.
 * Las reseñas son reales (getWorkReviews): las que tienen spoiler se ven tapadas hasta que el lector decide leerlas.
 * Pendiente (Should): buscador por #Tags y listas curadas.
 */
import { router } from "expo-router";
import React, { useState } from "react";
import { ScrollView, Text, TouchableOpacity, View } from "react-native";
import { getWorkReviews, listWorks } from "../api/client";
import { useAsync } from "../components/useAsync";
import { ui } from "../theme/styles";

export default function M7CommunityScreen() {
  const [revealed, setRevealed] = useState<Set<number>>(new Set());
  const { data: gems, error, reload } = useAsync(() => listWorks({ hiddenGemsOnly: true }), []);
  const { data: reviews } = useAsync(async () => {
    const works = (await listWorks()).slice(0, 4);
    const lists = await Promise.all(
      works.map(({ work }) =>
        getWorkReviews(work.id, 3)
          .then((r) => r.reviews.map((review) => ({ review, title: work.title })))
          .catch(() => []),
      ),
    );
    return lists.flat().slice(0, 4);
  }, []);

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={ui.card}>
        <Text style={ui.kicker}>COMUNIDAD</Text>
        <Text style={ui.h1}>Explora por #Tags y reseñas</Text>
        <View style={ui.row}>
          <Text style={ui.badgePrimary}>#Romance</Text>
          <Text style={ui.badgePrimary}>#Aventura</Text>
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
            <Text style={ui.btnSecondaryText}>Descubrir obra</Text>
          </TouchableOpacity>
        </View>
      ))}

      {reviews?.length ? <Text style={ui.sectionTitle}>Lo que dicen los lectores</Text> : null}
      {(reviews ?? []).map(({ review, title }) => (
        <View key={review.id} style={ui.card}>
          <Text style={ui.muted}>
            @{review.author_username ?? "lector"} · {review.stars.toFixed(1)} ★ · {title}
          </Text>
          {review.has_spoilers && !revealed.has(review.id) ? (
            <TouchableOpacity style={ui.btnSecondary} onPress={() => setRevealed(new Set([...revealed, review.id]))}>
              <Text style={ui.btnSecondaryText}>Tiene spoilers · Toca para leerla</Text>
            </TouchableOpacity>
          ) : (
            <Text style={ui.body}>{review.review_text}</Text>
          )}
        </View>
      ))}
    </ScrollView>
  );
}
