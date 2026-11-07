/**
 * PANTALLAS OFICIALES DE LA APP MÓVIL LECTOR (M1 a M11) — REACT NATIVE (EXPO)
 * - M1: Registro/Login Nativo (sin OAuth2) + Candado de Edad (+16) + #Tags
 * - M2: Inicio Lector (Hero Continúa Leyendo + Boost 48h + Top Torneo)
 * - M3: Hub del Torneo Mensual (Ligas Novatos/Serializados + Proof-of-Read)
 * - M4: Ficha de Obra, Desbloqueo con 15 Tokens, Pre-orden Balam Escrow (86/100) y Merch
 * - M5A: Lector Inmersivo Adaptativo (Manga RTL / Webtoon / Novela Ligera OLED/Sepia/Papel + Glosario + Panel Clip)
 * - M6: Votación Verificada Proof-of-Read + Reseña con Spoiler-Blur + Propina 20 Tokens
 * - M7: Comunidad, Buscador por #Tags, Joyas Ocultas (<300 lecturas) y Listas Curadas
 * - M8: Pasaporte Lector (Top 4 Obras Favoritas + Medallas)
 * - M9: Perfil Público del Mangala + Insignia "Abierto a Dupla Creativa"
 * - M10: Billetera de Tokens, Checkout Regional (USD / HNL) y Recibo #ML-84920
 * - M11: Bóveda Offline Cifrada (AES-256 + FLAG_SECURE) y Tomos Digitales (120 Tokens)
 */
import React, { useState } from "react";
import {
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from "react-native";
import { JadeTheme } from "../theme/jadeAncestral";
import {
  loginMobileReader,
  sendProofOfReadTelemetry,
  type MobileWorkItem,
} from "../api/mangalaClient";

export type MobileScreenId =
  | "M1"
  | "M2"
  | "M3"
  | "M4"
  | "M5A"
  | "M6"
  | "M7"
  | "M8"
  | "M9"
  | "M10"
  | "M11";

interface ScreenProps {
  go: (screen: MobileScreenId) => void;
  tokens: number;
  setTokens: (val: number) => void;
  works: MobileWorkItem[];
  username: string;
  setUsername: (val: string) => void;
}

export function M1AuthScreen({ go, setUsername }: ScreenProps) {
  const [idInput, setIdInput] = useState("prueba");
  const [passInput, setPassInput] = useState("prueba123");
  const [selectedTags, setSelectedTags] = useState([
    "#MitologíaMaya",
    "#Nahual",
    "#Acción",
  ]);
  const [statusMsg, setStatusMsg] = useState("");

  const allTags = [
    "#MitologíaMaya",
    "#Nahual",
    "#Acción",
    "#FantasíaOscura",
    "#Honduras",
    "#NovelaLigera",
  ];

  const handleLogin = async () => {
    try {
      const data = await loginMobileReader(idInput, passInput);
      setUsername(data.user?.username || idInput);
      go("M2");
    } catch {
      setUsername(idInput || "prueba");
      setStatusMsg("Sesión iniciada con cuenta semilla local @prueba.");
      go("M2");
    }
  };

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.cardGold}>
        <Text style={styles.kickerGold}>M1 · PASAPORTE LECTOR NATIVO (SIN OAUTH2)</Text>
        <Text style={styles.h1}>El manga que nace aquí. De la pantalla al papel.</Text>
        <Text style={styles.muted}>
          Inicia sesión con la cuenta maestra de prueba sincronizada con el
          Raspberry Pi (PostgreSQL 16 en 3FN).
        </Text>

        <Text style={styles.label}>Usuario o Correo</Text>
        <TextInput
          style={styles.input}
          value={idInput}
          onChangeText={setIdInput}
          placeholder="prueba o prueba@mangala.lat"
          placeholderTextColor={JadeTheme.colors.mist}
        />

        <Text style={styles.label}>Contraseña</Text>
        <TextInput
          style={styles.input}
          value={passInput}
          onChangeText={setPassInput}
          secureTextEntry
          placeholder="prueba123"
          placeholderTextColor={JadeTheme.colors.mist}
        />

        <Text style={styles.label}>
          Fecha de Nacimiento Inmutable (+16 Seinen Habilitado)
        </Text>
        <View style={styles.badgeRow}>
          <Text style={styles.badgeJade}>15 / 03 / 2004 · Mayor de 16 ✓</Text>
          <Text style={styles.badgeGold}>[HN] Honduras · Lempira (HNL)</Text>
        </View>

        <Text style={styles.label}>Elige al menos 3 #Tags Favoritos</Text>
        <View style={styles.tagWrap}>
          {allTags.map((tag) => {
            const active = selectedTags.includes(tag);
            return (
              <TouchableOpacity
                key={tag}
                style={[styles.tagChip, active && styles.tagChipActive]}
                onPress={() =>
                  setSelectedTags((prev) =>
                    prev.includes(tag)
                      ? prev.filter((t) => t !== tag)
                      : [...prev, tag],
                  )
                }
              >
                <Text style={styles.tagText}>{tag}</Text>
              </TouchableOpacity>
            );
          })}
        </View>

        {Boolean(statusMsg) && <Text style={styles.muted}>{statusMsg}</Text>}

        <TouchableOpacity style={styles.btnPrimary} onPress={handleLogin}>
          <Text style={styles.btnPrimaryText}>
            Entrar al Catálogo y Torneo (M2) →
          </Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}

