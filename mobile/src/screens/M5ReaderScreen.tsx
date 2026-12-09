/**
 * M5A / M5B · Lector inmersivo — HU-06.1, HU-06.2 (matriz MoSCoW) y HU-20, HU-22 (tablero del equipo).
 * - Manga y cómic (M5A): modo Vertical (desplazamiento continuo) o Página a página, en dirección oriental (RTL) u
 *   occidental (LTR); el modo se recuerda por obra en el teléfono. Zoom de pellizco y doble toque de 1x a 3x
 *   (en Vertical, el doble toque abre la página a pantalla completa). Las páginas se cargan cuando se acercan a la
 *   pantalla y las 2 siguientes se precargan. La página exacta se guarda en el teléfono y se manda al servidor
 *   cada vez que avanzas; al volver, el lector abre ahí.
 * - Novela ligera (M5B): texto con su formato, ilustraciones intercaladas a pantalla completa con un toque y
 *   términos del glosario que abren su ficha en una hoja inferior.
 * - Lectura verificada: mide el recorrido y los segundos de lectura activa (solo cuentan con la App abierta y
 *   moviéndote por el capítulo) y los envía con sendReadingTelemetry. Con 75 % y 45 s ya puedes votar.
 * - Ajustes (HU-22): tema Noche / Sepia / Papel, letra, interlineado y tipo de letra; se guardan en tu cuenta.
 * - Comentarios por página (HU-20): con interruptor para ocultarlos, marca de spoiler y reporte.
 */
