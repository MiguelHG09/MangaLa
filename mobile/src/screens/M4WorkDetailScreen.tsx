/**
 * M4 · Ficha de obra — HU-06, HU-07, HU-19 (GET /api/works/{id}).
 * Capítulos con su estado (gratis / desbloqueado / costo en Tokens), desbloqueo real con Tokens,
 * calificación con histograma y barra de preventa física (Balam Escrow).
 */
import { router, useLocalSearchParams } from "expo-router";
import React, { useState } from "react";
import { Alert, Image, Platform, ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";
import { ApiError, checkout, getWork, mediaUrl, unlockChapter } from "../api/client";
import type { ChapterListItem, MerchItem, PaymentMethod, SalesChannel } from "../api/types";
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
  if (ms <= 0) return "Ya es gratis";
  const horas = Math.ceil(ms / 3_600_000);
  if (horas < 24) return `Gratis para todos en ${horas} h`;
  const dias = Math.ceil(horas / 24);
  return `Gratis para todos en ${dias} ${dias === 1 ? "día" : "días"}`;
}

// Estados del dinero (manual de marca v2.1): Fondos retenidos, Meta alcanzada, Reembolsado, Cancelado.
const ESCROW_STATE: Record<string, { label: string; style: "badgeAccent" | "badgeSuccess" | "badgeNeutral" | "badgeDanger"; text: string }> = {
  COLLECTING_IN_ESCROW: { label: "Fondos retenidos", style: "badgeAccent", text: "La preventa está en curso." },
  IN_PRINTING: { label: "Meta alcanzada", style: "badgeSuccess", text: "Se imprime el tomo." },
  REFUNDED: { label: "Reembolsado", style: "badgeNeutral", text: "El dinero volvió a cada lector." },
  CANCELLED: { label: "Cancelado", style: "badgeDanger", text: "La preventa no llegó a la meta." },
};
const MERCH_TYPE: Record<string, string> = { APPAREL: "Ropa", POSTER: "Póster", COLLECTIBLE: "Coleccionable", DIGITAL_VOLUME: "Tomo digital" };
const CHANNEL: SalesChannel = Platform.OS === "ios" ? "APP_STORE" : Platform.OS === "android" ? "PLAY_STORE" : "WEB";

