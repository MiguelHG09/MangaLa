/**
 * M9 · Perfil público del Mangala — HU-02.2 (matriz MoSCoW) · HU-32 (tablero del equipo).
 * Datos reales de GET /api/public/mangalas/{id}: pseudónimo, rol, si busca dupla, biografía, redes, cifras que el
 * autor no puede editar (lecturas verificadas, calificación de los lectores, torneos ganados), sus obras publicadas
 * y la tienda de sus obras. Nunca muestra teléfono, banco ni saldos. Se abre desde la ficha de una obra (M4).
 */
import Ionicons from "@expo/vector-icons/Ionicons";
import { router, useLocalSearchParams } from "expo-router";
import React from "react";
import { Image, Linking, ScrollView, Text, TouchableOpacity, View } from "react-native";
import { getMangalaProfile, mediaUrl } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { fonts } from "../theme/fonts";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";
import { FORMAT_LABEL } from "./M2HomeScreen";

const ROLE_LABEL: Record<string, string> = { INTEGRAL: "Autor integral", ILUSTRADOR: "Ilustrador", ESCRITOR: "Escritor" };
const COLLAB_LABEL: Record<string, string> = { ABIERTO_GUIONISTA: "Busca guionista", ABIERTO_ILUSTRADOR: "Busca ilustrador" };
const MERCH_TYPE: Record<string, string> = { APPAREL: "Ropa", POSTER: "Póster", COLLECTIBLE: "Coleccionable", DIGITAL_VOLUME: "Tomo digital" };
const SOCIAL: Record<string, { label: string; icon: React.ComponentProps<typeof Ionicons>["name"]; url: (handle: string) => string }> = {
  instagram: { label: "Instagram", icon: "logo-instagram", url: (h) => `https://instagram.com/${h}` },
  tiktok: { label: "TikTok", icon: "logo-tiktok", url: (h) => `https://www.tiktok.com/@${h}` },
  x: { label: "X", icon: "logo-twitter", url: (h) => `https://x.com/${h}` },
  facebook: { label: "Facebook", icon: "logo-facebook", url: (h) => `https://facebook.com/${h}` },
  youtube: { label: "YouTube", icon: "logo-youtube", url: (h) => `https://youtube.com/@${h}` },
  web: { label: "Sitio web", icon: "globe-outline", url: (h) => `https://${h}` },
};

