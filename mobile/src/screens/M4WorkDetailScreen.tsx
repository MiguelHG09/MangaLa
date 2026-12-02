/**
 * M4 · Ficha de obra — HU-06, HU-07, HU-19 (GET /api/works/{id}).
 * Capítulos con su estado (gratis / desbloqueado / costo en Tokens), desbloqueo real con Tokens,
 * calificación con histograma y barra de preventa física (Balam Escrow).
 */
import { router, useLocalSearchParams } from "expo-router";
import React, { useState } from "react";
import { Alert, Image, ScrollView, Text, TouchableOpacity, View } from "react-native";
import { ApiError, getWork, mediaUrl, unlockChapter } from "../api/client";
import type { ChapterListItem } from "../api/types";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { useSession } from "../session/SessionProvider";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

const STARS = ["5.0", "4.5", "4.0", "3.5", "3.0", "2.5", "2.0", "1.5", "1.0", "0.5"];

/** Texto de la cuenta regresiva del Fast-Pass ("Gratis en 5 días"), o null si no aplica. */
function fastPassLabel(chapter: ChapterListItem): string | null {
  if (!chapter.fast_pass_until || chapter.is_free || chapter.is_unlocked) return null;
  // El backend envía la fecha en UTC sin zona horaria: se marca como UTC antes de convertirla.
  const iso = /(?:[zZ]|[+-]\d\d:?\d\d)$/.test(chapter.fast_pass_until)
    ? chapter.fast_pass_until
    : `${chapter.fast_pass_until}Z`;
  const ms = new Date(iso).getTime() - Date.now();
  if (Number.isNaN(ms)) return null;
  if (ms <= 0) return "Gratis ya (Fast-Pass)";
  const horas = Math.ceil(ms / 3_600_000);
  if (horas < 24) return `Gratis en ${horas} h (Fast-Pass)`;
  const dias = Math.ceil(horas / 24);
  return `Gratis en ${dias} ${dias === 1 ? "día" : "días"} (Fast-Pass)`;
}

