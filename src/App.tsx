/**
 * ENTRYPOINT DEL FRONTEND WEB (CLOUDFLARE WORKERS)
 * Separa claramente los 3 módulos del cliente Web:
 * 1. `./web/StudioViews` -> Mangala Web Studio para Autores (W1, W3, W4, W5A, W6, W7)
 * 2. `./admin/SuperAdmin` -> Consola Central SuperAdmin (SA1-SA5) y Login Unificado (W2)
 * 3. `./simulator/MobilePreviewSimulator` -> Modal Simulador cuando el autor en W5A/W7 previsualiza su obra
 *
 * (La App Móvil nativa para Lectores en React Native + Expo se encuentra en `/mobile`).
 */
import { useEffect, useState } from "react";
import { Badge, Button, Icon } from "./components/ui";
import {
  SuperAdminConsole,
  WebLogin,
  type SessionUser,
  type SuperAdminTab,
} from "./admin/SuperAdmin";
import {
  QR,
  StudioSession,
  W1,
  W3,
  W4,
  W5,
  W6,
  W7,
  type WebView,
} from "./web/StudioViews";
import { W2P } from "./web/MangalaProfileEditor";
import { clearSessionToken, fetchCurrentUser, getSessionToken } from "./api/client";
import {
  M1,
  M2,
  M3,
  M4,
  M5,
  M6,
  M7,
  M8,
  M9,
  M10,
  M11,
  type MobileView,
} from "./simulator/MobilePreviewSimulator";

const VIEW_KEY = "mangala_web_view";

function readSavedView(): WebView {
  try {
    return (sessionStorage.getItem(VIEW_KEY) as WebView | null) || "W1";
  } catch {
    return "W1";
  }
}

