#!/usr/bin/env bash
# ==============================================================================
# Instalación Inicial Zero-Touch en Raspberry Pi OS (64-bit, 8GB RAM) — MangaLa
# Ejecuta este script UNA SOLA VEZ en la terminal de tu Raspberry Pi.
# ==============================================================================
set -euo pipefail

echo "=== [1/4] Verificando Docker y Docker Compose en el Raspberry Pi ==="
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
  sudo usermod -aG docker "$USER"
fi

echo "=== [2/4] Levantando PostgreSQL 16 + FastAPI Backend + Adminer ==="
cd "${HOME}/MangaLa"
chmod +x scripts/autodeploy-rpi.sh
docker compose up -d --build

echo "=== [3/4] Configurando Auto-Deploy cada 60 segundos desde GitHub (main) ==="
CRON_JOB="* * * * * ${HOME}/MangaLa/scripts/autodeploy-rpi.sh >> ${HOME}/mangala-autodeploy.log 2>&1"
(crontab -l 2>/dev/null | grep -v "autodeploy-rpi.sh" || true; echo "${CRON_JOB}") | crontab -

echo "=== [4/4] Listo. Estado actual de contenedores: ==="
docker compose ps
echo "FastAPI Swagger UI disponible en: http://localhost:8000/docs"
echo "Visor de tablas PostgreSQL (Adminer) en: http://localhost:8080"