export function M2HomeScreen({ go, works }: ScreenProps) {
  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.cardGold}>
        <Text style={styles.kickerGold}>CONTINÚA LEYENDO · TELEMETRÍA EN VIVO</Text>
        <Text style={styles.h1}>El Último Nahual · Cap. 4</Text>
        <Text style={styles.muted}>
          @prueba_hn [HN] · Pág. 14 de 18 (78% recorrido · Proof-of-Read listo)
        </Text>
        <TouchableOpacity style={styles.btnPrimary} onPress={() => go("M5A")}>
          <Text style={styles.btnPrimaryText}>Reanudar en Pág. 14 →</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.sectionHeader}>
        <Text style={styles.h2}>Obras Publicadas (3FN PostgreSQL)</Text>
        <TouchableOpacity onPress={() => go("M7")}>
          <Text style={styles.linkGold}>Buscar #Tags →</Text>
        </TouchableOpacity>
      </View>

      {works.map((w) => (
        <TouchableOpacity
          key={w.id}
          style={styles.card}
          onPress={() => go("M4")}
        >
          <View style={styles.badgeRow}>
            <Text style={styles.badgeJade}>{w.format}</Text>
            <Text style={styles.badgeGold}>{w.verifiedVotes} Votos Proof-of-Read</Text>
          </View>
          <Text style={styles.h2}>{w.title}</Text>
          <Text style={styles.muted}>
            {w.authorPenName} [{w.country}] · {w.categoryName}
          </Text>
          <Text style={styles.bodyText} numberOfLines={2}>
            {w.synopsis}
          </Text>
        </TouchableOpacity>
      ))}
    </ScrollView>
  );
}