/** Solo abre direcciones web (https/http): un @usuario se convierte en el enlace de la red. */
function socialUrl(key: string, value: string): string | null {
  const v = value.trim();
  if (/^https?:\/\//i.test(v)) return v;
  if (/^[a-z]+:/i.test(v)) return null;
  const handle = v.replace(/^@/, "").replace(/^\/+/, "");
  return handle ? (SOCIAL[key]?.url(handle) ?? null) : null;
}

export default function M9AuthorProfileScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { data, error, loading, reload } = useAsync(() => getMangalaProfile(Number(id)), [id]);

  if (loading && !data) return <LoadingView message="Abriendo el perfil…" />;
  if (error || !data) return <ErrorView message={error ?? "No encontramos a este autor."} onRetry={reload} />;

  const { profile, stats, works, merch } = data;
  const verified = profile.verification_status === "VERIFIED";
  const initials = (profile.display_name || profile.pen_name).replace(/^@/, "").slice(0, 2).toUpperCase();
  const links = Object.entries(profile.social_links)
    .map(([key, value]) => ({ key, value, url: socialUrl(key, value) }))
    .filter((l) => l.url && SOCIAL[l.key]);

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={[ui.cardAccent, { padding: 0, overflow: "hidden" }]}>
        {profile.banner_url ? (
          <Image source={{ uri: mediaUrl(profile.banner_url) }} style={{ width: "100%", height: 120 }} resizeMode="cover" />
        ) : null}
        <View style={{ padding: 16, gap: 8 }}>
          {profile.avatar_url ? (
            <Image source={{ uri: mediaUrl(profile.avatar_url) }} style={{ width: 76, height: 76, borderRadius: 38, borderWidth: 3, borderColor: colors.surface }} />
          ) : (
            <View style={{ width: 76, height: 76, borderRadius: 38, borderWidth: 3, borderColor: colors.surface, backgroundColor: colors.text, alignItems: "center", justifyContent: "center" }}>
              <Text style={{ color: colors.surface, fontFamily: fonts.display, fontSize: 26 }}>{initials}</Text>
            </View>
          )}
          <Text style={ui.kicker}>PERFIL PÚBLICO DEL MANGALA</Text>
          <Text style={ui.h1}>
            {profile.pen_name} <Text style={ui.muted}>[{profile.country_code}]</Text>
          </Text>
          <Text style={ui.muted}>
            {profile.display_name} · {ROLE_LABEL[profile.creator_role] ?? profile.creator_role} · en MangaLa desde {profile.member_since.slice(0, 4)}
          </Text>
          <View style={ui.row}>
            {verified ? <Text style={ui.badgeSuccess}>Mangala verificado</Text> : null}
            {COLLAB_LABEL[profile.collab_status] ? <Text style={ui.badgeAccent}>{COLLAB_LABEL[profile.collab_status]}</Text> : null}
          </View>
          {profile.bio ? <Text style={ui.body}>{profile.bio}</Text> : null}
          {links.length ? (
            <View style={ui.row}>
              {links.map((l) => (
                <TouchableOpacity key={l.key} style={[ui.chip, { flexDirection: "row", alignItems: "center", gap: 6 }]} onPress={() => void Linking.openURL(l.url!)}>
                  <Ionicons name={SOCIAL[l.key].icon} size={15} color={colors.text} />
                  <Text style={ui.chipText}>{SOCIAL[l.key].label}</Text>
                </TouchableOpacity>
              ))}
            </View>
          ) : null}
        </View>
      </View>

      <View style={{ flexDirection: "row", gap: 10 }}>
        {[
          { value: stats.verified_reads.toLocaleString("es-HN"), label: "lecturas verificadas" },
          { value: stats.rating_average !== null ? `${stats.rating_average.toFixed(1)} ★` : "—", label: `${stats.rating_count} ${stats.rating_count === 1 ? "reseña" : "reseñas"}` },
          { value: String(stats.tournament_wins), label: stats.tournament_wins === 1 ? "torneo ganado" : "torneos ganados" },
        ].map((s) => (
          <View key={s.label} style={[ui.card, { flex: 1, padding: 12, gap: 2, alignItems: "center" }]}>
            <Text style={[ui.h2, { textAlign: "center" }]}>{s.value}</Text>
            <Text style={[ui.muted, { textAlign: "center", fontSize: 12 }]}>{s.label}</Text>
          </View>
        ))}
      </View>
      <Text style={[ui.muted, { fontSize: 12 }]}>Estas cifras las calcula MangaLa con la lectura real; el autor no puede cambiarlas.</Text>

      <Text style={ui.sectionTitle}>
        {stats.published_works === 1 ? "Su obra" : `Sus obras (${stats.published_works})`}
      </Text>
      {works.length === 0 ? <Text style={ui.muted}>Todavía no tiene obras publicadas.</Text> : null}
      {works.map((work) => (
        <TouchableOpacity key={work.id} style={[ui.card, { flexDirection: "row", gap: 12, alignItems: "center" }]} onPress={() => router.push(`/work/${work.id}`)}>
          {work.cover_url ? <Image source={{ uri: mediaUrl(work.cover_url) }} style={[ui.cover, { width: 64 }]} /> : null}
          <View style={{ flex: 1, gap: 4 }}>
            <View style={ui.row}>
              <Text style={ui.badgePrimary}>{FORMAT_LABEL[work.format] ?? work.format}</Text>
              {work.is_tournament_winner ? <Text style={ui.badgeAccent}>Ganadora del torneo</Text> : null}
            </View>
            <Text style={ui.h2}>{work.title}</Text>
            <Text style={ui.muted}>
              {work.verified_readers_count} lecturas verificadas
              {work.rating_average !== null ? ` · ${work.rating_average.toFixed(1)} ★` : ""}
            </Text>
          </View>
          <Ionicons name="chevron-forward" size={20} color={colors.textMuted} />
        </TouchableOpacity>
      ))}

      {merch.length ? (
        <>
          <Text style={ui.sectionTitle}>Tienda oficial</Text>
          <Text style={ui.muted}>Cada compra le deja regalías al autor. Se compra desde la ficha de la obra.</Text>
          {merch.map((item) => (
            <View key={item.id} style={[ui.card, { flexDirection: "row", alignItems: "center", gap: 12 }]}>
              <View style={{ flex: 1, gap: 2 }}>
                <Text style={ui.body}>{item.name}</Text>
                <Text style={ui.muted}>
                  {MERCH_TYPE[item.item_type] ?? item.item_type} · ${item.price_usd.toFixed(2)}
                  {item.work_title ? ` · ${item.work_title}` : ""}
                </Text>
              </View>
              <TouchableOpacity style={ui.btnSecondary} onPress={() => router.push(`/work/${item.work_id}`)}>
                <Text style={ui.btnSecondaryText}>Ver</Text>
              </TouchableOpacity>
            </View>
          ))}
        </>
      ) : null}
    </ScrollView>
  );
}
