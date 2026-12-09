/** Visor a pantalla completa con zoom (HU-06.1 en modo vertical y HU-06.2 para las ilustraciones de la novela). */
import Ionicons from "@expo/vector-icons/Ionicons";
import React, { useState } from "react";
import { Modal, Text, TouchableOpacity, View, useWindowDimensions } from "react-native";
import { fonts } from "../theme/fonts";
import { ZoomableImage } from "./ZoomableImage";

export function ImageViewer({ uri, aspect, caption, onClose }: { uri: string | null; aspect: number; caption?: string; onClose: () => void }) {
  const { width, height } = useWindowDimensions();
  const [zoomed, setZoomed] = useState(false);
  return (
    <Modal visible={uri !== null} transparent animationType="fade" onRequestClose={onClose}>
      <View style={{ flex: 1, backgroundColor: "rgba(20, 13, 10, 0.96)", justifyContent: "center" }}>
        {uri ? <ZoomableImage uri={uri} width={width} height={height - 120} aspect={aspect} label={caption} onZoomChange={setZoomed} /> : null}
        <View style={{ position: "absolute", top: 44, left: 16, right: 16, flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
          <Text style={{ color: "#F5E5CB", fontFamily: fonts.bodyBold, flex: 1 }} numberOfLines={1}>
            {caption ?? ""}
          </Text>
          <TouchableOpacity onPress={onClose} hitSlop={12} accessibilityLabel="Cerrar">
            <Ionicons name="close" size={30} color="#F5E5CB" />
          </TouchableOpacity>
        </View>
        <Text style={{ position: "absolute", bottom: 36, alignSelf: "center", color: "#C9B79F", fontFamily: fonts.body, fontSize: 13 }}>
          {zoomed ? "Arrastra para moverte · doble toque para volver" : "Pellizca o toca dos veces para ampliar"}
        </Text>
      </View>
    </Modal>
  );
}