export default function M4WorkDetailScreen() {
  const params = useLocalSearchParams<{ id: string }>();
  const workId = Number(params.id);
  const { tokenBalance, setTokenBalance } = useSession();
  const { data, error, loading, reload } = useAsync(() => getWork(workId), [workId]);
  const [unlockingId, setUnlockingId] = useState<number | null>(null);
  const [buying, setBuying] = useState<MerchItem | null>(null);
  const [city, setCity] = useState("");
  const [method, setMethod] = useState<PaymentMethod>("CARD_HN");
  const [paying, setPaying] = useState(false);

  if (loading && !data) return <LoadingView message="Cargando la obra…" />;
  if (error || !data) return <ErrorView message={error ?? "Obra no encontrada."} onRetry={reload} />;

  const { work, author, category, tags, chapters, presale_campaign: presale, rating, progress } = data;

  const openChapter = (chapter: ChapterListItem) => router.push(`/reader/${work.id}/${chapter.id}`);
  const merch = (data.merch_items ?? []).filter((item) => item.is_active && item.item_type !== "DIGITAL_VOLUME");

  const buyMerch = async () => {
    if (!buying) return;
    if (city.trim().length < 3) {
      Alert.alert("Falta la ciudad", "Escribe la ciudad donde quieres recibir tu pedido.");
      return;
    }
    setPaying(true);
    try {
      const result = await checkout({
        item_type: "MERCH",
        merch_item_id: buying.id,
        quantity: 1,
        delivery_city: city.trim(),
        payment_method: method,
        sales_channel: CHANNEL,
      });
      Alert.alert("¡Pedido confirmado!", `${buying.name}\nRecibo ${result.receipt_folio} · Entrega en ${city.trim()}.\n\nPago de prueba: no se hizo ningún cargo real.`);
      setBuying(null);
      await reload();
    } catch (e) {
      Alert.alert("No se pudo completar la compra", e instanceof ApiError ? e.message : "Inténtalo de nuevo.");
    } finally {
      setPaying(false);
    }
  };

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
          <Text style={[ui.muted, { color: colors.danger }]}>Advertencia de contenido: obra para mayores de 16 años.</Text>
        ) : null}
        {work.hiatus_active ? <Text style={ui.muted}>En pausa programada: {work.hiatus_return_note ?? "pronto regresa"}.</Text> : null}
        {resumeChapter ? (
          <TouchableOpacity style={ui.btnAccent} onPress={() => openChapter(resumeChapter)}>
            <Text style={ui.btnAccentText}>Continuar cap. {resumeChapter.chapter_number}</Text>
          </TouchableOpacity>
        ) : chapters[0] ? (
          <TouchableOpacity style={ui.btnAccent} onPress={() => onChapterPress(chapters[0])}>
            <Text style={ui.btnAccentText}>Leer el capítulo 1</Text>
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
          <Text style={ui.kicker}>PREVENTA DEL TOMO FÍSICO</Text>
          <Text style={ui.h2}>{presale.edition_title}</Text>
          {ESCROW_STATE[presale.escrow_status] ? (
            <View style={ui.row}>
              <Text style={ui[ESCROW_STATE[presale.escrow_status].style]}>{ESCROW_STATE[presale.escrow_status].label}</Text>
              <Text style={ui.muted}>{ESCROW_STATE[presale.escrow_status].text}</Text>
            </View>
          ) : null}
          <View style={[ui.track, { height: 10 }]}>
            <View style={[ui.trackFill, { height: 10, width: `${presalePct}%` }]} />
          </View>
          <Text style={ui.muted}>
            {presale.reserved_copies} / {presale.goal_copies} copias reservadas · ${presale.unit_price_usd.toFixed(2)} cada una. Si no
            llega a la meta, se devuelve el 100 % del dinero.
          </Text>
          {presale.escrow_status === "COLLECTING_IN_ESCROW" ? (
            <TouchableOpacity style={ui.btnPrimary} onPress={() => router.push("/wallet")}>
              <Text style={ui.btnPrimaryText}>Reservar mi copia</Text>
            </TouchableOpacity>
          ) : null}
        </View>
      ) : null}

      {merch.length ? (
        <View style={ui.card}>
          <Text style={ui.h2}>Tienda oficial</Text>
          <Text style={ui.muted}>Cada compra le deja regalías al autor.</Text>
          {merch.map((item) => (
            <View key={item.id} style={{ gap: 8 }}>
              <View style={ui.listRow}>
                <View style={{ flex: 1 }}>
                  <Text style={ui.body}>{item.name}</Text>
                  <Text style={ui.muted}>
                    {MERCH_TYPE[item.item_type] ?? item.item_type} · ${item.price_usd.toFixed(2)} ·{" "}
                    {item.stock_available > 0 ? `quedan ${item.stock_available}` : "agotado"}
                  </Text>
                </View>
                <TouchableOpacity
                  style={[ui.btnSecondary, { marginTop: 0, paddingHorizontal: 16 }, item.stock_available <= 0 && ui.btnDisabled]}
                  disabled={item.stock_available <= 0}
                  onPress={() => setBuying(buying?.id === item.id ? null : item)}
                >
                  <Text style={ui.btnSecondaryText}>{buying?.id === item.id ? "Cerrar" : "Comprar"}</Text>
                </TouchableOpacity>
              </View>
              {buying?.id === item.id ? (
                <View style={{ gap: 8 }}>
                  <Text style={ui.label}>Ciudad de entrega</Text>
                  <TextInput
                    style={ui.input}
                    value={city}
                    onChangeText={setCity}
                    placeholder="Ej. Tegucigalpa"
                    placeholderTextColor={colors.textMuted}
                  />
                  <View style={ui.row}>
                    {(
                      [
                        ["CARD_HN", "Tarjeta"],
                        ["TIGO_KASH_HN", "Tigo Money"],
                      ] as [PaymentMethod, string][]
                    ).map(([value, label]) => (
                      <TouchableOpacity key={value} style={[ui.chip, method === value && ui.chipActive]} onPress={() => setMethod(value)}>
                        <Text style={[ui.chipText, method === value && ui.chipTextActive]}>{label}</Text>
                      </TouchableOpacity>
                    ))}
                  </View>
                  <TouchableOpacity style={[ui.btnPrimary, paying && ui.btnDisabled]} disabled={paying} onPress={() => void buyMerch()}>
                    <Text style={ui.btnPrimaryText}>{paying ? "Procesando…" : `Pagar $${item.price_usd.toFixed(2)}`}</Text>
                  </TouchableOpacity>
                  <Text style={ui.muted}>Pago de prueba: no se hace ningún cargo real.</Text>
                </View>
              ) : null}
            </View>
          ))}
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
                    ? "DESBLOQUEADO"
                    : `${chapter.token_cost} TOKENS`}
            </Text>
          </TouchableOpacity>
        ))}
      </View>
    </ScrollView>
  );
}