export default function App() {
  // Al recargar se vuelve a la misma vista (la sesión se recupera del JWT guardado).
  const [webView, setWebView] = useState<WebView>(readSavedView);
  // Sin sesión hasta iniciarla en W2: la Consola y el Estudio la exigen.
  const [sessionUser, setSessionUser] = useState<SessionUser | null>(null);
  const [restoringSession, setRestoringSession] = useState(() => Boolean(getSessionToken()));

  // HU-03: si hay un JWT guardado, recupera el usuario con GET /api/auth/me.
  useEffect(() => {
    if (!getSessionToken()) return;
    let cancelled = false;
    fetchCurrentUser()
      .then(({ user, mangala_profile }) => {
        if (cancelled) return;
        setSessionUser({
          username: user.username,
          email: user.email,
          fullName: user.full_name || "Usuario MangaLa",
          role: user.role,
          penName: mangala_profile?.pen_name || undefined,
          countryCode: user.country_code || "HN",
        });
      })
      .catch(() => {
        // Token vencido o inválido: se pide iniciar sesión de nuevo.
        if (!cancelled) clearSessionToken();
      })
      .finally(() => {
        if (!cancelled) setRestoringSession(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);
  const [mobilePreviewModal, setMobilePreviewModal] = useState<MobileView | null>(null);
  const [showDownloadAppModal, setShowDownloadAppModal] = useState(false);
  const [toast] = useState("");
  const [tokens, setTokens] = useState(250);
  const [checkoutCategory, setCheckoutCategory] = useState<"tokens" | "presale" | "pass">("tokens");

  const goWeb = (view: WebView) => {
    setMobilePreviewModal(null);
    setWebView(view);
    try {
      sessionStorage.setItem(VIEW_KEY, view);
    } catch {
      // Sin almacenamiento: al recargar se vuelve a la portada.
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const goMobilePreview = (view: MobileView) => {
    setMobilePreviewModal(view);
  };

  const openCheckout = (category: "tokens" | "presale" | "pass") => {
    setCheckoutCategory(category);
    setMobilePreviewModal("M10");
  };

  const logout = () => {
    clearSessionToken();
    setSessionUser(null);
    goWeb("W1");
  };

  const isSuperAdminView =
    webView === "SA1" ||
    webView === "SA2" ||
    webView === "SA3" ||
    webView === "SA4" ||
    webView === "SA5";
  const isStudioView = ["W2P", "W3", "W4", "W5A", "W6", "W7"].includes(webView);
  // Guardia de rol: SA1–SA5 solo para SUPERADMIN y el Estudio solo con sesión.
  // (El backend vuelve a validar el JWT con get_current_superadmin.)
  // HU-04: con sesión pero sin perfil Mangala, el Estudio pide activarlo en W2.
  const needsActivation =
    isStudioView && !!sessionUser && sessionUser.role !== "SUPERADMIN" && !sessionUser.penName;
  const needsLogin =
    (isSuperAdminView && sessionUser?.role !== "SUPERADMIN") ||
    (isStudioView && !sessionUser) ||
    needsActivation;
  const view: WebView = needsLogin ? "W2" : webView;

  if (needsLogin && restoringSession) {
    return (
      <div className="app-root web-only-root">
        <div className="web-shell session-restoring" role="status" aria-live="polite">
          Recuperando tu sesión…
        </div>
      </div>
    );
  }

  return (
    <div className="app-root web-only-root">
      <div className="web-shell">
        {view === "W1" && (
          <W1 goMobile={() => setShowDownloadAppModal(true)} go={goWeb} />
        )}
        {view === "W2" && (
          <WebLogin
            key={needsActivation ? "activate" : "login"}
            onBack={() => goWeb("W1")}
            activationUser={needsActivation ? sessionUser : null}
            onCancelActivation={() => goWeb("W1")}
            notice={
              needsLogin && isSuperAdminView
                ? sessionUser
                  ? `La Consola SuperAdmin es solo para administradores. @${sessionUser.username} no tiene ese rol.`
                  : "Inicia sesión con una cuenta SuperAdmin para abrir la Consola."
                : needsLogin && !needsActivation
                  ? "Inicia sesión para entrar al Mangala Web Studio."
                  : undefined
            }
            onLoginSuccess={(user, target) => {
              setSessionUser(user);
              // Un Mangala que pidió la Consola entra a su Estudio.
              goWeb(target === "SA1" && user.role !== "SUPERADMIN" ? "W3" : target);
            }}
          />
        )}
        {isSuperAdminView && sessionUser && view !== "W2" && (
          <SuperAdminConsole
            activeTab={webView as SuperAdminTab}
            setActiveTab={(tab) => goWeb(tab)}
            sessionUser={sessionUser}
            onLogout={logout}
            onOpenStudio={() => goWeb("W3")}
          />
        )}
        <StudioSession.Provider
          value={{
            user: sessionUser,
            logout,
            updateUser: (patch) => setSessionUser((prev) => (prev ? { ...prev, ...patch } : prev)),
          }}
        >
        {view === "W2P" && <W2P go={goWeb} />}
        {view === "W3" && <W3 go={goWeb} />}
        {view === "W4" && <W4 go={goWeb} />}
        {view === "W5A" && (
          <W5 go={goWeb} goMobile={() => goMobilePreview("M4")} />
        )}
        {view === "W6" && <W6 go={goWeb} />}
        {view === "W7" && (
          <W7 go={goWeb} goMobile={() => goMobilePreview("M9")} />
        )}
        </StudioSession.Provider>
      </div>

      {showDownloadAppModal && (
        <div
          className="modal-backdrop"
          onClick={() => setShowDownloadAppModal(false)}
        >
          <div
            className="card publish-modal"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="success-ring">
              <Icon name="phone" size={34} />
            </div>
            <Badge tone="gold">APP MÓVIL LECTOR · REACT NATIVE (EXPO)</Badge>
            <h2>Descarga MangaLa en tu Celular</h2>
            <p>
              La experiencia de lectura inmersiva, desbloqueo con Tokens y voto
              Proof-of-Read vive en nuestra App Móvil oficial en la carpeta{" "}
              <code>/mobile</code> (React Native + Expo para iOS y Android).
            </p>
            <div
              style={{
                display: "flex",
                justifyContent: "center",
                margin: "18px 0",
              }}
            >
              <div className="qr-card" style={{ maxWidth: "320px" }}>
                <QR />
                <span>
                  <b>Escanea con Expo Go / Cámara</b>
                  Disponible para iOS y Android · 100% libre de anuncios
                </span>
              </div>
            </div>
            <div className="modal-actions">
              <Button onClick={() => setShowDownloadAppModal(false)}>
                Cerrar
              </Button>
              <Button
                primary
                onClick={() => {
                  setShowDownloadAppModal(false);
                  goWeb("W2");
                }}
              >
                Soy Autor · Ir al Mangala Web Studio →
              </Button>
            </div>
          </div>
        </div>
      )}

      {mobilePreviewModal && (
        <div
          className="modal-backdrop"
          onClick={() => setMobilePreviewModal(null)}
        >
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: "12px",
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                width: "390px",
                background: "#0a1f1c",
                padding: "8px 14px",
                borderRadius: "12px",
                border: "1px solid #367a70",
              }}
            >
              <span style={{ fontSize: "12px", color: "#5cc4a4" }}>
                Simulador en Vivo · Vista Lector Móvil
              </span>
              <Button onClick={() => setMobilePreviewModal(null)}>
                × Volver al Web Studio
              </Button>
            </div>
            <div className="phone-shell">
              {mobilePreviewModal === "M1" && <M1 go={goMobilePreview} />}
              {mobilePreviewModal === "M2" && (
                <M2 go={goMobilePreview} tokens={tokens} />
              )}
              {mobilePreviewModal === "M3" && <M3 go={goMobilePreview} />}
              {mobilePreviewModal === "M4" && (
                <M4
                  go={goMobilePreview}
                  tokens={tokens}
                  setTokens={setTokens}
                  onCheckout={openCheckout}
                />
              )}
              {mobilePreviewModal === "M5A" && <M5 go={goMobilePreview} />}
              {mobilePreviewModal === "M6" && (
                <M6
                  go={goMobilePreview}
                  tokens={tokens}
                  setTokens={setTokens}
                />
              )}
              {mobilePreviewModal === "M10" && (
                <M10
                  go={goMobilePreview}
                  tokens={tokens}
                  setTokens={setTokens}
                  initialCategory={checkoutCategory}
                />
              )}
              {mobilePreviewModal === "M7" && <M7 go={goMobilePreview} />}
              {mobilePreviewModal === "M8" && <M8 go={goMobilePreview} />}
              {mobilePreviewModal === "M9" && <M9 go={goMobilePreview} />}
              {mobilePreviewModal === "M11" && (
                <M11
                  go={goMobilePreview}
                  tokens={tokens}
                  setTokens={setTokens}
                />
              )}
            </div>
          </div>
        </div>
      )}

      {toast && (
        <div className="global-toast">
          <Icon name="check" />
          {toast}
        </div>
      )}
    </div>
  );
}
