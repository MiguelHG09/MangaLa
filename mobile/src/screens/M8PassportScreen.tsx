/**
 * M8 · Pasaporte lector — HU-31.
 * Cuenta real de la sesión, insignias (p. ej. "Cazatalentos Oficial") y Top 4 favoritas, todo desde
 * GET /api/auth/me. Desliza hacia abajo para recargar.
 * Pendiente (HU-31): elegir el Top 4 desde la ficha de la obra, estanterías e histograma de lectura.
 */
import { router } from "expo-router";
import React, { useCallback, useState } from "react";
import { Alert, RefreshControl, ScrollView, Text, TouchableOpacity, View } from "react-native";
import { getMe } from "../api/client";
import { useAsync } from "../components/useAsync";
import { useSession } from "../session/SessionProvider";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

const ROLE_LABEL: Record<string, string> = { READER: "Lector", MANGALA: "Mangala (creador)", SUPERADMIN: "SuperAdmin" };
const BADGE_LABEL: Record<string, string> = {
  CAZATALENTOS: "CAZATALENTOS",
  JUEZ_VERIFICADO: "JUEZ VERIFICADO",
  MECENAS_FUNDADOR: "MECENAS FUNDADOR",
};

export default function M8PassportScreen() {
  const { user, tokenBalance, signOut, refreshUser } = useSession();
  const { data: me, error, reload } = useAsync(getMe, []);
  const [refreshing, setRefreshing] = useState(false);

  const onRefresh = useCallback(async () => {
    setRefreshing(true);
    await Promise.all([reload(), refreshUser().catch(() => undefined)]);
    setRefreshing(false);
  }, [reload, refreshUser]);

  const confirmSignOut = () =>
    Alert.alert("Cerrar sesión", "¿Quieres salir de tu cuenta en este teléfono?", [
      { text: "Cancelar", style: "cancel" },
      { text: "Cerrar sesión", style: "destructive", onPress: () => void signOut() },
    ]);

  const badges = me?.badges ?? [];
  const top4 = (me?.passport_top_4_works ?? []).filter((item) => item.work);

  return (
    <ScrollView
      style={ui.screen}
      contentContainerStyle={ui.content}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.primaryBright} />}
    >
      <View style={ui.cardAccent}>
        <Text style={ui.kicker}>M8 · PASAPORTE LECTOR</Text>
        <Text style={ui.h1}>
          @{user?.username} [{user?.country_code}]
        </Text>
        <Text style={ui.muted}>
          {user?.full_name} · {ROLE_LABEL[user?.role ?? "READER"]} · {tokenBalance} Tokens
          {user?.has_mangala_pass ? " · MangaLa Pass activo" : ""}
        </Text>
      </View>

      {error && !me ? <Text style={ui.errorText}>{error} Desliza hacia abajo para reintentar.</Text> : null}

      <View style={ui.card}>
        <Text style={ui.h2}>Mis insignias</Text>
        {badges.length === 0 ? (
          <Text style={ui.muted}>
            Aún no tienes insignias. Vota por obras nuevas: si ganan su liga, serás su Cazatalentos.
          </Text>
        ) : (
          badges.map((badge) => (
            <View key={badge.id} style={{ gap: 4, marginTop: 6 }}>
              <Text style={[ui.badgeAccent, { alignSelf: "flex-start" }]}>
                {BADGE_LABEL[badge.badge_code] ?? badge.badge_code}
              </Text>
              <Text style={ui.body}>{badge.badge_title}</Text>
              <Text style={ui.muted}>{badge.badge_description}</Text>
            </View>
          ))
        )}
      </View>

      <View style={ui.card}>
        <Text style={ui.h2}>Mis 4 obras favoritas (Top 4)</Text>
        {top4.length === 0 ? (
          <Text style={ui.muted}>Muy pronto podrás elegirlas desde la ficha de cada obra.</Text>
        ) : (
          top4.map((item) => (
            <TouchableOpacity key={item.rank_slot} style={ui.listRow} onPress={() => router.push(`/work/${item.work!.id}`)}>
              <Text style={[ui.body, { flex: 1 }]}>
                #{item.rank_slot} · {item.work!.title}
              </Text>
              <Text style={ui.link}>Ver →</Text>
            </TouchableOpacity>
          ))
        )}
      </View>

      <TouchableOpacity style={ui.btnPrimary} onPress={() => router.push("/vault")}>
        <Text style={ui.btnPrimaryText}>Abrir bóveda offline y tomos digitales (M11) →</Text>
      </TouchableOpacity>

      <TouchableOpacity style={ui.btnSecondary} onPress={() => router.push("/account-password")}>
        <Text style={ui.btnSecondaryText}>Cambiar contraseña</Text>
      </TouchableOpacity>

      <TouchableOpacity style={ui.btnSecondary} onPress={confirmSignOut}>
        <Text style={ui.btnSecondaryText}>Cerrar sesión</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}
