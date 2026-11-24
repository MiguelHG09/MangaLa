/**
 * M10 · Billetera de Tokens y checkout regional — HU-05, HU-11.
 * El saldo mostrado es el real de la cuenta (sesión).
 * FASE 1 (pendiente): recargas reales con POST /api/payments/checkout y recibo digital.
 * Por ahora las recargas son de demostración y no cambian el saldo real.
 */
import React, { useState } from "react";
import { ScrollView, Text, TouchableOpacity, View } from "react-native";
import { useSession } from "../session/SessionProvider";
import { ui } from "../theme/styles";

export default function M10WalletScreen() {
  const { tokenBalance } = useSession();
  const [notice, setNotice] = useState("");

  const demoPurchase = (label: string) =>
    setNotice(`${label}: la pasarela de pago (tarjeta, Tigo Money, Kash) se conecta en la siguiente fase.`);

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content}>
      <View style={ui.cardAccent}>
        <Text style={ui.kicker}>M10 · BILLETERA DE TOKENS Y CHECKOUT REGIONAL</Text>
        <Text style={ui.h1}>Saldo actual: {tokenBalance} Tokens</Text>
        <Text style={ui.muted}>Tasa oficial: 1 USD = L 24.75 HNL · Tarjeta débito/crédito o Tigo Money / Kash.</Text>
      </View>

      <View style={ui.card}>
        <Text style={ui.h2}>Recargar paquetes de Tokens</Text>
        <TouchableOpacity style={ui.btnPrimary} onPress={() => demoPurchase("Paquete Popular")}>
          <Text style={ui.btnPrimaryText}>Paquete Popular: 200 + 20 Tokens bono ($4.99 USD / L 123.50)</Text>
        </TouchableOpacity>
        <TouchableOpacity style={ui.btnAccent} onPress={() => demoPurchase("Cofre Mangala")}>
          <Text style={ui.btnAccentText}>Cofre Mangala: 500 + 80 Tokens bono ($9.99 USD / L 247.25)</Text>
        </TouchableOpacity>
        {notice ? <Text style={ui.muted}>{notice}</Text> : null}
      </View>
    </ScrollView>
  );
}
