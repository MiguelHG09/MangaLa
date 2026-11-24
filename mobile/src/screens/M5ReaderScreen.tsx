/**
 * M5A / M5B · Lector inmersivo — HU-20, HU-22, HU-30.
 * FASE 1 (pendiente): cargar el capítulo real con getChapter(workId, chapterId), mostrar las páginas
 * WebP (mediaUrl) o el texto de la novela, y enviar la telemetría Proof-of-Read REAL
 * (sendReadingTelemetry) según el recorrido y el tiempo de lectura medidos.
 * Por ahora conserva el contenido de demostración del prototipo y NO envía telemetría falsa.
 */
import { router, useLocalSearchParams } from "expo-router";
import React, { useState } from "react";
import { ScrollView, Text, TouchableOpacity, View } from "react-native";
import { readerThemes, type ReaderThemeName } from "../theme/palettes";
import { ui } from "../theme/styles";

export default function M5ReaderScreen() {
  const { workId, chapterId } = useLocalSearchParams<{ workId: string; chapterId: string }>();
  const [mode, setMode] = useState<"MANGA" | "NOVEL">("MANGA");
  const [theme, setTheme] = useState<ReaderThemeName>("OLED");
  const [showGlossary, setShowGlossary] = useState(false);

  return (
    <ScrollView style={[ui.screen, { backgroundColor: readerThemes[theme].bg }]} contentContainerStyle={ui.content}>
      <View style={ui.card}>
        <Text style={ui.kicker}>M5A · LECTOR INMERSIVO · PROOF-OF-READ</Text>
        <View style={ui.row}>
          {(["MANGA", "NOVEL"] as const).map((option) => (
            <TouchableOpacity key={option} style={[ui.chip, mode === option && ui.chipActive]} onPress={() => setMode(option)}>
              <Text style={[ui.chipText, mode === option && ui.chipTextActive]}>
                {option === "MANGA" ? "Modo manga WebP" : "Modo novela ligera"}
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        {mode === "NOVEL" ? (
          <View style={ui.row}>
            {(Object.keys(readerThemes) as ReaderThemeName[]).map((option) => (
              <TouchableOpacity key={option} style={[ui.chip, theme === option && ui.chipActive]} onPress={() => setTheme(option)}>
                <Text style={[ui.chipText, theme === option && ui.chipTextActive]}>Tema {option}</Text>
              </TouchableOpacity>
            ))}
          </View>
        ) : null}

        <Text style={[ui.body, { color: readerThemes[theme].text, fontSize: 17 }]}>
          Las antorchas de copal iluminaron el Altar Q de Copán cuando Balam, el último Nahual, abrió sus pupilas de jade
          frente al eclipse…
        </Text>

        <TouchableOpacity style={ui.btnSecondary} onPress={() => setShowGlossary(!showGlossary)}>
          <Text style={ui.btnSecondaryText}>
            {showGlossary ? "Ocultar glosario" : "Tocar término: ¿Qué es el Altar Q? (glosario sin spoilers)"}
          </Text>
        </TouchableOpacity>

        {showGlossary ? (
          <View style={ui.cardAccent}>
            <Text style={ui.kicker}>GLOSARIO OFICIAL</Text>
            <Text style={ui.body}>
              Altar Q: monumento cuadrado en Copán que retrata a los 16 gobernantes de la dinastía de Yax Kuk Mo.
            </Text>
          </View>
        ) : null}

        <TouchableOpacity
          style={ui.btnPrimary}
          onPress={() => router.push({ pathname: "/vote", params: { workId, chapterId } })}
        >
          <Text style={ui.btnPrimaryText}>Terminar capítulo · Votar en el torneo (M6) →</Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}
