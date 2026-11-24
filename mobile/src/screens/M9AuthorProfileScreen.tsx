/**
 * M9 · Perfil público del Mangala — HU-32.
 * FASE 1 (pendiente): ruta pública del autor (perfil público + obras + merch) y conectarla aquí con el id.
 * Por ahora conserva el contenido de demostración del prototipo.
 */
import { router } from "expo-router";
import React from "react";
import { ScrollView, Text, TouchableOpacity, View } from "react-native";
import { ui } from "../theme/styles";

export default function M9AuthorProfileScreen() {
  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={ui.cardAccent}>
        <Text style={ui.kicker}>M9 · PERFIL PÚBLICO DEL MANGALA</Text>
        <Text style={ui.h1}>@prueba_hn / @carlos_hn [HN]</Text>
        <View style={ui.row}>
          <Text style={ui.badgePrimary}>Mangala verificado ✓</Text>
          <Text style={ui.badgeAccent}>Abierto a dupla creativa</Text>
        </View>
        <Text style={ui.body}>
          Autor centroamericano de fantasía ancestral y mitología maya. Creador de El Último Nahual.
        </Text>
        <TouchableOpacity style={ui.btnAccent} onPress={() => router.push("/wallet")}>
          <Text style={ui.btnAccentText}>Apoyar pre-orden física ($12.00 USD) o merch oficial →</Text>
        </TouchableOpacity>
      </View>
    </ScrollView>
  );
}
