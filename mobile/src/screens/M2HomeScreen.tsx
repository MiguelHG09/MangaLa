/**
 * M2 · Inicio del lector — HU-17 / HU-18 (manual de marca v2.1, "La marca en la app").
 * - Buscador ("Buscar manga o autor…") y filtros por #Tag sobre las obras publicadas (GET /api/works).
 * - "Seguir leyendo" (GET /api/reader/continue) con portada, avance y la acción principal en ámbar.
 * - "Nuevos talentos · 48 h": carrusel de obras con Boost 48h.
 * - "Top del torneo": las 3 primeras de cada liga (GET /api/reader/tournament).
 * Deslizar hacia abajo recarga todo.
 */
import { router } from "expo-router";
import React, { useCallback, useMemo, useState } from "react";
import { Image, RefreshControl, ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";
import { getContinueReading, getTournament, listWorks, mediaUrl } from "../api/client";
import type { CatalogEntry } from "../api/types";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { useSession } from "../session/SessionProvider";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

export const FORMAT_LABEL: Record<string, string> = {
  MANGA_COMIC: "Manga",
  WEBTOON_VERTICAL: "Webtoon",
  NOVELA_LIGERA: "Novela ligera",
  ONE_SHOT: "One-shot",
};
const LEAGUE_LABEL: Record<string, string> = { NOVATOS: "Liga Novatos", SERIALIZADOS: "Liga Serializados", ABIERTA: "Liga Abierta" };

function matches(entry: CatalogEntry, query: string, tag: string | null): boolean {
  if (tag && !entry.tags.includes(tag)) return false;
  const q = query.trim().toLowerCase();
  if (!q) return true;
  return [entry.work.title, entry.author?.pen_name ?? "", entry.author?.display_name ?? "", entry.category?.name ?? ""]
    .some((text) => text.toLowerCase().includes(q));
}

export default function M2HomeScreen() {
  const { refreshUser } = useSession();
  const { data, error, loading, reload } = useAsync(async () => {
    const [continueReading, works, tournament] = await Promise.all([
      getContinueReading(5),
      listWorks(),
      getTournament().catch(() => null),
    ]);
    return { continueReading, works, tournament };
  }, []);
  const [refreshing, setRefreshing] = useState(false);
  const [query, setQuery] = useState("");
  const [tag, setTag] = useState<string | null>(null);

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await Promise.all([reload(), refreshUser().catch(() => undefined)]);
    setRefreshing(false);
  }, [reload, refreshUser]);

  const works = useMemo(() => data?.works ?? [], [data]);
  const topTags = useMemo(() => {
    const count = new Map<string, number>();
    works.forEach((w) => w.tags.forEach((t) => count.set(t, (count.get(t) ?? 0) + 1)));
    return [...count.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5).map(([t]) => t);
  }, [works]);

  if (loading && !data) return <LoadingView message="Cargando tu biblioteca…" />;
  if (error && !data) return <ErrorView message={error} onRetry={reload} />;

  const resume = data?.continueReading[0];
  const filtered = works.filter((entry) => matches(entry, query, tag));
  const searching = query.trim() !== "" || tag !== null;
  const newTalent = works.filter((entry) => entry.work.boost_48h_active);
  const leagues = (data?.tournament?.editions ?? []).filter((e) => e.ranking.length > 0);

  return (
    <ScrollView
      style={ui.screen}
      contentContainerStyle={ui.content}
      keyboardShouldPersistTaps="handled"
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.text} />}
    >
      <TextInput
        style={[ui.input, { backgroundColor: colors.surface, borderRadius: 999, paddingHorizontal: 18 }]}
        value={query}
        onChangeText={setQuery}
        placeholder="Buscar manga o autor…"
        placeholderTextColor={colors.textMuted}
        returnKeyType="search"
        accessibilityLabel="Buscar manga o autor"
      />
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
        {[null, ...topTags].map((option) => (
          <TouchableOpacity
            key={option ?? "todo"}
            style={[ui.chip, tag === option && ui.chipActive]}
            onPress={() => setTag(option)}
          >
            <Text style={[ui.chipText, tag === option && ui.chipTextActive]}>{option ? option.replace("#", "") : "Todo"}</Text>
          </TouchableOpacity>
        ))}
      </ScrollView>

      {!searching && resume ? (
        <View style={{ gap: 10 }}>
          <Text style={ui.sectionTitle}>Seguir leyendo</Text>
          <TouchableOpacity
            style={[ui.cardAccent, { flexDirection: "row", gap: 12, alignItems: "center" }]}
            onPress={() => router.push(`/work/${resume.work.id}`)}
          >
            {resume.work.cover_url ? (
              <Image source={{ uri: mediaUrl(resume.work.cover_url) }} style={[ui.cover, { width: 64 }]} />
            ) : null}
            <View style={{ flex: 1, gap: 6 }}>
              <Text style={ui.h2}>{resume.work.title}</Text>
              <Text style={ui.muted}>
                Cap. {resume.chapter.chapter_number} · {resume.progress_pct}%
              </Text>
              <View style={ui.track}>
                <View style={[ui.trackFill, { width: `${Math.max(4, Math.min(100, resume.progress_pct))}%` }]} />
              </View>
            </View>
          </TouchableOpacity>
          <TouchableOpacity style={ui.btnAccent} onPress={() => router.push(`/reader/${resume.work.id}/${resume.chapter.id}`)}>
            <Text style={ui.btnAccentText}>Continuar cap. {resume.chapter.chapter_number}</Text>
          </TouchableOpacity>
        </View>
      ) : null}

      {!searching && newTalent.length ? (
        <View style={{ gap: 10 }}>
          <Text style={ui.sectionTitle}>Nuevos talentos · 48 h</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 12 }}>
            {newTalent.map(({ work, author }) => (
              <TouchableOpacity key={work.id} style={{ width: 128, gap: 6 }} onPress={() => router.push(`/work/${work.id}`)}>
                <Image source={{ uri: mediaUrl(work.cover_url) }} style={[ui.cover, { width: 128 }]} accessibilityLabel={`Portada de ${work.title}`} />
                <Text style={[ui.body, { fontSize: 13 }]} numberOfLines={2}>
                  {work.title}
                </Text>
                <Text style={[ui.muted, { fontSize: 12 }]} numberOfLines={1}>
                  {author?.pen_name ?? ""}
                </Text>
              </TouchableOpacity>
            ))}
          </ScrollView>
        </View>
      ) : null}

      {!searching && leagues.length ? (
        <View style={{ gap: 10 }}>
          <View style={ui.sectionHeader}>
            <Text style={ui.sectionTitle}>Top del torneo</Text>
            <TouchableOpacity onPress={() => router.push("/tournament")}>
              <Text style={ui.link}>Ver ranking</Text>
            </TouchableOpacity>
          </View>
          {leagues.map((edition) => (
            <View key={edition.id} style={ui.card}>
              <Text style={ui.kicker}>{(LEAGUE_LABEL[edition.league] ?? edition.league).toUpperCase()}</Text>
              {edition.ranking.slice(0, 3).map((row) => (
                <TouchableOpacity key={row.work.id} style={ui.listRow} onPress={() => router.push(`/work/${row.work.id}`)}>
                  <Text style={[ui.h2, { width: 28 }]}>{row.rank}</Text>
                  <View style={{ flex: 1 }}>
                    <Text style={ui.body} numberOfLines={1}>
                      {row.work.title}
                    </Text>
                    <Text style={ui.muted}>
                      {row.final_score.toFixed(1)} pts · {row.verified_votes} votos verificados
                    </Text>
                  </View>
                </TouchableOpacity>
              ))}
            </View>
          ))}
        </View>
      ) : null}

      <Text style={ui.sectionTitle}>{searching ? `Resultados (${filtered.length})` : "Obras publicadas"}</Text>
      {filtered.length === 0 ? (
        <Text style={ui.muted}>{searching ? "No encontramos obras con esa búsqueda." : "Todavía no hay obras publicadas."}</Text>
      ) : null}
      {filtered.map(({ work, author, category }) => (
        <TouchableOpacity key={work.id} style={ui.card} onPress={() => router.push(`/work/${work.id}`)}>
          <View style={{ flexDirection: "row", gap: 12 }}>
            {work.cover_url ? (
              <Image source={{ uri: mediaUrl(work.cover_url) }} style={ui.cover} accessibilityLabel={`Portada de ${work.title}`} />
            ) : null}
            <View style={{ flex: 1, gap: 6 }}>
              <View style={ui.row}>
                <Text style={ui.badgePrimary}>{FORMAT_LABEL[work.format] ?? work.format}</Text>
                {work.boost_48h_active ? <Text style={ui.badgeAccent}>Nuevo talento</Text> : null}
              </View>
              <Text style={ui.h2}>{work.title}</Text>
              <Text style={ui.muted}>
                {author?.pen_name ?? "Autor"} · {category?.name ?? ""} · {work.verified_votes_count} votos
              </Text>
              <Text style={ui.body} numberOfLines={3}>
                {work.synopsis}
              </Text>
            </View>
          </View>
        </TouchableOpacity>
      ))}
    </ScrollView>
  );
}