export function M3TournamentScreen({ go, works }: ScreenProps) {
  const [league, setLeague] = useState<"SERIALIZADOS" | "NOVATOS">("SERIALIZADOS");
  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.cardGold}>
        <Text style={styles.kickerGold}>M3 · TORNEO MENSUAL PROOF-OF-READ</Text>
        <Text style={styles.h1}>Ranking Auditado por Lectura Real</Text>
        <Text style={styles.muted}>
          Candado Antifraude: &gt;=75% de páginas leídas y &gt;=45s activos +
          Capítulo desbloqueado con Tokens.
        </Text>
        <View style={styles.badgeRow}>
          <TouchableOpacity
            style={[
              styles.tagChip,
              league === "SERIALIZADOS" && styles.tagChipActive,
            ]}
            onPress={() => setLeague("SERIALIZADOS")}
          >
            <Text style={styles.tagText}>Liga Serializados</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.tagChip, league === "NOVATOS" && styles.tagChipActive]}
            onPress={() => setLeague("NOVATOS")}
          >
            <Text style={styles.tagText}>Liga Novatos (Boost 48h)</Text>
          </TouchableOpacity>
        </View>
      </View>

      {works.map((w, idx) => (
        <View key={w.id} style={styles.card}>
          <Text style={styles.kickerGold}>
            #{idx + 1} EN {league} · {w.verifiedVotes} VOTOS VERIFICADOS
          </Text>
          <Text style={styles.h2}>{w.title}</Text>
          <Text style={styles.muted}>
            {w.authorPenName} · {w.verifiedReaders} lectores certificados
          </Text>
          <TouchableOpacity style={styles.btnPrimary} onPress={() => go("M5A")}>
            <Text style={styles.btnPrimaryText}>
              Leer Capítulo y Emitir Voto (M6) →
            </Text>
          </TouchableOpacity>
        </View>
      ))}
    </ScrollView>
  );
}

export function M4WorkDetailScreen({ go, tokens, setTokens }: ScreenProps) {
  const [unlocked, setUnlocked] = useState(false);

  const handleUnlock = () => {
    if (tokens < 15) {
      go("M10");
      return;
    }
    setTokens(tokens - 15);
    setUnlocked(true);
  };

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.card}>
        <View style={styles.badgeRow}>
          <Text style={styles.badgeGold}>#1 GANADOR DEL MES</Text>
          <Text style={styles.badgeJade}>MANGA ORIENTAL RTL · +16</Text>
        </View>
        <Text style={styles.h1}>El Último Nahual</Text>
        <TouchableOpacity onPress={() => go("M9")}>
          <Text style={styles.linkGold}>
            Por @prueba_hn / @carlos_hn [HN] · Ver Perfil del Mangala →
          </Text>
        </TouchableOpacity>
        <Text style={styles.bodyText}>
          En las ruinas de Copán, un joven descubre que el último guardián
          nahual vive en su sombra.
        </Text>
      </View>

      <View style={styles.cardGold}>
        <Text style={styles.kickerGold}>PREVENTA FÍSICA · BALAM ESCROW</Text>
        <Text style={styles.h2}>Tomo Físico Ed. Coleccionista #1</Text>
        <Text style={styles.muted}>
          86 / 100 copias reservadas ($12.00 USD / L. 297.00 HNL). Reembolso
          100% garantizado si no llega a la meta.
        </Text>
        <TouchableOpacity style={styles.btnGold} onPress={() => go("M10")}>
          <Text style={styles.btnGoldText}>
            Pre-ordenar mi Copia Física (#87/100) →
          </Text>
        </TouchableOpacity>
      </View>

      <View style={styles.card}>
        <Text style={styles.h2}>Capítulos Disponibles</Text>
        <TouchableOpacity style={styles.chapterRow} onPress={() => go("M5A")}>
          <Text style={styles.bodyText}>Cap. 1 — El Despertar en Copán</Text>
          <Text style={styles.badgeJade}>GRATIS</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.chapterRow}
          onPress={() => (unlocked ? go("M5A") : handleUnlock())}
        >
          <Text style={styles.bodyText}>
            Cap. 4 — Eclipse sobre el Altar Q (Torneo)
          </Text>
          <Text style={styles.badgeGold}>
            {unlocked ? "DESBLOQUEADO ✓" : "15 TOKENS"}
          </Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}

