#!/usr/bin/env bash
# ==============================================================================
# Auto-Deploy Daemon para Raspberry Pi 8GB — MangaLa
# Revisa si hay nuevos commits en origin/main y actualiza el contenedor FastAPI
# sin que ningún integrante tenga que entrar por terminal a la Raspberry Pi.
# ==============================================================================
set -euo pipefail

REPO_DIR="${HOME}/MangaLa"
cd "${REPO_DIR}"

git fetch origin main --quiet
LOCAL_HASH=$(git rev-parse HEAD)
REMOTE_HASH=$(git rev-parse origin/main)

if [ "${LOCAL_HASH}" != "${REMOTE_HASH}" ]; then
  echo "[MangaLa AutoDeploy] Nuevo commit detectado (${REMOTE_HASH}). Actualizando contenedores..."
  git pull origin main --ff-only
  docker compose up -d --build backend
  echo "[MangaLa AutoDeploy] Backend FastAPI actualizado con éxito."
fi
