/**
 * Worker de MangaLa en Cloudflare — https://mangala.miguelhg09.workers.dev
 *
 *  - /api/*   y /media/*  -> se reenvían al backend FastAPI del Raspberry Pi a través de
 *                            Workers VPC (Cloudflare Tunnel privado). El RPi no tiene URL
 *                            pública propia: solo este Worker puede llegar a él.
 *  - Todo lo demás         -> archivos estáticos del Web Studio (React + Vite, carpeta dist/).
 *
 * La misma URL la usan el Web Studio (mismo dominio, sin CORS) y la App Móvil (Expo Go).
 */

interface Env {
  /** Archivos estáticos de dist/ (configurado en wrangler.jsonc > assets.binding). */
  ASSETS: { fetch(request: Request): Promise<Response> };
  /** Servicio de Workers VPC que apunta a 127.0.0.1:8090 dentro del Raspberry Pi. */
  MANGALA_API: { fetch(request: Request): Promise<Response> };
}

/** Dirección del backend vista desde el túnel (cloudflared corre en el propio RPi). */
const ORIGEN_RPI = "http://127.0.0.1:8090";
const RUTAS_BACKEND = ["/api/", "/media/"];

function esRutaBackend(pathname: string): boolean {
  return RUTAS_BACKEND.some((prefijo) => pathname.startsWith(prefijo));
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (!esRutaBackend(url.pathname)) {
      return env.ASSETS.fetch(request);
    }

    const destino = new URL(url.pathname + url.search, ORIGEN_RPI);
    const peticion = new Request(destino.toString(), request);
    peticion.headers.set("X-Forwarded-Host", url.host);
    peticion.headers.set("X-Forwarded-Proto", "https");
    // IP real del visitante para el antifraude del torneo (HU-23). CF-Connecting-IP lo pone Cloudflare y el
    // cliente no lo puede falsificar; X-Real-IP se sobrescribe siempre para que nadie lo mande inventado.
    peticion.headers.set("X-Real-IP", request.headers.get("CF-Connecting-IP") ?? "");

    let respuesta: Response;
    try {
      respuesta = await env.MANGALA_API.fetch(peticion);
    } catch {
      return Response.json(
        {
          detail:
            "El servidor de MangaLa (Raspberry Pi) no está disponible en este momento. Inténtalo de nuevo en unos minutos.",
        },
        { status: 503, headers: { "Retry-After": "30" } },
      );
    }

    // FastAPI arma redirecciones (p. ej. barra final) con la dirección interna del RPi:
    // se reescriben a la URL pública para no filtrar 127.0.0.1 ni romper la navegación.
    const ubicacion = respuesta.headers.get("Location");
    if (ubicacion && ubicacion.startsWith(ORIGEN_RPI)) {
      const corregida = new Response(respuesta.body, respuesta);
      corregida.headers.set("Location", url.origin + ubicacion.slice(ORIGEN_RPI.length));
      return corregida;
    }
    return respuesta;
  },
};
