/**
 * M2 · Inicio del lector — HU-17 / HU-18.
 * "Seguir leyendo" (GET /api/reader/continue) y obras publicadas (GET /api/works), con
 * deslizar hacia abajo para recargar.
 */
import { router } from "expo-router";
import React, { useCallback, useState } from "react";
import { Image, RefreshControl, ScrollView, Text, TouchableOpacity, View } from "react-native";
import { getContinueReading, listWorks, mediaUrl } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { useSession } from "../session/SessionProvider";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

const FORMAT_LABEL: Record<string, string> = {
  MANGA_COMIC: "Manga / Cómic",
  WEBTOON_VERTICAL: "Webtoon vertical",
  NOVELA_LIGERA: "Novela ligera",
  ONE_SHOT: "One-shot",
};

export default function M2HomeScreen() {
  const { refreshUser } = useSession();
  const { data, error, loading, reload } = useAsync(
    async () => {
      const [continueReading, works] = await Promise.all([getContinueReading(5), listWorks()]);
      return { continueReading, works };
    },
    [],
  );
  const [refreshing, setRefreshing] = useState(false);

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await Promise.all([reload(), refreshUser().catch(() => undefined)]);
    setRefreshing(false);
  }, [reload, refreshUser]);

  if (loading && !data) return <LoadingView message="Cargando tu biblioteca…" />;
  if (error && !data) return <ErrorView message={error} onRetry={reload} />;

  const resume = data?.continueReading[0];
  const works = data?.works ?? [];

  return (
    <ScrollView
      style={ui.screen}
      contentContainerStyle={ui.content}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.primaryBright} />}
    >
      {resume ? (
        <View style={ui.cardAccent}>
          <Text style={ui.kicker}>SEGUIR LEYENDO</Text>
          <Text style={ui.h1}>
            {resume.work.title} · Cap. {resume.chapter.chapter_number}
          </Text>
          <Text style={ui.muted}>
            {resume.work.author_pen_name ?? ""} · Pág. {resume.last_page_read} de {resume.total_pages} ({resume.progress_pct}% recorrido)
          </Text>
          <TouchableOpacity
            style={ui.btnPrimary}
            onPress={() => router.push(`/reader/${resume.work.id}/${resume.chapter.id}`)}
          >
            <Text style={ui.btnPrimaryText}>Reanudar en la pág. {resume.last_page_read}</Text>
          </TouchableOpacity>
        </View>
      ) : (
        <View style={ui.cardAccent}>
          <Text style={ui.kicker}>SEGUIR LEYENDO</Text>
          <Text style={ui.body}>Aún no has empezado ninguna obra. Elige una abajo y tu progreso aparecerá aquí.</Text>
        </View>
      )}

      <View style={ui.sectionHeader}>
        <Text style={ui.h2}>Obras publicadas</Text>
        <TouchableOpacity onPress={() => router.push("/community")}>
          <Text style={ui.link}>Buscar #Tags</Text>
        </TouchableOpacity>
      </View>

      {works.length === 0 ? <Text style={ui.muted}>Todavía no hay obras publicadas.</Text> : null}

      {works.map(({ work, author, category }) => (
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
