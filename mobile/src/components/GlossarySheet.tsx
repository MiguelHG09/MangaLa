/** HU-06.2 DoD-2: ficha del personaje o término del glosario, en una hoja que sube desde abajo. Sin spoilers. */
import React from "react";
import { Image, Modal, Pressable, Text, TouchableOpacity, View } from "react-native";
import { mediaUrl } from "../api/client";
import type { GlossaryTerm } from "../api/types";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

export function GlossarySheet({ term, onClose }: { term: GlossaryTerm | null; onClose: () => void }) {
  return (
    <Modal visible={term !== null} transparent animationType="slide" onRequestClose={onClose}>
      <Pressable style={{ flex: 1, justifyContent: "flex-end", backgroundColor: "rgba(20, 13, 10, 0.45)" }} onPress={onClose}>
        <Pressable style={{ backgroundColor: colors.background, borderTopLeftRadius: 20, borderTopRightRadius: 20, padding: 20, gap: 10 }}>
          {term ? (
            <>
              <Text style={ui.kicker}>GLOSARIO SIN SPOILERS</Text>
              <View style={{ flexDirection: "row", gap: 14, alignItems: "flex-start" }}>
                {term.image_url ? (
                  <Image source={{ uri: mediaUrl(term.image_url) }} style={{ width: 84, height: 84, borderRadius: 14, backgroundColor: colors.surface }} />
                ) : null}
                <View style={{ flex: 1, gap: 6 }}>
                  <Text style={ui.h1}>{term.term}</Text>
                  <Text style={ui.body}>{term.definition}</Text>
                  <Text style={ui.muted}>Aparece desde el capítulo {term.min_chapter_number}.</Text>
                </View>
              </View>
              <TouchableOpacity style={ui.btnSecondary} onPress={onClose}>
                <Text style={ui.btnSecondaryText}>Seguir leyendo</Text>
              </TouchableOpacity>
            </>
          ) : null}
        </Pressable>
      </Pressable>
    </Modal>
  );
}
