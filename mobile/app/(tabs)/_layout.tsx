/** Pestañas principales de la App Lector: Inicio (M2), Torneo (M3), Comunidad (M7), Plumas (M10) y Pasaporte (M8). */
import Feather from "@expo/vector-icons/Feather";
import Ionicons from "@expo/vector-icons/Ionicons";
import { Tabs } from "expo-router";
import React from "react";
import { BrandLogo } from "../../src/components/BrandLogo";
import { TokenPill } from "../../src/components/TokenPill";
import { fonts } from "../../src/theme/fonts";
import { colors } from "../../src/theme/palettes";

type IconName = React.ComponentProps<typeof Ionicons>["name"];

const tab = (title: string, icon: IconName) => ({
  title,
  tabBarIcon: ({ color, size }: { color: string; size: number }) => <Ionicons name={icon} color={color} size={size} />,
});

export default function TabsLayout() {
  return (
    <Tabs
      screenOptions={{
        headerStyle: { backgroundColor: colors.header },
        headerTintColor: colors.text,
        headerTitle: () => <BrandLogo />,
        headerRight: () => <TokenPill />,
        tabBarStyle: { backgroundColor: colors.header, borderTopColor: colors.border },
        tabBarActiveTintColor: colors.mode === "light" ? colors.accentText : colors.primaryBright,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarLabelStyle: { fontFamily: fonts.bodyBold },
      }}
    >
      <Tabs.Screen name="index" options={tab("Inicio", "home")} />
      <Tabs.Screen name="tournament" options={tab("Torneo", "trophy")} />
      <Tabs.Screen name="community" options={tab("Comunidad", "people")} />
      <Tabs.Screen
        name="wallet"
        options={{
          title: "Plumas",
          tabBarIcon: ({ color, size }: { color: string; size: number }) => <Feather name="feather" color={color} size={size - 2} />,
        }}
      />
      <Tabs.Screen name="passport" options={tab("Pasaporte", "person-circle")} />
    </Tabs>
  );
}
