/**
 * M5A / M5B · Lector inmersivo — HU-20, HU-22, HU-30.
 * Muestra el capítulo real (getChapter): las páginas WebP del manga o webtoon, una debajo de otra, o el texto
 * de la novela ligera con los temas de lectura (OLED, Sepia, Papel), y el glosario sin spoilers del capítulo.
 * FASE 1 (pendiente, Sofía): enviar la telemetría Proof-of-Read REAL (sendReadingTelemetry) según el recorrido
 * y el tiempo de lectura medidos, comentarios por página (getPageComments) y ajustes del lector (HU-22).
 * Hasta entonces no se envía telemetría: para votar hace falta haber leído con el lector completo.
 */
import { router, useLocalSearchParams } from "expo-router";
import React, { useState } from "react";
import { Image, ScrollView, Text, TouchableOpacity, View } from "react-native";
import { getChapter, mediaUrl } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { fonts } from "../theme/fonts";
import { colors, readerThemes, type ReaderThemeName } from "../theme/palettes";
import { ui } from "../theme/styles";

const THEME_LABEL: Record<ReaderThemeName, string> = { OLED: "Negro OLED", SEPIA: "Sepia", PAPEL: "Papel" };

/** Párrafos del Markdown de la novela (el texto se muestra tal cual, sin marcas de formato). */
function paragraphs(markdown: string): string[] {
  return markdown
    .split(/\n\s*\n/)
    .map((p) => p.replace(/^#+\s*/, "").replace(/\*\*?([^*]+)\*\*?/g, "$1").trim())
    .filter((p) => p && p !== "---" && !p.startsWith("!["));
}

export default function M5ReaderScreen() {
  const { workId, chapterId } = useLocalSearchParams<{ workId: string; chapterId: string }>();
  const [theme, setTheme] = useState<ReaderThemeName>("PAPEL");
  const [showGlossary, setShowGlossary] = useState(false);
  const { data, error, loading, reload } = useAsync(() => getChapter(Number(workId), Number(chapterId)), [workId, chapterId]);

  if (loading && !data) return <LoadingView message="Abriendo el capítulo…" />;
  if (error || !data) return <ErrorView message={error ?? "No se pudo abrir el capítulo."} onRetry={reload} />;

  const isNovel = data.work.format === "NOVELA_LIGERA" || data.pages.length === 0;
  const reader = readerThemes[theme];

  return (
    <ScrollView style={[ui.screen, isNovel ? { backgroundColor: reader.bg } : null]} contentContainerStyle={ui.content}>
      <View style={ui.card}>
        <Text style={ui.kicker}>
          {data.work.title.toUpperCase()} · CAPÍTULO {data.chapter.chapter_number}
        </Text>
        <Text style={ui.h1}>{data.chapter.title}</Text>
        {isNovel ? (
          <View style={ui.row}>
            {(Object.keys(readerThemes) as ReaderThemeName[]).map((option) => (
              <TouchableOpacity key={option} style={[ui.chip, theme === option && ui.chipActive]} onPress={() => setTheme(option)}>
                <Text style={[ui.chipText, theme === option && ui.chipTextActive]}>{THEME_LABEL[option]}</Text>
              </TouchableOpacity>
            ))}
          </View>
        ) : (
          <Text style={ui.muted}>
            {data.pages.length} páginas · {data.work.reading_dir === "RTL" ? "se lee de derecha a izquierda" : "se lee de izquierda a derecha"}
          </Text>
        )}
      </View>

      {isNovel ? (
        <View style={{ gap: 14, paddingHorizontal: 4 }}>
          {paragraphs(data.novel_content_md).map((text, i) => (
            <Text key={i} style={{ color: reader.text, fontSize: 18, lineHeight: 29 }}>
              {text}
            </Text>
          ))}
        </View>
      ) : (
        <View style={{ gap: 8 }}>
          {data.pages.map((page) => (
            <Image
              key={page.page_number}
              source={{ uri: mediaUrl(page.image_url) }}
              style={{ width: "100%", aspectRatio: page.width_px / Math.max(1, page.height_px), borderRadius: 6, backgroundColor: colors.surfaceElevated }}
              accessibilityLabel={`Página ${page.page_number}`}
            />
          ))}
        </View>
      )}

      {data.glossary_terms.length ? (
        <View style={ui.card}>
          <TouchableOpacity onPress={() => setShowGlossary(!showGlossary)}>
            <Text style={ui.link}>{showGlossary ? "Ocultar glosario" : `Glosario sin spoilers (${data.glossary_terms.length})`}</Text>
          </TouchableOpacity>
          {showGlossary
            ? data.glossary_terms.map((term) => (
                <Text key={term.id} style={ui.body}>
                  <Text style={{ fontFamily: fonts.bodyBold }}>{term.term}: </Text>
                  {term.definition}
                </Text>
              ))
            : null}
        </View>
      ) : null}

      <TouchableOpacity style={ui.btnPrimary} onPress={() => router.push({ pathname: "/vote", params: { workId, chapterId } })}>
        <Text style={ui.btnPrimaryText}>Terminar capítulo · Votar en el torneo</Text>
      </TouchableOpacity>
      {data.next_chapter_id ? (
        <TouchableOpacity style={ui.btnSecondary} onPress={() => router.replace(`/reader/${workId}/${data.next_chapter_id}`)}>
          <Text style={ui.btnSecondaryText}>Siguiente capítulo</Text>
        </TouchableOpacity>
      ) : null}
    </ScrollView>
  );
}
