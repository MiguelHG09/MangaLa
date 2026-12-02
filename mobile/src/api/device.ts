/**
 * HU-23 · Huella del dispositivo para el antifraude del voto: un identificador aleatorio que se crea la primera
 * vez y queda guardado en el teléfono (expo-secure-store; en la versión web, localStorage). No cambia al cerrar
 * sesión ni al entrar con otra cuenta, así el servidor acepta máximo 1 voto por obra al mes desde este dispositivo.
 */
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

const DEVICE_KEY = "mangala_device_id";
let cached: string | null = null;

async function read(): Promise<string | null> {
  if (Platform.OS === "web") return globalThis.localStorage?.getItem(DEVICE_KEY) ?? null;
  return SecureStore.getItemAsync(DEVICE_KEY);
}

async function write(value: string) {
  if (Platform.OS === "web") return globalThis.localStorage?.setItem(DEVICE_KEY, value);
  await SecureStore.setItemAsync(DEVICE_KEY, value);
}

export async function deviceFingerprint(): Promise<string> {
  if (cached) return cached;
  let id = await read();
  if (!id) {
    const random = Array.from({ length: 4 }, () => Math.random().toString(36).slice(2, 10)).join("");
    id = `${Platform.OS}-${Date.now().toString(36)}-${random}`.slice(0, 120);
    await write(id);
  }
  cached = id;
  return id;
}