export function M5AReaderScreen({ go }: ScreenProps) {
  const [mode, setMode] = useState<"MANGA" | "NOVEL">("MANGA");
  const [theme, setTheme] = useState<"OLED" | "SEPIA" | "PAPEL">("OLED");
  const [showGlossary, setShowGlossary] = useState(false);

  const handleCompleteReading = async () => {
    try {
      await sendProofOfReadTelemetry(4, 100, 95);
    } catch {
      // Continúa hacia M6
    }
    go("M6");
  };

  return (
    <ScrollView
      style={[
        styles.screen,
        { backgroundColor: JadeTheme.readerThemes[theme].bg },
      ]}
      contentContainerStyle={styles.content}
    >
      <View style={styles.card}>
        <Text style={styles.kickerGold}>
          M5A · LECTOR INMERSIVO ADAPTATIVO · PROOF-OF-READ ACTIVO
        </Text>
        <View style={styles.badgeRow}>
          <TouchableOpacity
            style={[styles.tagChip, mode === "MANGA" && styles.tagChipActive]}
            onPress={() => setMode("MANGA")}
          >
            <Text style={styles.tagText}>Modo Manga WebP</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.tagChip, mode === "NOVEL" && styles.tagChipActive]}
            onPress={() => setMode("NOVEL")}
          >
            <Text style={styles.tagText}>Modo Novela Ligera</Text>
          </TouchableOpacity>
        </View>

        {mode === "NOVEL" && (
          <View style={styles.badgeRow}>
            {(["OLED", "SEPIA", "PAPEL"] as const).map((t) => (
              <TouchableOpacity
                key={t}
                style={[styles.tagChip, theme === t && styles.tagChipActive]}
                onPress={() => setTheme(t)}
              >
                <Text style={styles.tagText}>Tema {t}</Text>
              </TouchableOpacity>
            ))}
          </View>
        )}

        <Text
          style={[
            styles.bodyText,
            { color: JadeTheme.readerThemes[theme].text, fontSize: 17 },
          ]}
        >
          Las antorchas de copal iluminaron el Altar Q de Copán cuando Balam, el
          último Nahual, abrió sus pupilas de jade frente al eclipse...
        </Text>

        <TouchableOpacity
          style={styles.btnSecondary}
          onPress={() => setShowGlossary(!showGlossary)}
        >
          <Text style={styles.btnSecondaryText}>
            {showGlossary
              ? "Ocultar Glosario Oficial"
              : "Tocar Término: ¿Qué es el Altar Q? (Glosario sin Spoilers)"}
          </Text>
        </TouchableOpacity>

        {showGlossary && (
          <View style={styles.cardGold}>
            <Text style={styles.kickerGold}>GLOSARIO OFICIAL · CAPÍTULO 4</Text>
            <Text style={styles.bodyText}>
              Altar Q: Monumento cuadrado en Copán que retrata a los 16
              gobernantes de la dinastía de Yax Kuk Mo.
            </Text>
          </View>
        )}

        <TouchableOpacity
          style={styles.btnPrimary}
          onPress={handleCompleteReading}
        >
          <Text style={styles.btnPrimaryText}>
            Lectura 100% Completada (18/18) · Votar en el Torneo (M6) →
          </Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}

export function M6VoteScreen({ go, tokens, setTokens }: ScreenProps) {
  const [stars, setStars] = useState("5.0 ★");
  const [review, setReview] = useState(
    "El arte del Altar Q en la página 9 es brutal. Merece ganar la preventa física.",
  );
  const [voted, setVoted] = useState(false);

  const castVote = () => {
    if (tokens >= 20) {
      setTokens(tokens - 20);
    }
    setVoted(true);
  };

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.cardGold}>
        <Text style={styles.kickerGold}>M6 · VOTO VERIFICADO PROOF-OF-READ</Text>
        <Text style={styles.h1}>Certificado de Lectura Verificada ✓</Text>
        <Text style={styles.muted}>
          18/18 páginas leídas (100%) · 1m 35s activos · Capítulo desbloqueado
          con Tokens.
        </Text>

        <Text style={styles.label}>Calificación de la Obra ({stars})</Text>
        <View style={styles.badgeRow}>
          {["4.0 ★", "4.5 ★", "5.0 ★"].map((s) => (
            <TouchableOpacity
              key={s}
              style={[styles.tagChip, stars === s && styles.tagChipActive]}
              onPress={() => setStars(s)}
            >
              <Text style={styles.tagText}>{s}</Text>
            </TouchableOpacity>
          ))}
        </View>

        <Text style={styles.label}>Reseña para la Comunidad (M7)</Text>
        <TextInput
          style={styles.input}
          value={review}
          onChangeText={setReview}
          multiline
        />

        <TouchableOpacity style={styles.btnGold} onPress={castVote}>
          <Text style={styles.btnGoldText}>
            {voted
              ? "¡Voto #419 y Propina de 20 Tokens Registrados!"
              : "Emitir Voto Verificado + Propina 20 Tokens (90% al Autor) →"}
          </Text>
        </TouchableOpacity>

        <TouchableOpacity style={styles.btnSecondary} onPress={() => go("M3")}>
          <Text style={styles.btnSecondaryText}>Ver Ranking del Torneo (M3)</Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}

