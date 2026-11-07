#!/usr/bin/env bash
# ==============================================================================
# Instalación Inicial Zero-Touch en Raspberry Pi OS (64-bit, 8GB RAM) — MangaLa
# Detecta automáticamente ~/proyectos/MangaLa y usa puertos exclusivos (8090/5439/8091)
# para no chocar con otros proyectos ni túneles en MiguelPi.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_DIR}"

echo "=== [1/4] Directorio del proyecto detectado: ${REPO_DIR} ==="
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
  sudo usermod -aG docker "$USER"
fi

# Ignorar cambios de permisos chmod y guardar credenciales de Git
git config core.fileMode false
git config credential.helper store

echo "=== [2/4] Levantando PostgreSQL 16 (5439) + FastAPI (8090) + Adminer (8091) ==="
chmod +x "${REPO_DIR}/scripts/autodeploy-rpi.sh"
docker compose up -d --build

echo "=== [3/4] Configurando Auto-Deploy cada 60 segundos desde GitHub (main) ==="
CRON_JOB="* * * * * ${REPO_DIR}/scripts/autodeploy-rpi.sh >> ${HOME}/mangala-autodeploy.log 2>&1"
(crontab -l 2>/dev/null | grep -v "autodeploy-rpi.sh" || true; echo "${CRON_JOB}") | crontab -

echo "=== [4/4] Verificando contenedores activos de MangaLa ==="
docker compose ps
echo ""
echo "-> Backend FastAPI escuchando en: http://localhost:8090/api/health"
echo "-> Swagger UI interactivo en:     http://localhost:8090/docs"
echo "-> Adminer (PostgreSQL UI) en:    http://localhost:8091"
