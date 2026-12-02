/** Interruptor con los colores del manual: riel ámbar y botón cacao al encenderse (también en la versión web). */
import React from "react";
import { Switch } from "react-native";
import { colors } from "../theme/palettes";

export function BrandSwitch({ value, onValueChange, label }: { value: boolean; onValueChange: (v: boolean) => void; label?: string }) {
  // activeThumbColor solo existe en react-native-web; en el teléfono manda thumbColor.
  const web = { activeThumbColor: colors.text, activeTrackColor: colors.accent } as object;
  return (
    <Switch
      value={value}
      onValueChange={onValueChange}
      accessibilityLabel={label}
      trackColor={{ true: colors.accent, false: "rgba(183, 165, 144, 0.55)" }}
      thumbColor={value ? colors.text : colors.surface}
      {...web}
    />
  );
}