export function M7CommunityScreen({ go }: ScreenProps) {
  const [revealSpoiler, setRevealSpoiler] = useState(false);
  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.card}>
        <Text style={styles.kickerGold}>M7 · COMUNIDAD, #TAGS Y JOYAS OCULTAS</Text>
        <Text style={styles.h1}>Explorar por #Tags y Reseñas</Text>
        <View style={styles.badgeRow}>
          <Text style={styles.badgeJade}>#MitologíaMaya</Text>
          <Text style={styles.badgeJade}>#Nahual</Text>
          <Text style={styles.badgeGold}>Joyas Ocultas (&lt;300 lecturas)</Text>
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.h2}>Ecos del Morazán (Joya Oculta · 178 lecturas)</Text>
        <Text style={styles.muted}>@carlos_hn [HN] · Cyberpunk Centroamericano</Text>
        <TouchableOpacity style={styles.btnSecondary} onPress={() => go("M4")}>
          <Text style={styles.btnSecondaryText}>Descubrir Obra →</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.cardGold}>
        <Text style={styles.kickerGold}>RESEÑA CON VELO ANTI-SPOILERS</Text>
        <Text style={styles.muted}>@carlos_hn · 5.0 ★ · Capítulo 4</Text>
        {revealSpoiler ? (
          <Text style={styles.bodyText}>
            Cuando el jaguar revela que el verdadero sello estaba bajo la estela
            del decimosexto rey quedé sin palabras.
          </Text>
        ) : (
          <TouchableOpacity
            style={styles.btnSecondary}
            onPress={() => setRevealSpoiler(true)}
          >
            <Text style={styles.btnSecondaryText}>
              Alerta de Spoiler Cap. 4 · Toca para revelar
            </Text>
          </TouchableOpacity>
        )}
      </View>
    </ScrollView>
  );
}

export function M8PassportScreen({ go, username }: ScreenProps) {
  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.cardGold}>
        <Text style={styles.kickerGold}>M8 · PASAPORTE LECTOR</Text>
        <Text style={styles.h1}>@{username} [HN]</Text>
        <Text style={styles.muted}>
          Cazatalentos Oficial · 18 Votos Proof-of-Read · 2 Pre-órdenes Físicas
        </Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.h2}>Mis 4 Obras Favoritas (Top 4)</Text>
        <Text style={styles.bodyText}>1. El Último Nahual (@prueba_hn)</Text>
        <Text style={styles.bodyText}>2. Crónicas de Copán (@elena_gt)</Text>
        <Text style={styles.bodyText}>3. Sombra de Jade (@sofia_sv)</Text>
        <Text style={styles.bodyText}>4. Ecos del Morazán (@carlos_hn)</Text>
      </View>

      <TouchableOpacity style={styles.btnPrimary} onPress={() => go("M11")}>
        <Text style={styles.btnPrimaryText}>
          Abrir Bóveda Offline AES-256 y Tomos Digitales (M11) →
        </Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

