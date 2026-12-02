/**
 * M10 · Billetera de Plumas y checkout regional — HU-05, HU-07, HU-11 (GET /api/payments/wallet).
 * - Recarga de paquetes: el precio y las Plumas los calcula el servidor; en la app no hay bono web (+10 %).
 * - Pase MangaLa (suscripción del lector): activar o cancelar la renovación.
 * - Preventa física de obras ganadoras (Balam Escrow) con 10 % de descuento si tienes el Pase.
 * - Recibos digitales (#ML-XXXXXX) y movimientos de Plumas.
 * Los pagos están SIMULADOS (no hay pasarela real todavía): se aprueban al instante.
 */
import React, { useState } from "react";
import { Alert, Platform, ScrollView, Text, TextInput, TouchableOpacity, View } from "react-native";
import { ApiError, cancelSubscription, checkout, getWallet } from "../api/client";
import type { CheckoutRequest, CheckoutResponse, PaymentMethod, PlanOffer, SalesChannel } from "../api/types";
import { ErrorView, LoadingView } from "../components/StateViews";
import { useAsync } from "../components/useAsync";
import { useSession } from "../session/SessionProvider";
import { colors } from "../theme/palettes";
import { ui } from "../theme/styles";

// Canal de venta según la tienda del teléfono (define la comisión: 15 % tienda de apps).
const CHANNEL: SalesChannel = Platform.OS === "ios" ? "APP_STORE" : Platform.OS === "android" ? "PLAY_STORE" : "WEB";
const METHODS: { value: PaymentMethod; label: string }[] = [
  { value: "CARD_HN", label: "Tarjeta débito / crédito" },
  { value: "TIGO_KASH_HN", label: "Tigo Money / Kash" },
];
const SYMBOL: Record<string, string> = { HNL: "L", GTQ: "Q", USD: "$", CRC: "₡", NIO: "C$", PAB: "B/." };
const CATEGORY: Record<string, string> = {
  TOKENS: "Recarga de Plumas",
  SUBSCRIPTION: "Suscripción",
  PASS: "Suscripción",
  WINNER_PRESALE: "Preventa física",
  MERCH: "Merch oficial",
  DIGITAL_VOLUME: "Tomo digital",
};
/** La moneda se llama Plumas: los movimientos guardados antes del cambio todavía dicen "Tokens". */
const plumas = (text: string) => text.replace(/\bTokens\b/g, "Plumas").replace(/\bTOKENS\b/g, "PLUMAS");

const ESCROW: Record<string, string> = { HELD_ESCROW: "Fondos retenidos", COMPLETED: "Pagado", REFUNDED: "Reembolsado" };

/** El backend envía fechas UTC sin zona horaria: se marcan como UTC antes de convertirlas. */
function day(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(/(?:[zZ]|[+-]\d\d:?\d\d)$/.test(iso) ? iso : `${iso}Z`);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("es-HN", { day: "2-digit", month: "short", year: "numeric" });
}