import Ionicons from "@expo/vector-icons/Ionicons";
import { Stack, router, useLocalSearchParams } from "expo-router";
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AppState,
  FlatList,
  Image,
  type LayoutChangeEvent,
  type NativeScrollEvent,
  type NativeSyntheticEvent,
  PixelRatio,
  Pressable,
  ScrollView,
  Text,
  TouchableOpacity,
  View,
  useWindowDimensions,
} from "react-native";
import { getChapter, getPageComments, mediaUrl, pageImageUrl, sendReadingTelemetry, updateMe } from "../api/client";
import type { ChapterPage, GlossaryTerm, PageComment, ReaderFontFamily, ReaderThemePref } from "../api/types";
import { BrandSwitch } from "../components/BrandSwitch";
import { GlossarySheet } from "../components/GlossarySheet";
import { ImageViewer } from "../components/ImageViewer";
import { NovelText } from "../components/NovelText";
import { PageCommentsSheet } from "../components/PageCommentsSheet";
import { PollCard } from "../components/PollCard";
import { LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { ZoomableImage } from "../components/ZoomableImage";
import { useSession } from "../session/SessionProvider";
import { type ReadingMode, guardarModo, guardarPagina, modoGuardado, paginaGuardada } from "../storage/lectura";
import { fonts } from "../theme/fonts";
import { READER_THEME_LABEL, colors, readerThemes } from "../theme/palettes";
import { ui } from "../theme/styles";

const MIN_PCT = 75;
const MIN_SECONDS = 45;
const IDLE_LIMIT_MS = 30_000; // sin moverse 30 s, el tiempo deja de contar
const SEND_EVERY_MS = 8_000;
const SEND_MIN_GAP_MS = 1_500; // al cambiar de página se avisa al servidor, sin saturarlo
const LINE_HEIGHTS = [1.4, 1.6, 1.8];
const PAD = 16;
const GAP = 6;
const COMMENT_ROW = 36;
const DOUBLE_TAP_MS = 280;
const END = "fin" as const;

const MODE_LABEL: Record<ReadingMode, string> = { VERTICAL: "Vertical", RTL: "Páginas ← (oriental)", LTR: "Páginas → (occidental)" };

type SettingsChange = { reader_theme_pref?: ReaderThemePref; reader_font_size?: number; reader_font_family?: ReaderFontFamily; reader_line_height?: number };

export default function M5ReaderScreen() {
  const { workId, chapterId } = useLocalSearchParams<{ workId: string; chapterId: string }>();
  const { user, refreshUser } = useSession();
  const { width: windowWidth } = useWindowDimensions();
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

  // Modo de lectura, zoom y hojas.
  const [mode, setMode] = useState<ReadingMode>("VERTICAL");
  const [startPage, setStartPage] = useState<number | null>(null); // página donde abre (teléfono o servidor)
  const [currentPage, setCurrentPage] = useState(1);
  const [zoomed, setZoomed] = useState(false);
  const [viewer, setViewer] = useState<{ uri: string; aspect: number; caption: string } | null>(null);
  const [glossaryTerm, setGlossaryTerm] = useState<GlossaryTerm | null>(null);
  const [pagedSize, setPagedSize] = useState({ width: windowWidth, height: 0 });
  const [headerH, setHeaderH] = useState(0);

  // Lectura verificada.
  const [readPct, setReadPct] = useState(0);
  const [seconds, setSeconds] = useState(0);
  const [verified, setVerified] = useState(false);
  const track = useRef({ pct: 0, page: 1, maxPage: 1, seconds: 0, lastMove: Date.now(), sent: "", lastSend: 0, active: AppState.currentState === "active" });
  const viewport = useRef({ height: 0 });
  const verticalList = useRef<FlatList<ChapterPage>>(null);
  const resumed = useRef(false);
  const lastTap = useRef(0);

  const isNovel = data ? data.work.format === "NOVELA_LIGERA" || data.pages.length === 0 : false;
  const canPage = !!data && !isNovel && data.work.format !== "WEBTOON_VERTICAL";
  const pages = data?.pages ?? [];
  const totalPages = data ? Math.max(1, isNovel ? 1 : pages.length) : 1;
  const contentWidth = windowWidth - PAD * 2;
  // HU-03.2: cada página llega en 360, 720 y 1080 px; se baja la que cubre la pantalla (en píxeles reales).
  const targetPx = Math.round(windowWidth * PixelRatio.get());

  // Alturas de cada página en modo Vertical (para cargar solo las cercanas y saber en qué página vas).
  const layout = useMemo(() => {
    const heights = pages.map((p) => Math.round((contentWidth * p.height_px) / Math.max(1, p.width_px)) + (showComments ? COMMENT_ROW : 0) + GAP);
    const offsets: number[] = [];
    let y = PAD + headerH;
    for (const h of heights) {
      offsets.push(y);
      y += h;
    }
    return { heights, offsets };
  }, [pages, contentWidth, showComments, headerH]);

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
    t.lastSend = Date.now();
    try {
      const res = await sendReadingTelemetry(payload);
      if (res.proof_of_read_ok) setVerified(true);
    } catch {
      t.sent = ""; // se reintenta en el siguiente envío
    }
  }, [data, totalPages]);

  /** Cambio de página: se guarda en el teléfono, se avisa al servidor y se precargan las 2 siguientes. */
  const onPage = useCallback(
    (page: number) => {
      const t = track.current;
      t.lastMove = Date.now();
      if (page === t.page) return;
      t.page = page;
      t.maxPage = Math.max(t.maxPage, page);
      setCurrentPage(page);
      if (data) void guardarPagina(data.chapter.id, page);
      pages.slice(page, page + 2).forEach((p) => {
        const uri = pageImageUrl(p, targetPx);
        if (uri) void Image.prefetch(uri).catch(() => undefined);
      });
      if (Date.now() - t.lastSend > SEND_MIN_GAP_MS) void send();
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [data, pages, send],
  );

  useEffect(() => {
    track.current = { pct: 0, page: 1, maxPage: 1, seconds: 0, lastMove: Date.now(), sent: "", lastSend: 0, active: AppState.currentState === "active" };
    resumed.current = false;
    setStartPage(null);
    setCurrentPage(1);
    setReadPct(0);
    setSeconds(0);
    setVerified(false);
    setZoomed(false);
  }, [chapterId]);

  // Página donde abre (la más avanzada entre el teléfono y el servidor) y modo guardado para esta obra.
  useEffect(() => {
    if (!data) return;
    let alive = true;
    void (async () => {
      const [local, saved] = await Promise.all([paginaGuardada(data.chapter.id), canPage ? modoGuardado(data.work.id) : null]);
      if (!alive) return;
      const server = data.progress?.last_page_read ?? 1;
      const page = Math.min(totalPages, Math.max(1, local ?? 1, server));
      track.current.page = page;
      track.current.maxPage = Math.max(track.current.maxPage, page);
      setCurrentPage(page);
      if (saved) setMode(saved);
      setStartPage(page);
      pages.slice(page - 1, page + 2).forEach((p) => {
        const uri = pageImageUrl(p, targetPx);
        if (uri) void Image.prefetch(uri).catch(() => undefined);
      });
    })();
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data]);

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

  // Modo Vertical: al tener la altura del encabezado, salta a la página donde te quedaste (una sola vez).
  useEffect(() => {
    if (resumed.current || startPage === null || isNovel || mode !== "VERTICAL" || !headerH) return;
    resumed.current = true;
    if (startPage > 1) {
      const y = layout.offsets[startPage - 1] - 12;
      setTimeout(() => verticalList.current?.scrollToOffset({ offset: Math.max(0, y), animated: false }), 60);
    }
  }, [startPage, headerH, layout, mode, isNovel]);

  const markPct = (pct: number) => {
    const t = track.current;
    t.pct = Math.max(t.pct, Math.min(100, pct));
    setReadPct(Math.round(t.pct));
  };

  const onVerticalScroll = (e: NativeSyntheticEvent<NativeScrollEvent>) => {
    const { contentOffset, layoutMeasurement, contentSize } = e.nativeEvent;
    track.current.lastMove = Date.now();
    markPct(contentSize.height <= layoutMeasurement.height ? 100 : ((contentOffset.y + layoutMeasurement.height) / contentSize.height) * 100);
    if (isNovel) return;
    const middle = contentOffset.y + layoutMeasurement.height * 0.4;
    let page = 1;
    layout.offsets.forEach((y, i) => {
      if (y <= middle) page = i + 1;
    });
    onPage(page);
  };

  const onPagedScroll = (e: NativeSyntheticEvent<NativeScrollEvent>) => {
    const w = pagedSize.width || windowWidth;
    const index = Math.round(e.nativeEvent.contentOffset.x / w);
    track.current.lastMove = Date.now();
    if (index >= pages.length) {
      markPct(100);
      onPage(pages.length);
    } else {
      markPct(((index + 1) / pages.length) * 100);
      onPage(index + 1);
    }
  };

  const onContentSize = (_w: number, h: number) => {
    // Un capítulo corto que cabe en la pantalla ya se recorrió completo.
    if (viewport.current.height && h <= viewport.current.height) markPct(100);
  };

  const saveSettings = (changes: SettingsChange) => {
    void updateMe(changes).then(() => refreshUser().catch(() => undefined)).catch(() => undefined);
  };

  const changeMode = (next: ReadingMode) => {
    if (next === mode || !data) return;
    resumed.current = next !== "VERTICAL"; // en Vertical vuelve a saltar a la página actual
    setStartPage(track.current.page);
    setZoomed(false);
    setMode(next);
    void guardarModo(data.work.id, next);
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
  const linkColor = dark ? colors.accent : colors.accentText;
  const pageComments = (n: number): PageComment[] => (comments.data?.comments ?? []).filter((c) => c.page_number === n);
  const countFor = (n: number) => comments.data?.counts_by_page[String(n)] ?? 0;
  const secondsLeft = Math.max(0, MIN_SECONDS - seconds);
  const pctLeft = Math.max(0, MIN_PCT - readPct);
  const paged = canPage && mode !== "VERTICAL";

  const goVote = async () => {
    await send();
    router.push({ pathname: "/vote", params: { workId, chapterId } });
  };

  const openPage = (page: ChapterPage) => {
    const uri = mediaUrl(page.image_url);
    if (uri) setViewer({ uri, aspect: page.width_px / Math.max(1, page.height_px), caption: `Página ${page.page_number}` });
  };

  /** En modo Vertical, el doble toque sobre una página la abre a pantalla completa con zoom. */
  const onPageTap = (page: ChapterPage) => {
    const now = Date.now();
    if (now - lastTap.current < DOUBLE_TAP_MS) {
      lastTap.current = 0;
      openPage(page);
    } else lastTap.current = now;
  };

  const commentLink = (n: number, label: string) =>
    showComments ? (
      <TouchableOpacity onPress={() => setSheetPage(n)} style={{ flexDirection: "row", alignItems: "center", gap: 6, height: COMMENT_ROW }}>
        <Ionicons name="chatbubble-ellipses-outline" size={18} color={reader.muted} />
        <Text style={[ui.muted, mutedColor]}>{countFor(n) ? `${countFor(n)} ${countFor(n) === 1 ? "comentario" : "comentarios"}` : label}</Text>
      </TouchableOpacity>
    ) : null;

  const header = (
    <View style={[ui.card, card]}>
      <Text style={ui.kicker}>
        {data.work.title.toUpperCase()} · CAPÍTULO {data.chapter.chapter_number}
      </Text>
      <Text style={[paged ? ui.h2 : ui.h1, textColor]}>{data.chapter.title}</Text>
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
          {canPage ? (
            <>
              <Text style={[ui.muted, mutedColor]}>Modo de lectura{data.work.reading_dir === "RTL" ? " · esta obra se lee de derecha a izquierda" : ""}</Text>
              <View style={ui.row}>
                {(["VERTICAL", "RTL", "LTR"] as ReadingMode[]).map((option) => (
                  <TouchableOpacity key={option} style={[ui.chip, mode === option && ui.chipActive]} onPress={() => changeMode(option)}>
                    <Text style={[ui.chipText, mode === option && ui.chipTextActive]}>{MODE_LABEL[option]}</Text>
                  </TouchableOpacity>
                ))}
              </View>
            </>
          ) : null}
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
  );

  const footer = (
    <View style={{ gap: 14 }}>
      {data.poll ? (
        <PollCard
          key={data.poll.id}
          poll={data.poll}
          workId={Number(workId)}
          chapterId={data.chapter.id}
          textColor={reader.text}
          mutedColor={reader.muted}
          cardStyle={card}
        />
      ) : null}
      {data.glossary_terms.length ? (
        <View style={[ui.card, card]}>
          <Text style={[ui.h2, textColor]}>Glosario sin spoilers</Text>
          {data.glossary_terms.map((term) => (
            <TouchableOpacity key={term.id} onPress={() => setGlossaryTerm(term)} accessibilityHint="Abre la ficha del glosario">
              <Text style={[ui.body, textColor]}>
                <Text style={{ fontFamily: fonts.bodyBold, color: linkColor }}>{term.term}: </Text>
                {term.definition}
              </Text>
            </TouchableOpacity>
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
            {pctLeft > 0 || secondsLeft > 0 ? `Llevas ${readPct} % y ${seconds} s.` : "¡Listo! Estamos verificando tu lectura."}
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
    </View>
  );

  const renderVerticalPage = ({ item, index }: { item: ChapterPage; index: number }) => (
    <View style={{ height: layout.heights[index], paddingBottom: GAP }}>
      <Pressable onPress={() => onPageTap(item)} accessibilityLabel={`Página ${item.page_number}`} accessibilityHint="Toca dos veces para ampliar">
        <Image
          source={{ uri: pageImageUrl(item, targetPx) }}
          style={{ width: contentWidth, height: Math.round((contentWidth * item.height_px) / Math.max(1, item.width_px)), borderRadius: 6, backgroundColor: reader.card }}
        />
      </Pressable>
      {commentLink(item.page_number, `Comentar la página ${item.page_number}`)}
    </View>
  );

  type PagedItem = ChapterPage | typeof END;
  const pagedData: PagedItem[] = [...pages, END];

  const renderPagedItem = ({ item }: { item: PagedItem }) => {
    const { width, height } = pagedSize;
    if (item === END) {
      return (
        <ScrollView style={{ width, height }} contentContainerStyle={[ui.content, { paddingTop: PAD }]}>
          <Text style={[ui.h2, textColor]}>Fin del capítulo {data.chapter.chapter_number}</Text>
          {footer}
        </ScrollView>
      );
    }
    return (
      <ZoomableImage
        uri={pageImageUrl(item, targetPx)}
        width={width}
        height={height}
        aspect={item.width_px / Math.max(1, item.height_px)}
        label={`Página ${item.page_number}`}
        onZoomChange={setZoomed}
      />
    );
  };

  return (
    <View style={{ flex: 1, backgroundColor: reader.bg }}>
      <Stack.Screen
        options={{
          headerStyle: { backgroundColor: dark ? reader.bg : colors.background },
          headerTintColor: reader.text,
          headerTitleStyle: { fontFamily: fonts.display, color: reader.text },
        }}
      />

      {isNovel ? (
        <ScrollView
          style={{ flex: 1 }}
          contentContainerStyle={ui.content}
          onScroll={onVerticalScroll}
          scrollEventThrottle={250}
          onLayout={(e: LayoutChangeEvent) => (viewport.current.height = e.nativeEvent.layout.height)}
          onContentSizeChange={onContentSize}
        >
          {header}
          <NovelText
            markdown={data.novel_content_md}
            terms={data.glossary_terms}
            color={reader.text}
            linkColor={linkColor}
            fontSize={fontSize}
            lineHeight={lineHeight}
            serif={family === "SERIF"}
            onTerm={setGlossaryTerm}
            onImage={(uri, aspect, caption) => setViewer({ uri, aspect, caption: caption || "Ilustración" })}
          />
          {commentLink(1, "Comentar este capítulo")}
          {footer}
        </ScrollView>
      ) : paged ? (
        <View style={{ flex: 1 }}>
          <View style={{ paddingHorizontal: PAD, paddingTop: 10, paddingBottom: 6 }}>{header}</View>
          <View style={{ flex: 1 }} onLayout={(e: LayoutChangeEvent) => setPagedSize({ width: e.nativeEvent.layout.width, height: e.nativeEvent.layout.height })}>
            {pagedSize.height > 0 && startPage !== null ? (
              <FlatList
                key={`${chapterId}-${mode}`}
                data={pagedData}
                keyExtractor={(item) => (item === END ? END : String(item.page_number))}
                renderItem={renderPagedItem}
                horizontal
                pagingEnabled
                inverted={mode === "RTL"}
                scrollEnabled={!zoomed}
                showsHorizontalScrollIndicator={false}
                getItemLayout={(_d, index) => ({ length: pagedSize.width, offset: pagedSize.width * index, index })}
                initialScrollIndex={Math.min(pages.length - 1, Math.max(0, startPage - 1))}
                initialNumToRender={2}
                maxToRenderPerBatch={2}
                windowSize={3}
                onScroll={onPagedScroll}
                scrollEventThrottle={100}
              />
            ) : null}
          </View>
          <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: PAD, paddingVertical: 8, gap: 8 }}>
            <Text style={[ui.muted, mutedColor, { flex: 1 }]}>
              {currentPage >= pages.length && readPct >= 100 ? "Fin del capítulo" : `Página ${currentPage} de ${pages.length}`}
              {mode === "RTL" && currentPage === 1 ? " · desliza hacia la derecha para avanzar" : ""}
            </Text>
            {showComments && currentPage <= pages.length ? (
              <TouchableOpacity onPress={() => setSheetPage(currentPage)} style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
                <Ionicons name="chatbubble-ellipses-outline" size={18} color={reader.muted} />
                <Text style={[ui.muted, mutedColor]}>{countFor(currentPage) || "Comentar"}</Text>
              </TouchableOpacity>
            ) : null}
          </View>
        </View>
      ) : (
        <FlatList
          ref={verticalList}
          key={`${chapterId}-vertical`}
          data={pages}
          keyExtractor={(item) => String(item.page_number)}
          renderItem={renderVerticalPage}
          contentContainerStyle={{ paddingHorizontal: PAD, paddingTop: PAD, paddingBottom: 36 }}
          ListHeaderComponent={<View onLayout={(e) => setHeaderH(Math.round(e.nativeEvent.layout.height) + 14)} style={{ marginBottom: 14 }}>{header}</View>}
          ListFooterComponent={<View style={{ marginTop: 8 }}>{footer}</View>}
          getItemLayout={(_d, index) => ({ length: layout.heights[index] ?? 0, offset: layout.offsets[index] ?? 0, index })}
          initialNumToRender={2}
          maxToRenderPerBatch={2}
          windowSize={5}
          onScroll={onVerticalScroll}
          scrollEventThrottle={200}
          onLayout={(e: LayoutChangeEvent) => (viewport.current.height = e.nativeEvent.layout.height)}
          onContentSizeChange={onContentSize}
        />
      )}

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
      <ImageViewer uri={viewer?.uri ?? null} aspect={viewer?.aspect ?? 1} caption={viewer?.caption} onClose={() => setViewer(null)} />
      <GlossarySheet term={glossaryTerm} onClose={() => setGlossaryTerm(null)} />
    </View>
  );
}
