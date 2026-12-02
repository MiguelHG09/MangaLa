/**
 * W1 · Landing pública — HU-10 (HU-01.1, HU-01.2, HU-01.3).
 * - HU-01.1: botón de descarga de la App según el dispositivo (en celular se oculta el QR y se prioriza
 *   la tienda de su sistema; en escritorio se destaca un QR real que abre la descarga en el celular).
 * - HU-01.2: Top 5 por liga del Torneo Mensual en vivo (GET /api/public/tournament/top), cuenta regresiva
 *   sincronizada con la hora del servidor, preventas físicas en vivo y vista previa de las primeras
 *   3 páginas o párrafos con candado y QR para seguir leyendo y votar en la App.
 * - HU-01.3: sección para autores con sus 3 ventajas y acceso al Mangala Web Studio (W2, /studio/login).
 *
 * Enlaces de las tiendas: se configuran en Cloudflare (variables de build) cuando la App esté publicada:
 *   VITE_APP_ANDROID_URL · VITE_APP_IOS_URL · VITE_APP_APK_URL
 * Mientras no existan, la landing dice honestamente que la App está en beta.
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiError } from "../api/client";
import { Badge, Balam, Button, Cover, Icon, Logo } from "../components/ui";
import { lempiras, rememberHnlRate } from "../components/money";
import {
  fetchPublicPresales,
  fetchTournamentTop,
  fetchWorkPreview,
  parseUtc,
  type PublicPresale,
  type PublicWorkCard,
  type TournamentTop,
  type WorkPreview,
} from "./landingApi";
import { QRCode } from "./QRCode";
import type { WebView } from "./StudioViews";

const SITE = "https://mangala.miguelhg09.workers.dev";
/** Página que abre el QR: la landing con el modal de descarga abierto. */
export const DOWNLOAD_PAGE = `${SITE}/?descargar=1`;

const STORE = {
  android: (import.meta.env.VITE_APP_ANDROID_URL as string | undefined) || "",
  ios: (import.meta.env.VITE_APP_IOS_URL as string | undefined) || "",
  apk: (import.meta.env.VITE_APP_APK_URL as string | undefined) || "",
};
const LEAGUE_LABEL: Record<string, string> = {
  NOVATOS: "Liga Novatos",
  SERIALIZADOS: "Liga Serializados",
  ABIERTA: "Liga Abierta",
};
const FORMAT_LABEL: Record<string, string> = {
  MANGA_COMIC: "Manga",
  WEBTOON_VERTICAL: "Webtoon",
  NOVELA_LIGERA: "Novela ligera",
  ONE_SHOT: "One-shot",
};

type Platform = "android" | "ios" | "desktop";

/** HU-01.1 DoD-2: detecta el sistema por el User-Agent del navegador. */
export function detectPlatform(): Platform {
  if (typeof navigator === "undefined") return "desktop";
  const ua = navigator.userAgent;
  if (/android/i.test(ua)) return "android";
  if (/iphone|ipad|ipod/i.test(ua) || (/macintosh/i.test(ua) && navigator.maxTouchPoints > 1)) return "ios";
  return "desktop";
}

function describe(error: unknown) {
  if (error instanceof ApiError) return error.message;
  return "No pudimos conectar con MangaLa. Inténtalo de nuevo en unos segundos.";
}

// ---------------------------------------------------------------------------
// Piezas pequeñas
// ---------------------------------------------------------------------------
function WorkThumb({ work }: { work: PublicWorkCard }) {
  const [broken, setBroken] = useState(false);
  return (
    <div className={`work-thumb${work.is_plus16 ? " plus16" : ""}`}>
      {work.cover_url && !broken ? (
        <img src={work.cover_url} alt={`Portada de ${work.title}`} loading="lazy" onError={() => setBroken(true)} />
      ) : (
        <Cover title={work.title} small />
      )}
      {work.is_plus16 && <span className="age-badge">+16</span>}
    </div>
  );
}

