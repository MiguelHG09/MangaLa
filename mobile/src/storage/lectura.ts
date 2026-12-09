/**
 * HU-06.1 DoD-3: guarda en el teléfono la página exacta de cada capítulo y el modo de lectura de cada obra.
 * El servidor también la recibe (telemetría), pero así el lector abre al instante donde te quedaste, incluso sin red.
 * Usa expo-secure-store (ya está en la App); en el navegador de pruebas usa localStorage.
 */
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

export type ReadingMode = "VERTICAL" | "RTL" | "LTR";

async function read(key: string): Promise<string | null> {
  try {
    if (Platform.OS === "web") return globalThis.localStorage?.getItem(key) ?? null;
    return await SecureStore.getItemAsync(key);
  } catch {
    return null;
  }
}

async function write(key: string, value: string): Promise<void> {
  try {
    if (Platform.OS === "web") globalThis.localStorage?.setItem(key, value);
    else await SecureStore.setItemAsync(key, value);
  } catch {
    // Guardar en el teléfono es una ayuda: si falla, el servidor sigue teniendo el avance.
  }
}

export async function paginaGuardada(chapterId: number): Promise<number | null> {
  const value = Number(await read(`mangala_pagina_${chapterId}`));
  return Number.isFinite(value) && value >= 1 ? value : null;
}

export function guardarPagina(chapterId: number, page: number): Promise<void> {
  return write(`mangala_pagina_${chapterId}`, String(page));
}

export async function modoGuardado(workId: number): Promise<ReadingMode | null> {
  const value = await read(`mangala_modo_${workId}`);
  return value === "VERTICAL" || value === "RTL" || value === "LTR" ? value : null;
}

export function guardarModo(workId: number, mode: ReadingMode): Promise<void> {
  return write(`mangala_modo_${workId}`, mode);
}
