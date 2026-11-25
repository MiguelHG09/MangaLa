import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import path from 'node:path'

// Configuración de Vite del Frontend Web de MangaLa (W1–W7 + SA1–SA5) — https://vitejs.dev/config/
// El título, la descripción y el ícono de la página están directamente en index.html.
export default defineConfig(({ mode }) => {
  // En desarrollo, /api y /media se reenvían al Worker público (que llega al Raspberry Pi).
  // Para usar tu backend local de Docker, define MANGALA_API_PROXY=http://localhost:8090 en .env.
  const env = loadEnv(mode, process.cwd(), '')
  const apiProxyTarget = env.MANGALA_API_PROXY || 'https://mangala.miguelhg09.workers.dev'
  const apiProxy = {
    '/api': { target: apiProxyTarget, changeOrigin: true, secure: true },
    '/media': { target: apiProxyTarget, changeOrigin: true, secure: true },
  }
  const port = parseInt(process.env.PORT || '8443')

  return {
    plugins: [react(), tailwindcss()],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, './src'),
      },
    },
    server: { host: '0.0.0.0', port, strictPort: true, proxy: apiProxy },
    preview: { host: '0.0.0.0', port, proxy: apiProxy },
  }
})
