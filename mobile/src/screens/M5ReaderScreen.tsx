/**
 * M5A / M5B · Lector inmersivo — HU-20, HU-22.
 * - Muestra el capítulo real (getChapter): páginas del manga o webtoon una debajo de otra, o el texto de la novela.
 * - Lectura verificada (HU-20 / HU-23): mide cuánto del capítulo recorriste y los segundos de lectura activa
 *   (solo cuentan mientras la App está abierta y te mueves por el capítulo) y los envía con sendReadingTelemetry.
 *   Con el 75 % y 45 segundos el servidor certifica la lectura y ya puedes votar.
 * - Ajustes de lectura (HU-22): tema Noche / Sepia / Papel, tamaño de letra, interlineado y tipo de letra de la
 *   novela; se guardan en tu cuenta (updateMe) y se aplican en todos tus dispositivos.
 * - Comentarios por página (HU-20): se pueden ocultar con un interruptor, tienen marca de spoiler y se reportan.
 */
import Ionicons from "@expo/vector-icons/Ionicons";
import { Stack, router, useLocalSearchParams } from "expo-router";
import { BrandSwitch } from "../components/BrandSwitch";
import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  AppState,
  Platform,
  Image,
  type LayoutChangeEvent,
  type NativeScrollEvent,
  type NativeSyntheticEvent,
  ScrollView,
 
  Text,
  TouchableOpacity,
  View,
} from "react-native";
import { getChapter, getPageComments, mediaUrl, sendReadingTelemetry, updateMe } from "../api/client";
import type { PageComment, ReaderFontFamily, ReaderThemePref } from "../api/types";
import { PageCommentsSheet } from "../components/PageCommentsSheet";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { useSession } from "../session/SessionProvider";
import { fonts } from "../theme/fonts";
import { READER_THEME_LABEL, colors, readerThemes } from "../theme/palettes";
import { ui } from "../theme/styles";

const MIN_PCT = 75;
const MIN_SECONDS = 45;
const IDLE_LIMIT_MS = 30_000; // sin moverse 30 s, el tiempo deja de contar
const SEND_EVERY_MS = 8_000;
const LINE_HEIGHTS = [1.4, 1.6, 1.8];

