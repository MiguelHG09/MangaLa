/**
 * M5B · HU-06.2: texto de la novela ligera con su formato (subtítulos, negritas, cursivas, citas y separadores),
 * ilustraciones intercaladas que se abren a pantalla completa con un toque, y términos del glosario subrayados que
 * abren su ficha (DoD-2).
 */
import React, { useEffect, useState } from "react";
import { Image, Platform, Text, TouchableOpacity, View } from "react-native";
import { mediaUrl } from "../api/client";
import type { GlossaryTerm } from "../api/types";
import { fonts } from "../theme/fonts";

type Block =
  | { kind: "text"; text: string }
  | { kind: "heading"; text: string }
  | { kind: "quote"; text: string }
  | { kind: "rule" }
  | { kind: "image"; url: string; alt: string };

const IMAGE = /^!\[([^\]]*)\]\(([^)\s]+)\)$/;

/** Divide el Markdown del capítulo en bloques (el editor W5B guarda Markdown sanitizado). */
export function novelBlocks(markdown: string): Block[] {
  const blocks: Block[] = [];
  for (const raw of markdown.split(/\n\s*\n/)) {
    const p = raw.trim();
    if (!p) continue;
    const image = p.match(IMAGE);
    if (image) blocks.push({ kind: "image", alt: image[1], url: image[2] });
    else if (/^(-{3,}|\*{3,}|_{3,})$/.test(p)) blocks.push({ kind: "rule" });
    else if (/^#{1,6}\s/.test(p)) blocks.push({ kind: "heading", text: p.replace(/^#+\s*/, "") });
    else if (p.startsWith(">")) blocks.push({ kind: "quote", text: p.replace(/^>\s?/gm, "") });
    else blocks.push({ kind: "text", text: p.replace(/\n/g, " ") });
  }
  return blocks;
}

const isWordChar = (c: string | undefined) => !!c && /[0-9A-Za-zÀ-ÖØ-öø-ÿ]/.test(c);

/** Marca la primera aparición de cada término del glosario en el capítulo (used guarda los ya marcados). */
function linkTerms(text: string, terms: GlossaryTerm[], used: Set<number>): { text: string; term?: GlossaryTerm }[] {
  const lower = text.toLowerCase();
  const hits: { start: number; end: number; term: GlossaryTerm }[] = [];
  for (const term of [...terms].sort((a, b) => b.term.length - a.term.length)) {
    if (used.has(term.id)) continue;
    const needle = term.term.toLowerCase();
    let from = 0;
    while (needle && from < lower.length) {
      const at = lower.indexOf(needle, from);
      if (at < 0) break;
      const end = at + needle.length;
      const free = !hits.some((h) => at < h.end && end > h.start);
      if (free && !isWordChar(text[at - 1]) && !isWordChar(text[end])) {
        hits.push({ start: at, end, term });
        used.add(term.id);
        break;
      }
      from = at + 1;
    }
  }
  hits.sort((a, b) => a.start - b.start);
  const out: { text: string; term?: GlossaryTerm }[] = [];
  let pos = 0;
  for (const h of hits) {
    if (h.start > pos) out.push({ text: text.slice(pos, h.start) });
    out.push({ text: text.slice(h.start, h.end), term: h.term });
    pos = h.end;
  }
  if (pos < text.length) out.push({ text: text.slice(pos) });
  return out;
}

function NovelImage({ url, alt, onOpen }: { url: string; alt: string; onOpen: (uri: string, aspect: number, alt: string) => void }) {
  const [aspect, setAspect] = useState(1.5);
  const uri = mediaUrl(url) ?? url;
  useEffect(() => {
    Image.getSize(uri, (w, h) => w && h && setAspect(w / h), () => undefined);
  }, [uri]);
  return (
    <TouchableOpacity onPress={() => onOpen(uri, aspect, alt)} accessibilityLabel={alt || "Ilustración"} accessibilityHint="Abre la ilustración a pantalla completa">
      {/* En el texto, las ilustraciones muy verticales se recortan un poco; a pantalla completa se ven enteras. */}
      <Image source={{ uri }} style={{ width: "100%", aspectRatio: Math.max(aspect, 0.8), borderRadius: 12 }} resizeMode="cover" />
      {alt ? <Text style={{ fontFamily: fonts.body, fontSize: 12, marginTop: 4, opacity: 0.75, textAlign: "center" }}>{alt}</Text> : null}
    </TouchableOpacity>
  );
}

export function NovelText({
  markdown,
  terms,
  color,
  linkColor,
  fontSize,
  lineHeight,
  serif,
  onTerm,
  onImage,
}: {
  markdown: string;
  terms: GlossaryTerm[];
  color: string;
  linkColor: string;
  fontSize: number;
  lineHeight: number;
  serif: boolean;
  onTerm: (term: GlossaryTerm) => void;
  onImage: (uri: string, aspect: number, alt: string) => void;
}) {
  const family = serif ? (Platform.OS === "ios" ? "Georgia" : "serif") : fonts.body;
  const base = { color, fontSize, lineHeight: Math.round(fontSize * lineHeight), fontFamily: family };
  const used = new Set<number>(); // cada término se subraya una sola vez, en su primera aparición

  /** Negritas y cursivas del Markdown; dentro del texto normal, los términos del glosario. */
  const inline = (text: string, key: string) =>
    text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).map((part, i) => {
      if (/^\*\*[^*]+\*\*$/.test(part)) {
        return (
          <Text key={`${key}-${i}`} style={{ fontFamily: serif ? family : fonts.bodyBold, fontWeight: serif ? "700" : undefined }}>
            {part.slice(2, -2)}
          </Text>
        );
      }
      if (/^\*[^*]+\*$/.test(part)) {
        return (
          <Text key={`${key}-${i}`} style={{ fontStyle: "italic" }}>
            {part.slice(1, -1)}
          </Text>
        );
      }
      return linkTerms(part, terms, used).map((seg, j) =>
        seg.term ? (
          <Text
            key={`${key}-${i}-${j}`}
            onPress={() => onTerm(seg.term!)}
            suppressHighlighting={false}
            style={{ color: linkColor, textDecorationLine: "underline", textDecorationStyle: "dotted" }}
            accessibilityRole="button"
            accessibilityHint="Abre la ficha del glosario"
          >
            {seg.text}
          </Text>
        ) : (
          seg.text
        ),
      );
    });

  return (
    <View style={{ gap: 14, paddingHorizontal: 4 }}>
      {novelBlocks(markdown).map((block, i) => {
        switch (block.kind) {
          case "image":
            return <NovelImage key={i} url={block.url} alt={block.alt} onOpen={onImage} />;
          case "rule":
            return (
              <Text key={i} style={[base, { textAlign: "center", opacity: 0.6, letterSpacing: 6 }]}>
                * * *
              </Text>
            );
          case "heading":
            return (
              <Text key={i} style={[base, { fontFamily: fonts.display, fontSize: fontSize + 3, letterSpacing: -0.3 }]}>
                {block.text}
              </Text>
            );
          case "quote":
            return (
              <View key={i} style={{ borderLeftWidth: 3, borderLeftColor: linkColor, paddingLeft: 12 }}>
                <Text style={[base, { fontStyle: "italic" }]}>{inline(block.text, `q${i}`)}</Text>
              </View>
            );
          default:
            return (
              <Text key={i} style={base}>
                {inline(block.text, `p${i}`)}
              </Text>
            );
        }
      })}
    </View>
  );
}
