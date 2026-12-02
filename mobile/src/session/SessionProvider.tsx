/**
 * Sesión del lector (HU-03): guarda el JWT de forma segura en el teléfono (expo-secure-store),
 * lo restaura al abrir la app con GET /api/auth/me y cierra sesión si el servidor lo rechaza.
 *
 * Uso en pantallas:  const { user, tokenBalance, signIn, signOut } = useSession();
 */
import * as SecureStore from "expo-secure-store";
import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { Platform } from "react-native";
import { changeMyPassword, configureApiAuth, getMe, login, register } from "../api/client";
import type { RegisterRequest, User } from "../api/types";

const TOKEN_KEY = "mangala_jwt";

type SessionStatus = "loading" | "signedOut" | "signedIn";

interface SessionValue {
  status: SessionStatus;
  user: User | null;
  /** Saldo de Tokens mostrado en la app; se sincroniza con el servidor en refreshUser(). */
  tokenBalance: number;
  setTokenBalance: (value: number) => void;
  signIn: (identifier: string, password: string) => Promise<void>;
  /** HU-01: crea la cuenta e inicia sesión. Devuelve si la cuenta es +16. */
  signUp: (payload: RegisterRequest) => Promise<{ isOver16: boolean }>;
  signOut: () => Promise<void>;
  refreshUser: () => Promise<void>;
  /** HU-03: cambia la contraseña y guarda el token nuevo (las demás sesiones se cierran). */
  changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
}

const SessionContext = createContext<SessionValue | null>(null);

// expo-secure-store no existe en la versión web de Expo: ahí se usa localStorage.
const tokenStorage = {
  async get(): Promise<string | null> {
    if (Platform.OS === "web") return globalThis.localStorage?.getItem(TOKEN_KEY) ?? null;
    return SecureStore.getItemAsync(TOKEN_KEY);
  },
  async set(value: string) {
    if (Platform.OS === "web") return globalThis.localStorage?.setItem(TOKEN_KEY, value);
    await SecureStore.setItemAsync(TOKEN_KEY, value);
  },
  async remove() {
    if (Platform.OS === "web") return globalThis.localStorage?.removeItem(TOKEN_KEY);
    await SecureStore.deleteItemAsync(TOKEN_KEY);
  },
};

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<SessionStatus>("loading");
  const [user, setUser] = useState<User | null>(null);
  const [tokenBalance, setTokenBalance] = useState(0);
  const tokenRef = useRef<string | null>(null);

  const applyUser = useCallback((nextUser: User) => {
    setUser(nextUser);
    setTokenBalance(nextUser.token_balance);
  }, []);

  const signOut = useCallback(async () => {
    tokenRef.current = null;
    setUser(null);
    setTokenBalance(0);
    setStatus("signedOut");
    await tokenStorage.remove().catch(() => undefined);
  }, []);

  useEffect(() => {
    configureApiAuth({ getToken: () => tokenRef.current, onUnauthorized: () => void signOut() });
  }, [signOut]);

  // Al abrir la app: restaurar la sesión guardada, si sigue siendo válida.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      const saved = await tokenStorage.get().catch(() => null);
      if (!saved) {
        if (!cancelled) setStatus("signedOut");
        return;
      }
      tokenRef.current = saved;
      try {
        const me = await getMe();
        if (!cancelled) {
          applyUser(me.user);
          setStatus("signedIn");
        }
      } catch {
        if (!cancelled) await signOut();
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [applyUser, signOut]);

  const signIn = useCallback(
    async (identifier: string, password: string) => {
      const data = await login(identifier, password);
      tokenRef.current = data.access_token;
      await tokenStorage.set(data.access_token);
      applyUser(data.user);
      setStatus("signedIn");
    },
    [applyUser],
  );

  const signUp = useCallback(
    async (payload: RegisterRequest) => {
      const data = await register(payload);
      tokenRef.current = data.access_token;
      await tokenStorage.set(data.access_token);
      applyUser(data.user);
      setStatus("signedIn");
      return { isOver16: data.is_over_16 };
    },
    [applyUser],
  );

  const refreshUser = useCallback(async () => {
    const me = await getMe();
    applyUser(me.user);
  }, [applyUser]);

  const changePassword = useCallback(
    async (currentPassword: string, newPassword: string) => {
      const data = await changeMyPassword(currentPassword, newPassword);
      tokenRef.current = data.access_token;
      await tokenStorage.set(data.access_token);
      applyUser(data.user);
    },
    [applyUser],
  );

  const value = useMemo<SessionValue>(
    () => ({ status, user, tokenBalance, setTokenBalance, signIn, signUp, signOut, refreshUser, changePassword }),
    [status, user, tokenBalance, signIn, signUp, signOut, refreshUser, changePassword],
  );

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionValue {
  const value = useContext(SessionContext);
  if (!value) throw new Error("useSession debe usarse dentro de <SessionProvider>.");
  return value;
}