function Countdown({ endsAt, offsetMs }: { endsAt: string; offsetMs: number }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, []);
  const left = Math.max(0, parseUtc(endsAt) - (now + offsetMs));
  if (!Number.isFinite(left)) return null;
  const parts: [number, string][] = [
    [Math.floor(left / 86_400_000), "días"],
    [Math.floor(left / 3_600_000) % 24, "horas"],
    [Math.floor(left / 60_000) % 60, "min"],
    [Math.floor(left / 1000) % 60, "seg"],
  ];
  return (
    <div className="countdown" aria-label="Tiempo para el cierre del torneo">
      {left === 0 ? (
        <b>Cerrado · auditando ganadores</b>
      ) : (
        parts.map(([n, label]) => (
          <span key={label}>
            <b>{String(n).padStart(2, "0")}</b>
            <small>{label}</small>
          </span>
        ))
      )}
    </div>
  );
}

/** Enlaces a las tiendas, con la del sistema del visitante primero. */
function StoreLinks({ platform }: { platform: Platform }) {
  const links = [
    { key: "android", label: "Google Play", href: STORE.android },
    { key: "ios", label: "App Store", href: STORE.ios },
    { key: "apk", label: "Descargar APK (Android)", href: STORE.apk },
  ].filter((l) => l.href);
  if (links.length === 0) {
    return (
      <p className="beta-note">
        <Icon name="phone" size={14} />
        <span>
          La App móvil está en <b>beta cerrada</b>: muy pronto en Google Play y App Store.
        </span>
      </p>
    );
  }
  const first = platform === "desktop" ? null : platform;
  links.sort((a, b) => Number(b.key === first) - Number(a.key === first));
  return (
    <div className="store-links">
      {links.map((l, i) => (
        <a key={l.key} className={`store-link${i === 0 ? " primary" : ""}`} href={l.href} target="_blank" rel="noopener noreferrer">
          {l.label} →
        </a>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Modal de descarga (HU-01.1)
// ---------------------------------------------------------------------------
export function DownloadAppModal({ onClose, onAuthor }: { onClose: () => void; onAuthor: () => void }) {
  const platform = useMemo(detectPlatform, []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="card publish-modal" role="dialog" aria-modal="true" aria-labelledby="download-title" onClick={(e) => e.stopPropagation()}>
        <div className="success-ring">
          <Icon name="phone" size={34} />
        </div>
        <Badge tone="gold">APP MÓVIL PARA LECTORES · iOS Y ANDROID</Badge>
        <h2 id="download-title">Descarga MangaLa en tu celular</h2>
        <p>Lee, desbloquea estrenos y vota con lectura verificada (Proof-of-Read) desde la App. Sin anuncios.</p>
        {platform === "desktop" && (
          <div className="download-qr">
            <QRCode value={DOWNLOAD_PAGE} size={168} label="Abrir la descarga de MangaLa en tu celular" />
            <span>Escanéalo con la cámara de tu celular para abrir esta descarga allí.</span>
          </div>
        )}
        <StoreLinks platform={platform} />
        <div className="modal-actions">
          <Button onClick={onClose}>Cerrar</Button>
          <Button primary onClick={onAuthor}>
            Soy autor · Ir al Mangala Web Studio →
          </Button>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Modal de vista previa (HU-01.2 DoD-3)
// ---------------------------------------------------------------------------
function PreviewModal({ workId, platform, onClose }: { workId: number; platform: Platform; onClose: () => void }) {
  const [preview, setPreview] = useState<WorkPreview | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    fetchWorkPreview(workId)
      .then((p) => !cancelled && setPreview(p))
      .catch((e) => !cancelled && setError(describe(e)));
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => {
      cancelled = true;
      window.removeEventListener("keydown", onKey);
    };
  }, [workId, onClose]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="card preview-modal" role="dialog" aria-modal="true" aria-label="Vista previa de la obra" onClick={(e) => e.stopPropagation()}>
        <button className="preview-close" onClick={onClose} aria-label="Cerrar vista previa">
          ×
        </button>
        {error && <p className="block-muted">{error}</p>}
        {!preview && !error && <p className="block-muted">Cargando la vista previa…</p>}
        {preview && (
          <>
            <div className="preview-head">
              <WorkThumb work={preview.work} />
              <div>
                <Badge tone="gold">
                  {FORMAT_LABEL[preview.work.format] ?? preview.work.format}
                  {preview.chapter ? ` · Cap. ${preview.chapter.number}: ${preview.chapter.title}` : ""}
                </Badge>
                <h2>{preview.work.title}</h2>
                <p>
                  {preview.work.author.pen_name}
                  {preview.work.author.country_code ? ` [${preview.work.author.country_code}]` : ""}
                </p>
                {preview.work.synopsis && <p className="preview-synopsis">{preview.work.synopsis}</p>}
              </div>
            </div>

            {preview.age_gate ? (
              <div className="preview-gate">
                <Icon name="lock" size={22} />
                <p>
                  <b>Obra para mayores de 16 años.</b> Ábrela en la App con tu cuenta: MangaLa verifica la edad al
                  registrarte.
                </p>
              </div>
            ) : preview.pages.length > 0 ? (
              <div className="preview-pages">
                {preview.pages.map((p) => (
                  <img key={p.number} src={p.url} width={p.width} height={p.height} loading="lazy" alt={`Página ${p.number}`} />
                ))}
              </div>
            ) : preview.paragraphs.length > 0 ? (
              <div className="preview-text">
                {preview.paragraphs.map((t, i) => (
                  <p key={i}>{t}</p>
                ))}
              </div>
            ) : (
              <p className="block-muted">Esta obra aún no tiene capítulos publicados.</p>
            )}

            <div className="preview-lock">
              <div>
                <b>
                  <Icon name="lock" size={15} /> Sigue leyendo y vota en la App
                </b>
                <span>
                  Tu voto cuenta solo si lees de verdad (Proof-of-Read). Los capítulos 1 a 3 son gratis.
                </span>
                {platform !== "desktop" && (
                  <a className="store-link primary" href={preview.app_deep_link}>
                    Abrir en la App →
                  </a>
                )}
                <StoreLinks platform={platform} />
              </div>
              {platform === "desktop" && (
                <QRCode value={preview.download_url} size={132} label="Seguir leyendo en la App de MangaLa" />
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// W1
// ---------------------------------------------------------------------------
export function W1({ goMobile, go }: { goMobile: () => void; go: (v: WebView) => void }) {
  const platform = useMemo(detectPlatform, []);
  const [top, setTop] = useState<TournamentTop | null>(null);
  const [presales, setPresales] = useState<PublicPresale[] | null>(null);
  const [offsetMs, setOffsetMs] = useState(0);
  const [error, setError] = useState("");
  const [league, setLeague] = useState<string | null>(null);
  const [previewId, setPreviewId] = useState<number | null>(null);

  const load = useCallback(async () => {
    try {
      const [t, p] = await Promise.all([fetchTournamentTop(), fetchPublicPresales()]);
      setOffsetMs(parseUtc(t.server_time) - Date.now());
      setTop(t);
      rememberHnlRate(p.hnl_rate);
      setPresales(p.presales);
      setError("");
      setLeague((prev) => (prev && t.leagues.some((l) => l.league === prev) ? prev : t.leagues[0]?.league ?? null));
    } catch (e) {
      setError(describe(e));
    }
  }, []);

  useEffect(() => {
    void load();
    const id = window.setInterval(() => void load(), 60_000); // "en vivo": se refresca cada minuto
    return () => window.clearInterval(id);
  }, [load]);

  const current = top?.leagues.find((l) => l.league === league) ?? null;
  const closePreview = useCallback(() => setPreviewId(null), []);

  return (
    <div className="web-page landing">
      <header className="web-nav">
        <div className="web-logo">
          <Balam size={42} />
          <Logo />
          <Badge tone="dark">Centroamérica</Badge>
        </div>
        <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
          <Button onClick={() => go("W2")}>Mangala Studio →</Button>
        </div>
      </header>
      <main>
        <section className="landing-hero">
          <div className="hero-copy">
            <Badge tone="gold">PLATAFORMA CENTROAMERICANA · 100% ORIGINAL · CERO PUBLICIDAD</Badge>
            <p className="overline">HISTORIAS NUESTRAS. LECTURAS QUE CUENTAN.</p>
            <h1>
              El manga que nace aquí.
              <br />
              <em>De la pantalla al papel.</em>
            </h1>
            <p className="lead">
              Lee mangas y novelas ligeras originales en español, valida tu voto con lectura real y lleva a las obras
              ganadoras directo a imprenta.
            </p>
            <div className="reader-conversion">
              <Button primary onClick={goMobile}>
                Descargar App para Lectores{" "}
                <span>{platform === "android" ? "Android →" : platform === "ios" ? "iPhone →" : "iOS / Android →"}</span>
              </Button>
              {platform === "desktop" && (
                <div className="qr-card">
                  <QRCode value={DOWNLOAD_PAGE} size={96} label="Abrir la descarga de MangaLa en tu celular" />
                  <span>
                    <b>Desde tu celular</b>Escanea con la cámara para descargar la App
                  </span>
                </div>
              )}
            </div>
            <div className="trust-row">
              <span>
                <Icon name="shield" /> Proof-of-Read auditado
              </span>
              <span>
                <Icon name="book" /> Obras 100% originales
              </span>
              <span>
                <Icon name="lock" /> Preventa en Escrow
              </span>
            </div>
          </div>

          <div className="live-showcase landing-live">
            <div className="showcase-head">
              <div>
                <small>{top ? `EN VIVO · ${top.phase.label.toUpperCase()}` : "TORNEO MENSUAL"}</small>
                <h2>Torneo Mensual</h2>
              </div>
              {top && <Badge>En vivo</Badge>}
            </div>

            {error && !top && (
              <div className="landing-error">
                <p>{error}</p>
                <Button onClick={() => void load()}>Reintentar</Button>
              </div>
            )}
            {!top && !error && <p className="block-muted">Cargando el ranking…</p>}

            {top && top.leagues.length === 0 && <p className="block-muted">No hay un torneo activo en este momento.</p>}

            {top && top.leagues.length > 0 && (
              <>
                <div className="league-tabs" role="tablist" aria-label="Ligas del torneo">
                  {top.leagues.map((l) => (
                    <button
                      key={l.league}
                      role="tab"
                      aria-selected={l.league === league}
                      className={l.league === league ? "active" : ""}
                      onClick={() => setLeague(l.league)}
                    >
                      {LEAGUE_LABEL[l.league] ?? l.league}
                    </button>
                  ))}
                </div>
                {current && (
                  <>
                    <div className="league-meta">
                      <small>Cierra en</small>
                      <Countdown endsAt={current.ends_at} offsetMs={offsetMs} />
                    </div>
                    {current.top.length === 0 ? (
                      <p className="block-muted">Aún no hay obras inscritas en esta liga.</p>
                    ) : (
                      <ol className="top-list">
                        {current.top.map((row) => (
                          <li key={row.work.id}>
                            <button onClick={() => setPreviewId(row.work.id)} aria-label={`Vista previa de ${row.work.title}`}>
                              <span className="top-rank">#{row.rank}</span>
                              <WorkThumb work={row.work} />
                              <span className="top-info">
                                <b>{row.work.title}</b>
                                <small>
                                  {row.work.author.pen_name}
                                  {row.work.author.country_code ? ` [${row.work.author.country_code}]` : ""} ·{" "}
                                  {FORMAT_LABEL[row.work.format] ?? row.work.format}
                                </small>
                              </span>
                              <span className="top-stats">
                                <span title="Calificación promedio">
                                  <Icon name="star" size={13} /> {row.rating_avg != null ? row.rating_avg.toFixed(1) : "—"}
                                </span>
                                <span title="Retención de lectura">{Math.round(row.retention_rate)}% ret.</span>
                                <b title="Puntaje oficial del torneo">{row.final_score.toFixed(1)} pts</b>
                              </span>
                            </button>
                          </li>
                        ))}
                      </ol>
                    )}
                  </>
                )}
              </>
            )}
            <div className="showcase-foot">
              <Icon name="shield" />
              <span>Ranking por lectura real: 40% votos verificados · 35% retención · 15% estrellas · 10% editorial.</span>
            </div>
          </div>
        </section>

        <section className="landing-presales" aria-labelledby="presales-title">
          <div className="creator-title">
            <small>BALAM ESCROW · DE LA PANTALLA AL PAPEL</small>
            <h2 id="presales-title">Preventas de tomos físicos</h2>
            <p>Si la campaña no llega a la meta, se devuelve el 100% de tu pago.</p>
          </div>
          {presales === null ? (
            <p className="block-muted">{error ? "No disponible por ahora." : "Cargando preventas…"}</p>
          ) : presales.length === 0 ? (
            <p className="block-muted">No hay preventas abiertas en este momento.</p>
          ) : (
            <div className="presale-grid">
              {presales.map((c) => {
                const days = c.closes_at ? Math.max(0, Math.ceil((parseUtc(c.closes_at) - (Date.now() + offsetMs)) / 86_400_000)) : null;
                return (
                  <article className="card presale-card" key={c.id}>
                    <WorkThumb work={c.work} />
                    <div>
                      <Badge tone={c.escrow_status === "IN_PRINTING" ? "jade" : "gold"}>
                        {c.escrow_status === "IN_PRINTING" ? "META ALCANZADA · EN IMPRENTA" : "PREVENTA ABIERTA"}
                      </Badge>
                      <h3>{c.work.title}</h3>
                      <p>{c.edition_title}</p>
                      <div className="show-progress">
                        <span>
                          <b>
                            {c.reserved_copies}/{c.goal_copies} copias
                          </b>
                          <b>{c.progress_pct}%</b>
                        </span>
                        <div
                          className="progress gold"
                          role="progressbar"
                          aria-valuenow={c.reserved_copies}
                          aria-valuemin={0}
                          aria-valuemax={c.goal_copies}
                          aria-label={`Copias reservadas de ${c.work.title}`}
                        >
                          <i style={{ width: `${c.progress_pct}%` }} />
                        </div>
                        <small>
                          {lempiras(c.unit_price_usd)} por copia
                          {days !== null && c.escrow_status !== "IN_PRINTING" ? ` · cierra en ${days} ${days === 1 ? "día" : "días"}` : ""}
                        </small>
                      </div>
                      {c.escrow_status !== "IN_PRINTING" && <Button onClick={goMobile}>Reservar desde la App →</Button>}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </section>

        <section className="creator-section">
          <div className="creator-title">
            <small>PARA QUIENES CREAN</small>
            <h2>¿Eres Mangala o Escritor de Novelas Ligeras?</h2>
            <p>Publica, mide el impacto real de tus capítulos y convierte a tus lectores en el primer tiraje de tu obra.</p>
          </div>
          <div className="benefit-grid">
            <article>
              <span>01</span>
              <h3>Visibilidad desde el día uno</h3>
              <p>Compites en la Liga Novatos contra autores que empiezan como tú, con boost de 48 h en cada estreno.</p>
            </article>
            <article>
              <span>02</span>
              <h3>Cobros locales del 70% al 90%</h3>
              <p>70% neto de capítulos y tomos, 90% de propinas y preventas. Retiras a tu banco o billetera local.</p>
            </article>
            <article>
              <span>03</span>
              <h3>Tu obra impresa</h3>
              <p>Las obras ganadoras abren preventa física: con 100 copias reservadas, va a imprenta.</p>
            </article>
          </div>
          <Button onClick={() => go("W2")}>Publicar mi obra en Mangala Studio →</Button>
        </section>
      </main>
      <footer className="web-footer">
        <div>
          <Logo compact />
          <span>El manga que nace aquí.</span>
        </div>
        <button onClick={() => go("W2")}>Acceso Mangalas →</button>
        <button onClick={() => go("SA1")}>Administración</button>
        <span>Hecho en Honduras para Centroamérica.</span>
      </footer>

      {previewId !== null && <PreviewModal workId={previewId} platform={platform} onClose={closePreview} />}
    </div>
  );
}