/** Párrafos del Markdown de la novela (el texto se muestra tal cual, sin marcas de formato). */
function paragraphs(markdown: string): string[] {
  return markdown
    .split(/\n\s*\n/)
    .map((p) => p.replace(/^#+\s*/, "").replace(/\*\*?([^*]+)\*\*?/g, "$1").trim())
    .filter((p) => p && p !== "---" && !p.startsWith("!["));
}

export default function M5ReaderScreen() {
  const { workId, chapterId } = useLocalSearchParams<{ workId: string; chapterId: string }>();
  const { user, refreshUser } = useSession();
  const { data, error, loading, reload } = useAsync(() => getChapter(Number(workId), Number(chapterId)), [workId, chapterId]);
  const comments = useAsync(() => getPageComments(Number(workId), Number(chapterId)).catch(() => null), [workId, chapterId]);

  // Ajustes de lectura (HU-22), tomados de tu cuenta.
  const [theme, setTheme] = useState<ReaderThemePref>(user?.reader_theme_pref ?? "PAPEL");
  const [fontSize, setFontSize] = useState(user?.reader_font_size ?? 18);
  const [family, setFamily] = useState<ReaderFontFamily>(user?.reader_font_family ?? "SANS");
  const [lineHeight, setLineHeight] = useState(user?.reader_line_height ?? 1.6);
  const [showSettings, setShowSettings] = useState(false);
  const [showComments, setShowComments] = useState(true);
  const [sheetPage, setSheetPage] = useState<number | null>(null);

  // Lectura verificada.
  const [readPct, setReadPct] = useState(0);
  const [seconds, setSeconds] = useState(0);
  const [verified, setVerified] = useState(false);
  const track = useRef({ pct: 0, page: 1, maxPage: 1, seconds: 0, lastMove: Date.now(), sent: "", active: AppState.currentState === "active" });
  const offsets = useRef<Record<number, number>>({});
  const viewport = useRef({ height: 0 });
  const pagesTop = useRef(0); // posición del bloque de páginas dentro del capítulo
  const scroller = useRef<ScrollView>(null);
  const resumed = useRef(false); // "Seguir leyendo": vuelve a la página donde te quedaste una sola vez

  const isNovel = data ? data.work.format === "NOVELA_LIGERA" || data.pages.length === 0 : false;
  const totalPages = data ? Math.max(1, isNovel ? 1 : data.pages.length) : 1;

  const send = useCallback(async () => {
    if (!data) return;
    const t = track.current;
    const payload = {
      chapter_id: data.chapter.id,
      last_page_read: Math.min(totalPages, Math.max(1, t.page)),
      max_page_reached: Math.min(totalPages, Math.max(1, t.maxPage, t.page)),
      total_pages: totalPages,
      scroll_pct: Math.round(Math.min(100, t.pct) * 10) / 10,
      active_seconds: Math.round(t.seconds),
    };
    const key = JSON.stringify(payload);
    if (key === t.sent) return;
    t.sent = key;
    try {
      const res = await sendReadingTelemetry(payload);
      if (res.proof_of_read_ok) setVerified(true);
    } catch {
      t.sent = ""; // se reintenta en el siguiente envío
    }
  }, [data, totalPages]);

  useEffect(() => {
    track.current = { pct: 0, page: 1, maxPage: 1, seconds: 0, lastMove: Date.now(), sent: "", active: AppState.currentState === "active" };
    offsets.current = {};
    resumed.current = false;
    setReadPct(0);
    setSeconds(0);
    setVerified(false);
  }, [chapterId]);

  useEffect(() => {
    if (!data) return;
    if (data.progress && data.progress.progress_pct >= MIN_PCT) setReadPct(data.progress.progress_pct);
    const sub = AppState.addEventListener("change", (state) => {
      track.current.active = state === "active";
      if (state !== "active") void send();
    });
    const tick = setInterval(() => {
      const t = track.current;
      if (t.active && Date.now() - t.lastMove < IDLE_LIMIT_MS) {
        t.seconds += 1;
        setSeconds(Math.round(t.seconds));
      }
    }, 1000);
    const flush = setInterval(() => void send(), SEND_EVERY_MS);
    return () => {
      sub.remove();
      clearInterval(tick);
      clearInterval(flush);
      void send();
    };
  }, [data, send]);

  const onScroll = (e: NativeSyntheticEvent<NativeScrollEvent>) => {
    const { contentOffset, layoutMeasurement, contentSize } = e.nativeEvent;
    const t = track.current;
    t.lastMove = Date.now();
    const pct = contentSize.height <= layoutMeasurement.height ? 100 : ((contentOffset.y + layoutMeasurement.height) / contentSize.height) * 100;
    t.pct = Math.max(t.pct, Math.min(100, pct));
    const middle = contentOffset.y + layoutMeasurement.height * 0.5;
    let page = 1;
    Object.entries(offsets.current).forEach(([n, y]) => {
      if (pagesTop.current + y <= middle) page = Math.max(page, Number(n));
    });
    t.page = page;
    t.maxPage = Math.max(t.maxPage, page);
    setReadPct(Math.round(t.pct));
  };

  /** Si ya ibas a la mitad del capítulo, el lector abre en la página donde te quedaste. */
  const resumeAt = (pageNumber: number, y: number) => {
    const last = data?.progress?.last_page_read ?? 1;
    if (resumed.current || last <= 1 || pageNumber !== last) return;
    resumed.current = true;
    track.current.page = last;
    track.current.maxPage = Math.max(track.current.maxPage, last);
    setTimeout(() => scroller.current?.scrollTo({ y: Math.max(0, pagesTop.current + y - 12), animated: false }), 50);
  };

  const onContentSize = (_w: number, h: number) => {
    // Un capítulo corto que cabe en la pantalla ya se recorrió completo.
    if (viewport.current.height && h <= viewport.current.height) {
      track.current.pct = 100;
      setReadPct(100);
    }
  };

  const saveSettings = (changes: { reader_theme_pref?: ReaderThemePref; reader_font_size?: number; reader_font_family?: ReaderFontFamily; reader_line_height?: number }) => {
    void updateMe(changes).then(() => refreshUser().catch(() => undefined)).catch(() => undefined);
  };

  if (loading && !data) return <LoadingView message="Abriendo el capítulo…" />;
  if (error || !data) {
    return (
      <View style={[ui.screen, ui.center]}>
        <Text style={[ui.body, { textAlign: "center" }]}>{error ?? "No se pudo abrir el capítulo."}</Text>
        <TouchableOpacity style={ui.btnSecondary} onPress={() => router.replace(`/work/${workId}`)}>
          <Text style={ui.btnSecondaryText}>Volver a la obra</Text>
        </TouchableOpacity>
        <TouchableOpacity onPress={reload}>
          <Text style={ui.link}>Reintentar</Text>
        </TouchableOpacity>
      </View>
    );
  }

  const reader = readerThemes[theme];
  const dark = theme === "OLED";
  const card = { backgroundColor: reader.card, borderColor: dark ? "rgba(245, 229, 203, 0.16)" : colors.border };
  const textColor = { color: reader.text };
  const mutedColor = { color: reader.muted };
  const pageComments = (n: number): PageComment[] => (comments.data?.comments ?? []).filter((c) => c.page_number === n);
  const countFor = (n: number) => comments.data?.counts_by_page[String(n)] ?? 0;
  const secondsLeft = Math.max(0, MIN_SECONDS - seconds);
  const pctLeft = Math.max(0, MIN_PCT - readPct);

  const goVote = async () => {
    await send();
    router.push({ pathname: "/vote", params: { workId, chapterId } });
  };

  const commentLink = (n: number, label: string) =>
    showComments ? (
      <TouchableOpacity onPress={() => setSheetPage(n)} style={{ flexDirection: "row", alignItems: "center", gap: 6, paddingVertical: 6 }}>
        <Ionicons name="chatbubble-ellipses-outline" size={18} color={reader.muted} />
        <Text style={[ui.muted, mutedColor]}>{countFor(n) ? `${countFor(n)} ${countFor(n) === 1 ? "comentario" : "comentarios"}` : label}</Text>
      </TouchableOpacity>
    ) : null;

  return (
    <View style={{ flex: 1, backgroundColor: reader.bg }}>
      <Stack.Screen
        options={{
          headerStyle: { backgroundColor: dark ? reader.bg : colors.background },
          headerTintColor: reader.text,
          headerTitleStyle: { fontFamily: fonts.display, color: reader.text },
        }}
      />
      <ScrollView
        ref={scroller}
        style={{ flex: 1 }}
        contentContainerStyle={ui.content}
        onScroll={onScroll}
        scrollEventThrottle={250}
        onLayout={(e: LayoutChangeEvent) => (viewport.current.height = e.nativeEvent.layout.height)}
        onContentSizeChange={onContentSize}
      >
        <View style={[ui.card, card]}>
          <Text style={ui.kicker}>
            {data.work.title.toUpperCase()} · CAPÍTULO {data.chapter.chapter_number}
          </Text>
          <Text style={[ui.h1, textColor]}>{data.chapter.title}</Text>
          <View style={ui.sectionHeader}>
            <TouchableOpacity onPress={() => setShowSettings(!showSettings)} style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
              <Ionicons name="text" size={18} color={reader.text} />
              <Text style={[ui.link, textColor]}>{showSettings ? "Cerrar ajustes" : "Ajustes de lectura"}</Text>
            </TouchableOpacity>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
              <Text style={[ui.muted, mutedColor]}>Comentarios</Text>
              <BrandSwitch value={showComments} onValueChange={setShowComments} />
            </View>
          </View>
          {showSettings ? (
            <View style={{ gap: 8 }}>
              <View style={ui.row}>
                {(Object.keys(readerThemes) as ReaderThemePref[]).map((option) => (
                  <TouchableOpacity
                    key={option}
                    style={[ui.chip, theme === option && ui.chipActive]}
                    onPress={() => {
                      setTheme(option);
                      saveSettings({ reader_theme_pref: option });
                    }}
                  >
                    <Text style={[ui.chipText, theme === option && ui.chipTextActive]}>{READER_THEME_LABEL[option]}</Text>
                  </TouchableOpacity>
                ))}
              </View>
              {isNovel ? (
                <>
                  <View style={ui.row}>
                    {[14, 16, 18, 21, 24].map((size) => (
                      <TouchableOpacity
                        key={size}
                        style={[ui.chip, fontSize === size && ui.chipActive]}
                        onPress={() => {
                          setFontSize(size);
                          saveSettings({ reader_font_size: size });
                        }}
                      >
                        <Text style={[ui.chipText, fontSize === size && ui.chipTextActive, { fontSize: 10 + size / 3 }]}>Aa</Text>
                      </TouchableOpacity>
                    ))}
                  </View>
                  <View style={ui.row}>
                    {LINE_HEIGHTS.map((value) => (
                      <TouchableOpacity
                        key={value}
                        style={[ui.chip, Math.abs(lineHeight - value) < 0.05 && ui.chipActive]}
                        onPress={() => {
                          setLineHeight(value);
                          saveSettings({ reader_line_height: value });
                        }}
                      >
                        <Text style={[ui.chipText, Math.abs(lineHeight - value) < 0.05 && ui.chipTextActive]}>
                          {value === 1.4 ? "Compacto" : value === 1.6 ? "Normal" : "Amplio"}
                        </Text>
                      </TouchableOpacity>
                    ))}
                    {(["SANS", "SERIF"] as ReaderFontFamily[]).map((value) => (
                      <TouchableOpacity
                        key={value}
                        style={[ui.chip, family === value && ui.chipActive]}
                        onPress={() => {
                          setFamily(value);
                          saveSettings({ reader_font_family: value });
                        }}
                      >
                        <Text style={[ui.chipText, family === value && ui.chipTextActive]}>{value === "SANS" ? "Redonda" : "Con serifa"}</Text>
                      </TouchableOpacity>
                    ))}
                  </View>
                </>
              ) : null}
            </View>
          ) : null}
        </View>

        {isNovel ? (
          <View style={{ gap: 14, paddingHorizontal: 4 }}>
            {paragraphs(data.novel_content_md).map((text, i) => (
              <Text
                key={i}
                style={{
                  color: reader.text,
                  fontSize,
                  lineHeight: Math.round(fontSize * lineHeight),
                  fontFamily: family === "SERIF" ? (Platform.OS === "ios" ? "Georgia" : "serif") : fonts.body,
                }}
              >
                {text}
              </Text>
            ))}
            {commentLink(1, "Comentar este capítulo")}
          </View>
        ) : (
          <View style={{ gap: 6 }} onLayout={(e) => (pagesTop.current = e.nativeEvent.layout.y)}>
            {data.pages.map((page) => (
              <View
                key={page.page_number}
                onLayout={(e) => {
                  offsets.current[page.page_number] = e.nativeEvent.layout.y;
                  resumeAt(page.page_number, e.nativeEvent.layout.y);
                }}
              >
                <Image
                  source={{ uri: mediaUrl(page.image_url) }}
                  style={{ width: "100%", aspectRatio: page.width_px / Math.max(1, page.height_px), borderRadius: 6, backgroundColor: reader.card }}
                  accessibilityLabel={`Página ${page.page_number}`}
                />
                {commentLink(page.page_number, `Comentar la página ${page.page_number}`)}
              </View>
            ))}
          </View>
        )}

        {data.glossary_terms.length ? (
          <View style={[ui.card, card]}>
            <Text style={[ui.h2, textColor]}>Glosario sin spoilers</Text>
            {data.glossary_terms.map((term) => (
              <Text key={term.id} style={[ui.body, textColor]}>
                <Text style={{ fontFamily: fonts.bodyBold }}>{term.term}: </Text>
                {term.definition}
              </Text>
            ))}
          </View>
        ) : null}

        <View style={[ui.card, card]}>
          {verified ? (
            <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              <Ionicons name="checkmark-circle" size={22} color={colors.success} />
              <Text style={[ui.body, textColor, { fontFamily: fonts.bodyBold }]}>Lectura verificada: ya puedes votar</Text>
            </View>
          ) : (
            <Text style={[ui.muted, mutedColor]}>
              Para votar: lee al menos el 75 % y 45 segundos.{" "}
              {pctLeft > 0 || secondsLeft > 0
                ? `Llevas ${readPct} % y ${seconds} s.`
                : "¡Listo! Estamos verificando tu lectura."}
            </Text>
          )}
          <View style={ui.track}>
            <View style={[ui.trackFill, { width: `${Math.min(100, readPct)}%` }, verified && { backgroundColor: colors.success }]} />
          </View>
        </View>

        <TouchableOpacity style={ui.btnAccent} onPress={() => void goVote()}>
          <Text style={ui.btnAccentText}>Terminar capítulo · Votar</Text>
        </TouchableOpacity>
        {data.next_chapter_id ? (
          <TouchableOpacity
            style={[ui.btnSecondary, dark && { borderColor: reader.text }]}
            onPress={() => {
              void send();
              router.replace(`/reader/${workId}/${data.next_chapter_id}`);
            }}
          >
            <Text style={[ui.btnSecondaryText, textColor]}>Siguiente capítulo</Text>
          </TouchableOpacity>
        ) : null}
      </ScrollView>

      <PageCommentsSheet
        visible={sheetPage !== null}
        workId={Number(workId)}
        chapterId={data.chapter.id}
        pageNumber={sheetPage ?? 1}
        title={isNovel ? "Comentarios del capítulo" : `Comentarios · página ${sheetPage ?? 1}`}
        comments={sheetPage !== null ? pageComments(sheetPage) : []}
        onClose={() => setSheetPage(null)}
        onChanged={() => void comments.reload()}
      />
    </View>
  );
}
