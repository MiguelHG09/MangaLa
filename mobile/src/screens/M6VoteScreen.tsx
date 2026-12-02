/**
 * M6 · Voto verificado — HU-23 (+ reseña con marca de spoiler, HU-28).
 * Llega desde el lector ("Terminar capítulo · Votar") con la obra y el capítulo. El servidor decide:
 * exige haber leído el capítulo (75 % y 45 s), un voto por capítulo y por obra en el torneo, el cupo del mes
 * y 1 voto por obra al mes desde este teléfono (castVerifiedVote manda la huella del dispositivo).
 * Si el voto queda en revisión antifraude (status "vote_quarantined"), se muestra el aviso del servidor.
 */
import Ionicons from "@expo/vector-icons/Ionicons";
import { router, useLocalSearchParams } from "expo-router";
import { BrandSwitch } from "../components/BrandSwitch";
import React, { useState } from "react";
import { Image, ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";
import { ApiError, castVerifiedVote, getTournament, getWork, mediaUrl } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { useSession } from "../session/SessionProvider";
import { fonts } from "../theme/fonts";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

const TIPS = [0, 5, 10, 20];
const MAX_REVIEW = 2000;

type VoteResult = Awaited<ReturnType<typeof castVerifiedVote>>;

/** Mensajes del servidor en palabras del lector (sin tecnicismos). */
function friendly(e: unknown): string {
  if (!(e instanceof ApiError)) return "No se pudo registrar tu voto. Revisa tu conexión e inténtalo de nuevo.";
  if (e.status === 403 && /Proof-of-Read|lectura/i.test(e.message)) {
    return "Para votar, primero lee al menos el 75 % del capítulo durante 45 segundos.";
  }
  return e.message;
}

export default function M6VoteScreen() {
  const { workId, chapterId } = useLocalSearchParams<{ workId?: string; chapterId?: string }>();
  const { tokenBalance, setTokenBalance, refreshUser } = useSession();
  const { data, error, loading, reload } = useAsync(async () => (workId ? getWork(Number(workId)) : null), [workId]);
  const [stars, setStars] = useState(5);
  const [review, setReview] = useState("");
  const [spoilers, setSpoilers] = useState(false);
  const [tip, setTip] = useState(0);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [result, setResult] = useState<VoteResult | null>(null);
  const [remaining, setRemaining] = useState<number | null>(null);

  if (!workId || !chapterId) {
    return (
      <View style={[ui.screen, ui.center]}>
        <Text style={[ui.h2, { textAlign: "center" }]}>Para votar, abre una obra del torneo y termina un capítulo.</Text>
        <TouchableOpacity style={ui.btnAccent} onPress={() => router.replace("/tournament")}>
          <Text style={ui.btnAccentText}>Ir al torneo</Text>
        </TouchableOpacity>
      </View>
    );
  }
  if (loading && !data) return <LoadingView message="Preparando tu voto…" />;
  if (error || !data) return <ErrorView message={error ?? "No encontramos la obra."} onRetry={reload} />;

  const chapter = data.chapters.find((c) => c.id === Number(chapterId));

  const submit = async () => {
    setBusy(true);
    setProblem(null);
    try {
      const res = await castVerifiedVote({
        work_id: Number(workId),
        chapter_id: Number(chapterId),
        stars,
        review_text: review.trim(),
        has_spoilers: spoilers && review.trim().length > 0,
        tip_tokens: tip,
      });
      setResult(res);
      setRemaining(res.monthly_votes_remaining);
      setTokenBalance(res.new_token_balance);
      void refreshUser().catch(() => undefined);
      void getTournament().catch(() => undefined);
    } catch (e) {
      setProblem(friendly(e));
    } finally {
      setBusy(false);
    }
  };

  const header = (
    <View style={[ui.card, { flexDirection: "row", gap: 12, alignItems: "center" }]}>
      {data.work.cover_url ? <Image source={{ uri: mediaUrl(data.work.cover_url) }} style={[ui.cover, { width: 60 }]} /> : null}
      <View style={{ flex: 1, gap: 4 }}>
        <Text style={ui.kicker}>VOTO VERIFICADO</Text>
        <Text style={ui.h2}>{data.work.title}</Text>
        <Text style={ui.muted}>{chapter ? `Cap. ${chapter.chapter_number} · ${chapter.title}` : "Capítulo leído"}</Text>
      </View>
    </View>
  );

  if (result) {
    const quarantined = result.status === "vote_quarantined";
    return (
      <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
        {header}
        <View style={ui.cardAccent}>
          <Text style={quarantined ? ui.badgeNeutral : ui.badgeSuccess}>{quarantined ? "En revisión" : "Voto registrado"}</Text>
          <Text style={ui.h1}>{quarantined ? "Tu voto está en revisión" : "¡Gracias por votar!"}</Text>
          <Text style={ui.body}>
            {quarantined
              ? result.detail
              : `Tu voto ya cuenta para ${data.work.title}${tip ? ` y le dejaste ${tip} plumas de propina a su autor` : ""}.`}
          </Text>
          {remaining !== null ? <Text style={ui.muted}>Te quedan {remaining} votos este mes · Saldo: {result.new_token_balance} plumas.</Text> : null}
        </View>
        <TouchableOpacity style={ui.btnAccent} onPress={() => router.replace("/tournament")}>
          <Text style={ui.btnAccentText}>Ver el ranking</Text>
        </TouchableOpacity>
        <TouchableOpacity style={ui.btnSecondary} onPress={() => router.replace(`/work/${workId}`)}>
          <Text style={ui.btnSecondaryText}>Volver a la obra</Text>
        </TouchableOpacity>
      </ScrollView>
    );
  }

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content} keyboardShouldPersistTaps="handled">
      {header}

      <View style={ui.card}>
        <Text style={ui.h2}>¿Qué tal estuvo?</Text>
        <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
          {[1, 2, 3, 4, 5].map((n) => {
            const icon = stars >= n ? "star" : stars >= n - 0.5 ? "star-half" : "star-outline";
            return (
              <TouchableOpacity
                key={n}
                onPress={() => setStars(stars === n ? n - 0.5 : n)}
                accessibilityLabel={`${n} estrellas`}
                hitSlop={6}
              >
                <Ionicons name={icon} size={34} color={colors.accent} />
              </TouchableOpacity>
            );
          })}
          <Text style={[ui.h2, { marginLeft: 8 }]}>{stars.toFixed(1)}</Text>
        </View>
        <Text style={ui.muted}>Toca una estrella; tócala otra vez para media estrella.</Text>
      </View>

      <View style={ui.card}>
        <Text style={ui.h2}>Tu reseña (opcional)</Text>
        <TextInput
          style={[ui.input, { minHeight: 96, textAlignVertical: "top" }]}
          value={review}
          onChangeText={(text) => setReview(text.slice(0, MAX_REVIEW))}
          placeholder="Cuéntale a la comunidad qué te pareció"
          placeholderTextColor={colors.textMuted}
          multiline
        />
        <View style={[ui.listRow, { borderBottomWidth: 0 }]}>
          <View style={{ flex: 1 }}>
            <Text style={ui.body}>Contiene spoilers</Text>
            <Text style={ui.muted}>Se mostrará borrosa hasta que alguien decida leerla.</Text>
          </View>
          <BrandSwitch value={spoilers} onValueChange={setSpoilers} />
        </View>
      </View>

      <View style={ui.card}>
        <Text style={ui.h2}>Propina para el autor</Text>
        <Text style={ui.muted}>El 90 % le llega directo. Tienes {tokenBalance} plumas.</Text>
        <View style={ui.row}>
          {TIPS.map((value) => (
            <TouchableOpacity
              key={value}
              style={[ui.chip, tip === value && ui.chipActive, value > tokenBalance && ui.btnDisabled]}
              disabled={value > tokenBalance}
              onPress={() => setTip(value)}
            >
              <Text style={[ui.chipText, tip === value && ui.chipTextActive]}>{value ? `${value} plumas` : "Sin propina"}</Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>

      {problem ? (
        <View style={[ui.card, { borderColor: colors.danger }]}>
          <Text style={[ui.errorText, { fontFamily: fonts.bodyBold }]}>{problem}</Text>
          {/75 %/.test(problem) ? (
            <TouchableOpacity style={ui.btnSecondary} onPress={() => router.replace(`/reader/${workId}/${chapterId}`)}>
              <Text style={ui.btnSecondaryText}>Volver a leer el capítulo</Text>
            </TouchableOpacity>
          ) : null}
        </View>
      ) : null}

      <TouchableOpacity style={[ui.btnAccent, busy && ui.btnDisabled]} disabled={busy} onPress={() => void submit()}>
        <Text style={ui.btnAccentText}>{busy ? "Enviando…" : tip ? `Votar y dar ${tip} plumas` : "Emitir mi voto"}</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}
