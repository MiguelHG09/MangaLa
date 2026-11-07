import React, { useEffect, useState } from "react";
import {
  SafeAreaView,
  StatusBar,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from "react-native";
import { JadeTheme } from "./src/theme/jadeAncestral";
import {
  fetchPublishedWorks,
  type MobileWorkItem,
} from "./src/api/mangalaClient";
import {
  M10WalletCheckoutScreen,
  M11OfflineVaultScreen,
  M1AuthScreen,
  M2HomeScreen,
  M3TournamentScreen,
  M4WorkDetailScreen,
  M5AReaderScreen,
  M6VoteScreen,
  M7CommunityScreen,
  M8PassportScreen,
  M9AuthorProfileScreen,
  type MobileScreenId,
} from "./src/screens/ReaderScreens";

const INITIAL_WORKS: MobileWorkItem[] = [
  {
    id: 1,
    title: "El Último Nahual",
    slug: "el-ultimo-nahual",
    authorPenName: "@prueba_hn",
    country: "HN",
    format: "MANGA_COMIC",
    readingDir: "RTL",
    ageRating: "PLUS_16",
    categoryName: "Fantasía Mesoamericana / Acción",
    tags: ["#MitologíaMaya", "#Nahual", "#Acción", "#Honduras"],
    synopsis:
      "En las ruinas de Copán, un joven descubre que el último guardián nahual vive en su sombra.",
    verifiedVotes: 418,
    verifiedReaders: 512,
    presaleReserved: 86,
    presaleGoal: 100,
  },
  {
    id: 2,
    title: "Crónicas de Copán",
    slug: "cronicas-de-copan",
    authorPenName: "@elena_gt",
    country: "GT",
    format: "NOVELA_LIGERA",
    readingDir: "LTR",
    ageRating: "PLUS_13",
    categoryName: "Fantasía Histórica / Misterio",
    tags: ["#MitologíaMaya", "#NovelaLigera", "#Misterio"],
    synopsis:
      "Un escriba real descifra los glifos prohibidos de la Escalinata Jeroglífica antes del eclipse de obsidiana.",
    verifiedVotes: 342,
    verifiedReaders: 405,
    presaleReserved: 0,
    presaleGoal: 100,
  },
  {
    id: 3,
    title: "Sombra de Jade",
    slug: "sombra-de-jade",
    authorPenName: "@sofia_sv",
    country: "SV",
    format: "WEBTOON_VERTICAL",
    readingDir: "LTR",
    ageRating: "PLUS_13",
    categoryName: "Acción / Sobrenatural",
    tags: ["#Acción", "#FolcloreCA"],
    synopsis:
      "Cazadores de reliquias en San Salvador enfrentan espíritus ancestrales bajo la tormenta tropical.",
    verifiedVotes: 189,
    verifiedReaders: 245,
    presaleReserved: 0,
    presaleGoal: 100,
  },
];

export default function App() {
  const [screen, setScreen] = useState<MobileScreenId>("M2");
  const [tokens, setTokens] = useState(250);
  const [username, setUsername] = useState("prueba");
  const [works, setWorks] = useState<MobileWorkItem[]>(INITIAL_WORKS);

  useEffect(() => {
    fetchPublishedWorks().then((liveWorks) => {
      if (liveWorks && liveWorks.length > 0) {
        setWorks(liveWorks);
      }
    });
  }, []);

  const sharedProps = {
    go: setScreen,
    tokens,
    setTokens,
    works,
    username,
    setUsername,
  };

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar barStyle="light-content" backgroundColor="#061816" />

      {/* Header Superior de la App Móvil */}
      <View style={styles.header}>
        <TouchableOpacity onPress={() => setScreen("M2")}>
          <Text style={styles.logoText}>
            Manga<Text style={styles.logoAccent}>La</Text>
          </Text>
        </TouchableOpacity>
        <View style={styles.headerRight}>
          <TouchableOpacity
            style={styles.screenJumpBtn}
            onPress={() => setScreen("M1")}
          >
            <Text style={styles.screenJumpText}>@{username} [HN]</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={styles.tokenPill}
            onPress={() => setScreen("M10")}
          >
            <Text style={styles.tokenPillText}>{tokens} Tokens +</Text>
          </TouchableOpacity>
        </View>
      </View>

      {/* Selector Rápido de las 11 Vistas Móviles (M1-M11) para Desarrollo en Expo */}
      <View style={styles.devBar}>
        {(
          [
            "M1",
            "M2",
            "M3",
            "M4",
            "M5A",
            "M6",
            "M7",
            "M8",
            "M9",
            "M10",
            "M11",
          ] as MobileScreenId[]
        ).map((id) => (
          <TouchableOpacity
            key={id}
            style={[styles.devChip, screen === id && styles.devChipActive]}
            onPress={() => setScreen(id)}
          >
            <Text
              style={[
                styles.devChipText,
                screen === id && styles.devChipTextActive,
              ]}
            >
              {id}
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      {/* Contenido de la Pantalla Activa */}
      <View style={styles.main}>
        {screen === "M1" && <M1AuthScreen {...sharedProps} />}
        {screen === "M2" && <M2HomeScreen {...sharedProps} />}
        {screen === "M3" && <M3TournamentScreen {...sharedProps} />}
        {screen === "M4" && <M4WorkDetailScreen {...sharedProps} />}
        {screen === "M5A" && <M5AReaderScreen {...sharedProps} />}
        {screen === "M6" && <M6VoteScreen {...sharedProps} />}
        {screen === "M7" && <M7CommunityScreen {...sharedProps} />}
        {screen === "M8" && <M8PassportScreen {...sharedProps} />}
        {screen === "M9" && <M9AuthorProfileScreen {...sharedProps} />}
        {screen === "M10" && <M10WalletCheckoutScreen {...sharedProps} />}
        {screen === "M11" && <M11OfflineVaultScreen {...sharedProps} />}
      </View>

      {/* Barra de Navegación Inferior Nativa (5 Pestañas Oficiales) */}
      <View style={styles.bottomNav}>
        <TouchableOpacity
          style={styles.navItem}
          onPress={() => setScreen("M2")}
        >
          <Text
            style={[styles.navText, screen === "M2" && styles.navTextActive]}
          >
            Inicio (M2)
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.navItem}
          onPress={() => setScreen("M3")}
        >
          <Text
            style={[styles.navText, screen === "M3" && styles.navTextActive]}
          >
            Torneo (M3)
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.navItem}
          onPress={() => setScreen("M4")}
        >
          <Text
            style={[styles.navText, screen === "M4" && styles.navTextActive]}
          >
            Obra (M4)
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.navItem}
          onPress={() => setScreen("M10")}
        >
          <Text
            style={[styles.navText, screen === "M10" && styles.navTextActive]}
          >
            Tokens (M10)
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={styles.navItem}
          onPress={() => setScreen("M8")}
        >
          <Text
            style={[styles.navText, screen === "M8" && styles.navTextActive]}
          >
            Pasaporte (M8)
          </Text>
        </TouchableOpacity>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: JadeTheme.colors.bgObsidian,
  },
  header: {
    height: 56,
    paddingHorizontal: 16,
    backgroundColor: JadeTheme.colors.bgNight,
    borderBottomColor: JadeTheme.colors.borderJade,
    borderBottomWidth: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  logoText: {
    color: JadeTheme.colors.cream,
    fontSize: 20,
    fontWeight: "800",
  },
  logoAccent: {
    color: JadeTheme.colors.jadeBright,
  },
  headerRight: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  screenJumpBtn: {
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 999,
    backgroundColor: JadeTheme.colors.bgCard,
    borderWidth: 1,
    borderColor: JadeTheme.colors.borderJade,
  },
  screenJumpText: {
    color: JadeTheme.colors.mist,
    fontSize: 12,
    fontWeight: "600",
  },
  tokenPill: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 999,
    backgroundColor: JadeTheme.colors.gold,
  },
  tokenPillText: {
    color: JadeTheme.colors.bgObsidian,
    fontSize: 12,
    fontWeight: "800",
  },
  devBar: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 6,
    backgroundColor: "#081b18",
    borderBottomColor: JadeTheme.colors.borderJade,
    borderBottomWidth: 1,
  },
  devChip: {
    paddingHorizontal: 7,
    paddingVertical: 3,
    borderRadius: 6,
    backgroundColor: JadeTheme.colors.bgCard,
  },
  devChipActive: {
    backgroundColor: JadeTheme.colors.jadePrimary,
  },
  devChipText: {
    color: JadeTheme.colors.mist,
    fontSize: 10,
    fontWeight: "700",
  },
  devChipTextActive: {
    color: JadeTheme.colors.cream,
  },
  main: {
    flex: 1,
  },
  bottomNav: {
    height: 60,
    backgroundColor: JadeTheme.colors.bgNight,
    borderTopColor: JadeTheme.colors.borderJade,
    borderTopWidth: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-around",
  },
  navItem: {
    paddingVertical: 8,
    paddingHorizontal: 6,
  },
  navText: {
    color: JadeTheme.colors.mist,
    fontSize: 11,
    fontWeight: "700",
  },
  navTextActive: {
    color: JadeTheme.colors.jadeBright,
  },
});