export default function M4WorkDetailScreen() {
  const params = useLocalSearchParams<{ id: string }>();
  const workId = Number(params.id);
  const { tokenBalance, setTokenBalance } = useSession();
  const { data, error, loading, reload } = useAsync(() => getWork(workId), [workId]);
  const [unlockingId, setUnlockingId] = useState<number | null>(null);

  if (loading && !data) return <LoadingView message="Cargando la obra…" />;
  if (error || !data) return <ErrorView message={error ?? "Obra no encontrada."} onRetry={reload} />;

  const { work, author, category, tags, chapters, presale_campaign: presale, rating, progress } = data;

  const openChapter = (chapter: ChapterListItem) => router.push(`/reader/${work.id}/${chapter.id}`);

  const doUnlock = async (chapter: ChapterListItem) => {
    setUnlockingId(chapter.id);
    try {
      const result = await unlockChapter(chapter.id);
      const balance = result.new_token_balance ?? result.token_balance;
      if (typeof balance === "number") setTokenBalance(balance);
      await reload();
      openChapter(chapter);
    } catch (e) {
      const message = e instanceof ApiError ? e.message : "No se pudo desbloquear el capítulo.";
      if (e instanceof ApiError && e.status === 402) {
        Alert.alert("Saldo insuficiente", message, [
          { text: "Cancelar", style: "cancel" },
          { text: "Recargar Tokens", onPress: () => router.push("/wallet") },
        ]);
      } else {
        Alert.alert("No se pudo desbloquear", message);
      }
    } finally {
      setUnlockingId(null);
    }
  };

  const onChapterPress = (chapter: ChapterListItem) => {
    if (chapter.is_unlocked) return openChapter(chapter);
    Alert.alert(
      `Cap. ${chapter.chapter_number} · Estreno`,
      `Desbloquéalo con ${chapter.token_cost} Tokens (tienes ${tokenBalance}). El 70 % va directo al autor.`,
      [
        { text: "Cancelar", style: "cancel" },
        { text: `Desbloquear (${chapter.token_cost})`, onPress: () => void doUnlock(chapter) },
      ],
    );
  };

  const maxBucket = Math.max(1, ...Object.values(rating.histogram));
  const presalePct = presale ? Math.min(100, Math.round((presale.reserved_copies / Math.max(1, presale.goal_copies)) * 100)) : 0;
  const resumeChapter = progress ? chapters.find((c) => c.id === progress.chapter_id) : undefined;

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={ui.card}>
        {work.cover_url ? (
          <Image source={{ uri: mediaUrl(work.cover_url) }} style={ui.coverLarge} accessibilityLabel={`Portada de ${work.title}`} />
        ) : null}
        <View style={ui.row}>
          {work.is_tournament_winner ? <Text style={ui.badgeAccent}>GANADOR DEL TORNEO</Text> : null}
          <Text style={ui.badgePrimary}>{work.format === "NOVELA_LIGERA" ? "NOVELA LIGERA" : work.reading_dir === "RTL" ? "MANGA · DE DERECHA A IZQUIERDA" : "DE IZQUIERDA A DERECHA"}</Text>
          <Text style={ui.badgePrimary}>{work.age_rating === "PLUS_16" ? "+16" : work.age_rating === "PLUS_13" ? "+13" : "ATP"}</Text>
        </View>
        <Text style={ui.h1}>{work.title}</Text>
        {author ? (
          <TouchableOpacity onPress={() => router.push(`/author/${author.id}`)}>
            <Text style={ui.link}>Por {author.pen_name} · Ver perfil del Mangala</Text>
          </TouchableOpacity>
        ) : null}
        <Text style={ui.muted}>{category?.name ?? ""}</Text>
        <Text style={ui.body}>{work.synopsis}</Text>
        <View style={ui.row}>
          {tags.map((tag) => (
            <Text key={tag} style={ui.badgePrimary}>
              {tag}
            </Text>
          ))}
        </View>
        {data.content_warning ? (
          <Text style={[ui.muted, { color: colors.coral }]}>Advertencia de contenido: obra para mayores de 16 años.</Text>
        ) : null}
        {work.hiatus_active ? <Text style={ui.muted}>En pausa programada: {work.hiatus_return_note ?? "pronto regresa"}.</Text> : null}
        {resumeChapter ? (
          <TouchableOpacity style={ui.btnPrimary} onPress={() => openChapter(resumeChapter)}>
            <Text style={ui.btnPrimaryText}>
              Seguir leyendo · Cap. {resumeChapter.chapter_number}, pág. {progress?.last_page_read}
            </Text>
          </TouchableOpacity>
        ) : null}
      </View>

      <View style={ui.card}>
        <Text style={ui.h2}>
          {rating.average !== null ? `${rating.average.toFixed(1)} ★` : "Sin calificaciones"}{" "}
          <Text style={ui.muted}>({rating.count} {rating.count === 1 ? "lector" : "lectores"})</Text>
        </Text>
        {STARS.map((star) => (
          <View key={star} style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            <Text style={[ui.muted, { width: 34 }]}>{star}</Text>
            <View style={{ flex: 1, height: 8, borderRadius: 4, backgroundColor: colors.primarySoft }}>
              <View
                style={{
                  width: `${Math.round(((rating.histogram[star] ?? 0) / maxBucket) * 100)}%`,
                  height: 8,
                  borderRadius: 4,
                  backgroundColor: colors.accent,
                }}
              />
            </View>
            <Text style={[ui.muted, { width: 24, textAlign: "right" }]}>{rating.histogram[star] ?? 0}</Text>
          </View>
        ))}
      </View>

      {presale ? (
        <View style={ui.cardAccent}>
          <Text style={ui.kicker}>PREVENTA FÍSICA · BALAM ESCROW</Text>
          <Text style={ui.h2}>{presale.edition_title}</Text>
          <View style={{ height: 10, borderRadius: 5, backgroundColor: colors.accentSoft }}>
            <View style={{ width: `${presalePct}%`, height: 10, borderRadius: 5, backgroundColor: colors.accent }} />
          </View>
          <Text style={ui.muted}>
            {presale.reserved_copies} / {presale.goal_copies} copias reservadas (${presale.unit_price_usd.toFixed(2)} USD). Si no
            llega a la meta, se reembolsa el 100 %.
          </Text>
          <TouchableOpacity style={ui.btnAccent} onPress={() => router.push("/wallet")}>
            <Text style={ui.btnAccentText}>Pre-ordenar mi copia física</Text>
          </TouchableOpacity>
        </View>
      ) : null}

      <View style={ui.card}>
        <Text style={ui.h2}>Capítulos</Text>
        {chapters.length === 0 ? <Text style={ui.muted}>Aún no hay capítulos publicados.</Text> : null}
        {chapters.map((chapter) => (
          <TouchableOpacity
            key={chapter.id}
            style={ui.listRow}
            onPress={() => onChapterPress(chapter)}
            disabled={unlockingId !== null}
          >
            <View style={{ flex: 1 }}>
              <Text style={ui.body}>
                Cap. {chapter.chapter_number} — {chapter.title}
              </Text>
              {fastPassLabel(chapter) ? <Text style={ui.muted}>{fastPassLabel(chapter)}</Text> : null}
            </View>
            <Text style={chapter.is_unlocked ? ui.badgePrimary : ui.badgeAccent}>
              {unlockingId === chapter.id
                ? "Desbloqueando…"
                : chapter.is_free
                  ? "GRATIS"
                  : chapter.is_unlocked
                    ? "DESBLOQUEADO ✓"
                    : `${chapter.token_cost} TOKENS`}
            </Text>
          </TouchableOpacity>
        ))}
      </View>
    </ScrollView>
  );
}
