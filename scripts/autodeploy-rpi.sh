#!/usr/bin/env bash
# ==============================================================================
# Auto-Deploy Daemon para Raspberry Pi 8GB — MangaLa
# Detecta automáticamente la ruta del repositorio (ej. ~/proyectos/MangaLa)
# Revisa si hay nuevos commits en origin/main y actualiza el contenedor FastAPI.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_DIR}"

git config core.fileMode false
git fetch origin main --quiet
LOCAL_HASH=$(git rev-parse HEAD)
REMOTE_HASH=$(git rev-parse origin/main)

if [ "${LOCAL_HASH}" != "${REMOTE_HASH}" ]; then
  echo "[$(date -Is)] [MangaLa AutoDeploy] Nuevo commit detectado (${REMOTE_HASH}). Actualizando..."
  git reset --hard origin/main
  chmod +x "${REPO_DIR}/scripts/setup-rpi.sh" "${REPO_DIR}/scripts/autodeploy-rpi.sh"
  docker compose up -d --build backend
  echo "[$(date -Is)] [MangaLa AutoDeploy] Contenedor mangala_backend actualizado en puerto 8090."
fi