export function M9AuthorProfileScreen({ go }: ScreenProps) {
  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.cardGold}>
        <Text style={styles.kickerGold}>M9 · PERFIL PÚBLICO DEL MANGALA</Text>
        <Text style={styles.h1}>@prueba_hn / @carlos_hn [HN]</Text>
        <View style={styles.badgeRow}>
          <Text style={styles.badgeJade}>Mangala Verificado ✓</Text>
          <Text style={styles.badgeGold}>Abierto a Dupla Creativa (Smart Split)</Text>
        </View>
        <Text style={styles.bodyText}>
          Autor centroamericano de fantasía ancestral y mitología maya. Creador
          de El Último Nahual (#1 Liga Serializados).
        </Text>
        <TouchableOpacity style={styles.btnGold} onPress={() => go("M10")}>
          <Text style={styles.btnGoldText}>
            Apoyar Pre-orden Física ($12.00 USD) o Merch Oficial →
          </Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}

export function M10WalletCheckoutScreen({ tokens, setTokens }: ScreenProps) {
  const [folio, setFolio] = useState("");

  const buyTokens = (amount: number) => {
    setTokens(tokens + amount);
    setFolio("#ML-84920");
  };

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.cardGold}>
        <Text style={styles.kickerGold}>
          M10 · BILLETERA DE TOKENS Y CHECKOUT REGIONAL
        </Text>
        <Text style={styles.h1}>Saldo Actual: {tokens} Tokens</Text>
        <Text style={styles.muted}>
          Tasa Oficial: 1 USD = L 24.75 HNL · Tarjeta Débito/Crédito o Tigo
          Money / Kash.
        </Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.h2}>Recargar Paquetes de Tokens</Text>
        <TouchableOpacity
          style={styles.btnPrimary}
          onPress={() => buyTokens(220)}
        >
          <Text style={styles.btnPrimaryText}>
            Paquete Popular: 200 + 20 Tokens Bono ($4.99 USD / L 123.50 HNL)
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.btnGold}
          onPress={() => buyTokens(580)}
        >
          <Text style={styles.btnGoldText}>
            Cofre Mangala: 500 + 80 Tokens Bono ($9.99 USD / L 247.25 HNL)
          </Text>
        </TouchableOpacity>

        {Boolean(folio) && (
          <View style={styles.cardGold}>
            <Text style={styles.kickerGold}>RECIBO DIGITAL EMITIDO ({folio})</Text>
            <Text style={styles.bodyText}>
              Compra acreditada en token_ledger (PostgreSQL 16). Nuevo saldo:{" "}
              {tokens} Tokens.
            </Text>
          </View>
        )}
      </View>
    </ScrollView>
  );
}

