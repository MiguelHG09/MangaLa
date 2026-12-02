/**
 * M5A · HU-20: comentarios de una página (o de la novela) en una hoja que sube desde abajo.
 * Los comentarios con spoiler se ven borrosos hasta que el lector toca "Leer"; el propio se puede borrar y
 * los de otros se pueden reportar (SA2 decide si se ocultan).
 */
import { BrandSwitch } from "./BrandSwitch";
import React, { useState } from "react";
import { Alert, KeyboardAvoidingView, Modal, Platform, ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";
import { ApiError, deletePageComment, postPageComment, reportContent } from "../api/client";
import type { PageComment, ReportReason } from "../api/types";
import { fonts } from "../theme/fonts";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

const MAX_COMMENT = 500;
const REASONS: [ReportReason, string][] = [
  ["SPOILER_SIN_MARCAR", "Spoiler sin marcar"],
  ["ACOSO", "Acoso u ofensas"],
  ["CONTENIDO_PROHIBIDO", "Contenido prohibido"],
];

export function PageCommentsSheet({
  visible,
  workId,
  chapterId,
  pageNumber,
  title,
  comments,
  onClose,
  onChanged,
}: {
  visible: boolean;
  workId: number;
  chapterId: number;
  pageNumber: number;
  title: string;
  comments: PageComment[];
  onClose: () => void;
  onChanged: () => void;
}) {
  const [text, setText] = useState("");
  const [spoiler, setSpoiler] = useState(false);
  const [sending, setSending] = useState(false);
  const [revealed, setRevealed] = useState<Set<number>>(new Set());

  const send = async () => {
    if (!text.trim() || sending) return;
    setSending(true);
    try {
      await postPageComment(workId, chapterId, { page_number: pageNumber, text: text.trim(), has_spoilers: spoiler });
      setText("");
      setSpoiler(false);
      onChanged();
    } catch (e) {
      Alert.alert("No se pudo comentar", e instanceof ApiError ? e.message : "Inténtalo de nuevo.");
    } finally {
      setSending(false);
    }
  };

  const remove = (comment: PageComment) =>
    Alert.alert("Borrar comentario", "¿Seguro que quieres borrarlo?", [
      { text: "Cancelar", style: "cancel" },
      {
        text: "Borrar",
        style: "destructive",
        onPress: async () => {
          try {
            await deletePageComment(workId, chapterId, comment.id);
            onChanged();
          } catch (e) {
            Alert.alert("No se pudo borrar", e instanceof ApiError ? e.message : "Inténtalo de nuevo.");
          }
        },
      },
    ]);

  const report = (comment: PageComment) =>
    Alert.alert("Reportar comentario", "¿Qué pasa con este comentario?", [
      ...REASONS.map(([reason, label]) => ({
        text: label,
        onPress: async () => {
          try {
            const res = await reportContent({ target_type: "PAGE_COMMENT", target_id: comment.id, reason });
            Alert.alert("Gracias", res.message);
          } catch (e) {
            Alert.alert("No se pudo reportar", e instanceof ApiError ? e.message : "Inténtalo de nuevo.");
          }
        },
      })),
      { text: "Cancelar", style: "cancel" as const },
    ]);

  return (
    <Modal visible={visible} animationType="slide" transparent onRequestClose={onClose}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={{ flex: 1, justifyContent: "flex-end", backgroundColor: "rgba(20, 13, 10, 0.45)" }}>
        <View style={{ backgroundColor: colors.background, borderTopLeftRadius: 20, borderTopRightRadius: 20, maxHeight: "80%", padding: 16, gap: 10 }}>
          <View style={ui.sectionHeader}>
            <Text style={ui.h2}>{title}</Text>
            <TouchableOpacity onPress={onClose} hitSlop={10}>
              <Text style={ui.link}>Cerrar</Text>
            </TouchableOpacity>
          </View>
          <ScrollView contentContainerStyle={{ gap: 10 }}>
            {comments.length === 0 ? <Text style={ui.muted}>Nadie ha comentado aquí todavía. ¡Sé la primera persona!</Text> : null}
            {comments.map((comment) => {
              const hidden = comment.has_spoilers && !revealed.has(comment.id) && !comment.is_mine;
              return (
                <View key={comment.id} style={[ui.card, { padding: 12, gap: 6 }]}>
                  <Text style={[ui.muted, { fontFamily: fonts.bodyBold }]}>
                    @{comment.author.username ?? "lector"}
                    {comment.has_spoilers ? " · spoiler" : ""}
                  </Text>
                  {hidden ? (
                    <TouchableOpacity onPress={() => setRevealed(new Set([...revealed, comment.id]))}>
                      <Text style={[ui.body, { color: colors.textMuted }]}>Este comentario tiene spoilers. Toca para leerlo.</Text>
                    </TouchableOpacity>
                  ) : (
                    <Text style={ui.body}>{comment.text}</Text>
                  )}
                  <View style={{ flexDirection: "row", gap: 16 }}>
                    {comment.can_delete ? (
                      <TouchableOpacity onPress={() => remove(comment)}>
                        <Text style={[ui.link, { color: colors.danger }]}>Borrar</Text>
                      </TouchableOpacity>
                    ) : null}
                    {!comment.is_mine ? (
                      <TouchableOpacity onPress={() => report(comment)}>
                        <Text style={ui.link}>Reportar</Text>
                      </TouchableOpacity>
                    ) : null}
                  </View>
                </View>
              );
            })}
          </ScrollView>
          <TextInput
            style={[ui.input, { minHeight: 64, textAlignVertical: "top" }]}
            value={text}
            onChangeText={(value) => setText(value.slice(0, MAX_COMMENT))}
            placeholder="Escribe tu comentario"
            placeholderTextColor={colors.textMuted}
            multiline
          />
          <View style={[ui.sectionHeader, { marginVertical: 0 }]}>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              <BrandSwitch value={spoiler} onValueChange={setSpoiler} />
              <Text style={ui.muted}>Tiene spoiler</Text>
            </View>
            <Text style={ui.muted}>
              {text.length}/{MAX_COMMENT}
            </Text>
          </View>
          <TouchableOpacity style={[ui.btnPrimary, (!text.trim() || sending) && ui.btnDisabled]} disabled={!text.trim() || sending} onPress={() => void send()}>
            <Text style={ui.btnPrimaryText}>{sending ? "Publicando…" : "Publicar comentario"}</Text>
          </TouchableOpacity>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}
