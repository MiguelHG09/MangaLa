#!/usr/bin/env bash
# ==============================================================================
# Auto-despliegue del backend en el Raspberry Pi — MangaLa
#
# Lo ejecutan:
#   - systemd (mangala-autodeploy.path) cuando el webhook firmado de GitHub deja
#     el archivo .deploy/solicitud  -> despliegue en segundos.
#   - cron cada 5 minutos como respaldo.
#
# - Si solo cambió código Python en backend/app/, basta con git reset: Uvicorn (--reload)
#   recarga sin reconstruir Docker.
# - Si cambió requirements.txt, el Dockerfile o docker-compose.yml, reconstruye.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_DIR}"
mkdir -p .deploy

# Evita dos despliegues simultáneos (systemd + cron).
exec 9>"${REPO_DIR}/.deploy/.candado"
if ! flock -n 9; then
  echo "[$(date -Is)] [MangaLa AutoDeploy] Ya hay un despliegue en curso; se omite."
  exit 0
fi

# Consumir la solicitud del webhook (si existe) para que systemd no vuelva a dispararse.
rm -f "${REPO_DIR}/.deploy/solicitud"

git config core.fileMode false
git fetch origin main --quiet
LOCAL_HASH=$(git rev-parse HEAD)
REMOTE_HASH=$(git rev-parse origin/main)

if [ "${LOCAL_HASH}" != "${REMOTE_HASH}" ]; then
  CHANGED_FILES=$(git diff --name-only "${LOCAL_HASH}" "${REMOTE_HASH}")
  echo "[$(date -Is)] [MangaLa AutoDeploy] Nuevo commit (${REMOTE_HASH}). Actualizando archivos..."
  git reset --hard origin/main

  if echo "${CHANGED_FILES}" | grep -qE "backend/(requirements\.txt|Dockerfile)|docker-compose\.yml"; then
    echo "[$(date -Is)] [MangaLa AutoDeploy] Cambios en dependencias/Docker. Reconstruyendo..."
    docker compose --profile rpi up -d --build
  else
    echo "[$(date -Is)] [MangaLa AutoDeploy] Hot-reload aplicado por Uvicorn (--reload) sin reconstruir Docker."
  fi
fi
