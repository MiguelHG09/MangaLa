#!/usr/bin/env bash
# ==============================================================================
# Auto-Deploy Ultraligero para Raspberry Pi 8GB — MangaLa
# - Si solo cambiaron archivos .py en backend/app/, hace git reset --hard y
#   Uvicorn (--reload) recarga en 0.5s SIN reconstruir Docker.
# - Solo reconstruye Docker si cambió requirements.txt o Dockerfile.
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
  CHANGED_FILES=$(git diff --name-only "${LOCAL_HASH}" "${REMOTE_HASH}")
  echo "[$(date -Is)] [MangaLa AutoDeploy] Nuevo commit (${REMOTE_HASH}). Actualizando archivos..."
  git reset --hard origin/main

  if echo "${CHANGED_FILES}" | grep -qE "backend/(requirements\.txt|Dockerfile)|docker-compose\.yml"; then
    echo "[$(date -Is)] [MangaLa AutoDeploy] Cambios en dependencias/Docker detectados. Reconstruyendo contenedor..."
    docker compose up -d --build backend
  else
    echo "[$(date -Is)] [MangaLa AutoDeploy] Hot-reload instantáneo aplicado por Uvicorn (--reload) sin reconstruir Docker."
  fi
fi