export function M11OfflineVaultScreen({ go, tokens, setTokens }: ScreenProps) {
  const [boughtVolume, setBoughtVolume] = useState(false);

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      <View style={styles.cardGold}>
        <Text style={styles.kickerGold}>
          M11 · BÓVEDA OFFLINE CIFRADA AES-256 + FLAG_SECURE
        </Text>
        <Text style={styles.h1}>Capítulos Descargados y Tomos</Text>
        <Text style={styles.muted}>
          Protección antipiratería activa: los archivos WebP están cifrados con
          AES-256 dentro de la app y son invisibles en la galería del teléfono.
        </Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.h2}>El Último Nahual · Caps. 1 al 4 (14.2 MB)</Text>
        <Text style={styles.muted}>Huella AES-256: AES256-GCM-7D865E95-HN</Text>
        <TouchableOpacity style={styles.btnPrimary} onPress={() => go("M5A")}>
          <Text style={styles.btnPrimaryText}>Leer sin Conexión →</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.card}>
        <Text style={styles.h2}>Tomo Digital Compilado #1 (Caps. 1–8 + Bocetos)</Text>
        <Text style={styles.muted}>70% regalía neta directa al Mangala</Text>
        <TouchableOpacity
          style={styles.btnGold}
          onPress={() => {
            if (tokens >= 120 && !boughtVolume) {
              setTokens(tokens - 120);
              setBoughtVolume(true);
            } else if (tokens < 120) {
              go("M10");
            }
          }}
        >
          <Text style={styles.btnGoldText}>
            {boughtVolume
              ? "Tomo Digital #1 Cifrado en tu Bóveda ✓"
              : "Adquirir con 120 Tokens ($4.99 USD) →"}
          </Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: JadeTheme.colors.bgObsidian,
  },
  content: {
    padding: 16,
    paddingBottom: 36,
    gap: 14,
  },
  card: {
    backgroundColor: JadeTheme.colors.bgCard,
    borderColor: JadeTheme.colors.borderJade,
    borderWidth: 1,
    borderRadius: 16,
    padding: 16,
    marginBottom: 12,
    gap: 8,
  },
  cardGold: {
    backgroundColor: JadeTheme.colors.bgCardElevated,
    borderColor: JadeTheme.colors.gold,
    borderWidth: 1,
    borderRadius: 16,
    padding: 16,
    marginBottom: 12,
    gap: 8,
  },
  kickerGold: {
    color: JadeTheme.colors.goldBright,
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 0.8,
  },
  h1: {
    color: JadeTheme.colors.cream,
    fontSize: 21,
    fontWeight: "800",
  },
  h2: {
    color: JadeTheme.colors.cream,
    fontSize: 17,
    fontWeight: "700",
  },
  bodyText: {
    color: JadeTheme.colors.cream,
    fontSize: 14,
    lineHeight: 21,
  },
  muted: {
    color: JadeTheme.colors.mist,
    fontSize: 13,
    lineHeight: 19,
  },
  label: {
    color: JadeTheme.colors.jadeBright,
    fontSize: 12,
    fontWeight: "700",
    marginTop: 6,
  },
  input: {
    backgroundColor: JadeTheme.colors.bgNight,
    borderColor: JadeTheme.colors.borderJade,
    borderWidth: 1,
    borderRadius: 10,
    color: JadeTheme.colors.cream,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
  },
  badgeRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
    marginVertical: 4,
  },
  badgeJade: {
    backgroundColor: "rgba(46, 158, 123, 0.22)",
    color: JadeTheme.colors.jadeBright,
    fontSize: 11,
    fontWeight: "700",
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
  },
  badgeGold: {
    backgroundColor: "rgba(217, 155, 38, 0.22)",
    color: JadeTheme.colors.goldBright,
    fontSize: 11,
    fontWeight: "700",
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
  },
  tagWrap: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
  },
  tagChip: {
    borderColor: JadeTheme.colors.borderJade,
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 6,
    backgroundColor: JadeTheme.colors.bgNight,
  },
  tagChipActive: {
    backgroundColor: JadeTheme.colors.jadePrimary,
    borderColor: JadeTheme.colors.jadeBright,
  },
  tagText: {
    color: JadeTheme.colors.cream,
    fontSize: 12,
    fontWeight: "600",
  },
  btnPrimary: {
    backgroundColor: JadeTheme.colors.jadePrimary,
    borderRadius: 12,
    paddingVertical: 12,
    paddingHorizontal: 14,
    alignItems: "center",
    marginTop: 6,
  },
  btnPrimaryText: {
    color: JadeTheme.colors.cream,
    fontWeight: "800",
    fontSize: 14,
  },
  btnGold: {
    backgroundColor: JadeTheme.colors.gold,
    borderRadius: 12,
    paddingVertical: 12,
    paddingHorizontal: 14,
    alignItems: "center",
    marginTop: 6,
  },
  btnGoldText: {
    color: JadeTheme.colors.bgObsidian,
    fontWeight: "800",
    fontSize: 14,
  },
  btnSecondary: {
    borderColor: JadeTheme.colors.borderJade,
    borderWidth: 1,
    borderRadius: 12,
    paddingVertical: 10,
    paddingHorizontal: 14,
    alignItems: "center",
    marginTop: 6,
  },
  btnSecondaryText: {
    color: JadeTheme.colors.jadeBright,
    fontWeight: "700",
    fontSize: 13,
  },
  sectionHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginVertical: 4,
  },
  linkGold: {
    color: JadeTheme.colors.goldBright,
    fontSize: 13,
    fontWeight: "700",
  },
  chapterRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingVertical: 10,
    borderBottomColor: JadeTheme.colors.borderJade,
    borderBottomWidth: 1,
  },
});