export default function M10WalletScreen() {
  const { setTokenBalance } = useSession();
  const { data, error, loading, reload } = useAsync(() => getWallet(), []);
  const [method, setMethod] = useState<PaymentMethod>("CARD_HN");
  const [busy, setBusy] = useState<string | null>(null);
  const [city, setCity] = useState("");
  const [receipt, setReceipt] = useState<CheckoutResponse | null>(null);

  if (loading && !data) return <LoadingView message="Cargando tu billetera…" />;
  if (error || !data) return <ErrorView message={error ?? "No se pudo cargar la billetera."} onRetry={reload} />;

  const symbol = SYMBOL[data.currency.code] ?? data.currency.code;
  const local = (n: number) => `${symbol} ${n.toFixed(2)}`;
  const usd = (n: number) => `$${n.toFixed(2)}`;
  const pass: PlanOffer | undefined = data.plans.find((p) => p.plan === "PASE_LECTOR");

  const buy = (key: string, label: string, priceUsd: number, request: Omit<CheckoutRequest, "payment_method" | "sales_channel">) => {
    Alert.alert(
      "Confirmar compra",
      `${label}\nTotal: ${usd(priceUsd)} USD (${local(priceUsd * data.currency.rate)})\n\nPago de prueba: no se hace ningún cargo real.`,
      [
        { text: "Cancelar", style: "cancel" },
        {
          text: "Pagar",
          onPress: async () => {
            setBusy(key);
            try {
              const result = await checkout({ ...request, payment_method: method, sales_channel: CHANNEL });
              setTokenBalance(result.new_token_balance);
              setReceipt(result);
              await reload();
            } catch (e) {
              Alert.alert("No se pudo completar la compra", e instanceof ApiError ? e.message : "Inténtalo de nuevo.");
            } finally {
              setBusy(null);
            }
          },
        },
      ],
    );
  };

  const cancelPass = (subscriptionId: number, until: string) =>
    Alert.alert("Cancelar Pase MangaLa", `Ya no se renovará. Conservas los beneficios hasta el ${day(until)}.`, [
      { text: "Volver", style: "cancel" },
      {
        text: "Cancelar renovación",
        style: "destructive",
        onPress: async () => {
          setBusy("cancel");
          try {
            await cancelSubscription(subscriptionId);
            await reload();
          } catch (e) {
            Alert.alert("No se pudo cancelar", e instanceof ApiError ? e.message : "Inténtalo de nuevo.");
          } finally {
            setBusy(null);
          }
        },
      },
    ]);

  return (
    <ScrollView style={ui.screen} contentContainerStyle={ui.content} keyboardShouldPersistTaps="handled">
      <View style={ui.cardAccent}>
        <Text style={ui.kicker}>BILLETERA DE PLUMAS</Text>
        <Text style={ui.h1}>{data.token_balance} Plumas</Text>
        <Text style={ui.muted}>
          1 USD = {symbol} {data.currency.rate.toFixed(2)} · Un capítulo de estreno cuesta {data.pricing.chapter_unlock_tokens} Plumas.
        </Text>
        {data.has_mangala_pass ? <Text style={ui.badgePrimary}>PASE MANGALA ACTIVO</Text> : null}
        {data.simulated_payments ? (
          <Text style={ui.muted}>Modo de prueba: los pagos se aprueban sin cobro real.</Text>
        ) : null}
      </View>

      {receipt ? (
        <View style={ui.card}>
          <Text style={ui.kicker}>RECIBO DIGITAL</Text>
          <Text style={ui.h2}>{receipt.receipt_folio}</Text>
          {receipt.items.map((item) => (
            <Text key={item.id} style={ui.body}>
              {item.quantity} × {plumas(item.description)}
            </Text>
          ))}
          <Text style={ui.body}>
            Total: {usd(receipt.order.total_usd)} USD ({local(receipt.order.total_local)})
          </Text>
          {receipt.tokens_added ? <Text style={ui.body}>+{receipt.tokens_added} Plumas acreditadas</Text> : null}
          {receipt.escrow_status === "HELD_ESCROW" ? (
            <Text style={ui.muted}>Tus fondos quedan retenidos: si la preventa no llega a la meta, se te reembolsa el 100 %.</Text>
          ) : null}
          <TouchableOpacity style={ui.btnSecondary} onPress={() => setReceipt(null)}>
            <Text style={ui.btnSecondaryText}>Cerrar recibo</Text>
          </TouchableOpacity>
        </View>
      ) : null}

      <View style={ui.card}>
        <Text style={ui.h2}>Método de pago</Text>
        <View style={ui.row}>
          {METHODS.map((m) => (
            <TouchableOpacity
              key={m.value}
              style={[ui.chip, method === m.value && ui.chipActive]}
              onPress={() => setMethod(m.value)}
            >
              <Text style={[ui.chipText, method === m.value && ui.chipTextActive]}>{m.label}</Text>
            </TouchableOpacity>
          ))}
        </View>
      </View>

      <View style={ui.card}>
        <Text style={ui.h2}>Recargar Plumas</Text>
        {data.packages.map((pkg) => (
          <View key={pkg.id} style={ui.listRow}>
            <View style={{ flex: 1 }}>
              <Text style={ui.body}>
                {plumas(pkg.name).split(" — ")[0]}: {pkg.tokens_in_app} Plumas
              </Text>
              <Text style={ui.muted}>
                {usd(pkg.price_usd)} · {local(pkg.price_local)}
                {pkg.web_bonus_tokens ? ` · En la web recibes ${pkg.tokens_on_web} (+${data.pricing.web_topup_bonus_pct} %)` : ""}
              </Text>
            </View>
            <TouchableOpacity
              style={[ui.btnPrimary, busy !== null && ui.btnDisabled]}
              disabled={busy !== null}
              onPress={() =>
                buy(`pkg-${pkg.id}`, `${plumas(pkg.name)} — ${pkg.tokens_in_app} Plumas`, pkg.price_usd, {
                  item_type: "TOKEN_PACK",
                  token_package_id: pkg.id,
                })
              }
            >
              <Text style={ui.btnPrimaryText}>{busy === `pkg-${pkg.id}` ? "Procesando…" : "Comprar"}</Text>
            </TouchableOpacity>
          </View>
        ))}
      </View>

      {pass ? (
        <View style={ui.card}>
          <Text style={ui.h2}>Pase MangaLa · {usd(pass.price_usd)}/mes</Text>
          <Text style={ui.muted}>
            Descargas offline ilimitadas, +3 votos verificados al mes, {data.pricing.pass_presale_discount_pct} % de descuento en
            preventas físicas e insignia en tu Pasaporte. Sin anuncios.
          </Text>
          {pass.active_subscription ? (
            pass.active_subscription.status === "ACTIVE" ? (
              <>
                <Text style={ui.body}>Activo · se renueva el {day(pass.active_subscription.current_period_end)}</Text>
                <TouchableOpacity
                  style={[ui.btnSecondary, busy !== null && ui.btnDisabled]}
                  disabled={busy !== null}
                  onPress={() => cancelPass(pass.active_subscription!.id, pass.active_subscription!.current_period_end)}
                >
                  <Text style={ui.btnSecondaryText}>{busy === "cancel" ? "Cancelando…" : "Cancelar renovación"}</Text>
                </TouchableOpacity>
              </>
            ) : (
              <Text style={ui.body}>Renovación cancelada · beneficios hasta el {day(pass.active_subscription.current_period_end)}</Text>
            )
          ) : (
            <TouchableOpacity
              style={[ui.btnPrimary, busy !== null && ui.btnDisabled]}
              disabled={busy !== null}
              onPress={() => buy("pass", "Pase MangaLa — 1 mes", pass.price_usd, { item_type: "SUBSCRIPTION", plan: "PASE_LECTOR" })}
            >
              <Text style={ui.btnPrimaryText}>{busy === "pass" ? "Procesando…" : `Suscribirme por ${usd(pass.price_usd)}`}</Text>
            </TouchableOpacity>
          )}
        </View>
      ) : null}

      {data.presales.length ? (
        <View style={ui.card}>
          <Text style={ui.h2}>Preventa del tomo físico</Text>
          <Text style={ui.muted}>Si la campaña no llega a la meta, se te devuelve el 100 % de tu pago.</Text>
          <Text style={ui.label}>Ciudad de entrega</Text>
          <TextInput
            style={ui.input}
            value={city}
            onChangeText={setCity}
            placeholder="Ej. Tegucigalpa, Honduras"
            placeholderTextColor={colors.textMuted}
          />
          {data.presales.map((p) => (
            <View key={p.campaign.id} style={ui.listRow}>
              <View style={{ flex: 1 }}>
                <Text style={ui.body}>{p.campaign.edition_title}</Text>
                <Text style={ui.muted}>
                  {p.campaign.reserved_copies}/{p.campaign.goal_copies} copias · {usd(p.your_unit_price_usd)} (
                  {local(p.your_unit_price_local)})
                  {p.pass_discount_pct ? ` · −${p.pass_discount_pct} % con tu Pase` : ""}
                  {p.campaign.closes_at ? ` · cierra el ${day(p.campaign.closes_at)}` : ""}
                </Text>
              </View>
              <TouchableOpacity
                style={[ui.btnAccent, (busy !== null || city.trim().length < 3) && ui.btnDisabled]}
                disabled={busy !== null || city.trim().length < 3}
                onPress={() =>
                  buy(`presale-${p.campaign.id}`, `Reserva: ${p.campaign.edition_title}`, p.your_unit_price_usd, {
                    item_type: "PRESALE",
                    presale_campaign_id: p.campaign.id,
                    quantity: 1,
                    delivery_city: city.trim(),
                  })
                }
              >
                <Text style={ui.btnAccentText}>{busy === `presale-${p.campaign.id}` ? "Procesando…" : "Reservar"}</Text>
              </TouchableOpacity>
            </View>
          ))}
          {city.trim().length < 3 ? <Text style={ui.muted}>Escribe tu ciudad para reservar.</Text> : null}
        </View>
      ) : null}

      <View style={ui.card}>
        <Text style={ui.h2}>Recibos</Text>
        {data.orders.length === 0 ? <Text style={ui.muted}>Aún no tienes compras.</Text> : null}
        {data.orders.map(({ order }) => (
          <View key={order.id} style={ui.listRow}>
            <View style={{ flex: 1 }}>
              <Text style={ui.body}>
                {order.receipt_folio} · {CATEGORY[order.order_category] ?? order.order_category}
              </Text>
              <Text style={ui.muted}>
                {day(order.created_at)} · {usd(order.total_usd)} · {ESCROW[order.escrow_status] ?? order.escrow_status}
              </Text>
            </View>
          </View>
        ))}
      </View>

      <View style={ui.card}>
        <Text style={ui.h2}>Movimientos de Plumas</Text>
        {data.ledger.length === 0 ? <Text style={ui.muted}>Sin movimientos todavía.</Text> : null}
        {data.ledger.slice(0, 12).map((entry) => (
          <View key={entry.id} style={ui.listRow}>
            <Text style={[ui.body, { flex: 1 }]}>{plumas(entry.description || entry.tx_type)}</Text>
            <Text style={entry.tokens_delta >= 0 ? ui.badgePrimary : ui.badgeAccent}>
              {entry.tokens_delta >= 0 ? "+" : ""}
              {entry.tokens_delta}
            </Text>
          </View>
        ))}
      </View>
    </ScrollView>
  );
}
