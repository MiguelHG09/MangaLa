#!/usr/bin/env bash
# ==============================================================================
# Instalación inicial en Raspberry Pi OS (64-bit) — MangaLa
#
# Levanta PostgreSQL 16 + FastAPI + Adminer + el túnel de Cloudflare (Workers VPC)
# y deja configurado el auto-despliegue:
#   - Instantáneo: webhook firmado de GitHub -> archivo .deploy/solicitud -> systemd.
#   - Respaldo:    cron cada 5 minutos.
#
# Requisitos previos (ver README.md, sección 8):
#   1. Clonar el repo en el RPi (p. ej. ~/proyectos/MangaLa).
#   2. cp .env.example .env  y reemplazar TODOS los valores CAMBIAR.
#
# Uso:  bash scripts/setup-rpi.sh
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_DIR}"

echo "=== [1/6] Proyecto detectado en: ${REPO_DIR} ==="
if [ ! -f .env ]; then
  echo "ERROR: falta el archivo .env. Ejecuta: cp .env.example .env  y complétalo." >&2
  exit 1
fi
FALTANTES=0
for variable in POSTGRES_PASSWORD JWT_SECRET SEED_ADMIN_PASSWORD SEED_DEMO_PASSWORD GITHUB_WEBHOOK_SECRET CLOUDFLARE_TUNNEL_TOKEN; do
  if ! grep -qE "^${variable}=.+" .env || grep -qE "^${variable}=CAMBIAR" .env; then
    echo "  - Falta completar ${variable} en .env" >&2
    FALTANTES=1
  fi
done
if [ "${FALTANTES}" -ne 0 ]; then
  echo "ERROR: completa las variables anteriores en .env y vuelve a ejecutar este script." >&2
  exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "Instalando Docker..."
  curl -fsSL https://get.docker.com | sh
  sudo usermod -aG docker "$USER"
  echo "Docker instalado. Cierra sesión, vuelve a entrar y ejecuta de nuevo este script."
  exit 0
fi

git config core.fileMode false
# El repo es privado: git en el RPi usa un token "fine-grained" guardado con credential.helper store.
# Permisos mínimos, solo para el repo MangaLa: Contents = Read-only (git pull) y
# Commit statuses = Read and write (para marcar cada commit con ✅/❌ "deploy/raspberry-pi").
git config credential.helper store
mkdir -p .deploy

echo "=== [2/6] Levantando PostgreSQL (127.0.0.1:5439) + FastAPI (127.0.0.1:8090) + Adminer (127.0.0.1:8091) + túnel ==="
docker compose --profile rpi up -d --build

echo "=== [3/6] Configurando auto-despliegue instantáneo (systemd) ==="
sudo tee /etc/systemd/system/mangala-autodeploy.service >/dev/null <<UNIDAD
[Unit]
Description=MangaLa: git pull de main y recarga del backend
After=network-online.target docker.service

[Service]
Type=oneshot
User=${USER}
WorkingDirectory=${REPO_DIR}
ExecStart=/bin/bash ${REPO_DIR}/scripts/autodeploy-rpi.sh
StandardOutput=append:${HOME}/mangala-autodeploy.log
StandardError=append:${HOME}/mangala-autodeploy.log
UNIDAD

sudo tee /etc/systemd/system/mangala-autodeploy.path >/dev/null <<UNIDAD
[Unit]
Description=MangaLa: vigila las solicitudes de despliegue del webhook de GitHub

[Path]
PathExists=${REPO_DIR}/.deploy/solicitud
Unit=mangala-autodeploy.service

[Install]
WantedBy=multi-user.target
UNIDAD

sudo systemctl daemon-reload
sudo systemctl enable --now mangala-autodeploy.path

echo "=== [4/6] Configurando respaldo por cron (cada 5 minutos) ==="
CRON_JOB="*/5 * * * * /bin/bash ${REPO_DIR}/scripts/autodeploy-rpi.sh >> ${HOME}/mangala-autodeploy.log 2>&1"
(crontab -l 2>/dev/null | grep -v "autodeploy-rpi.sh" || true; echo "${CRON_JOB}") | crontab -

echo "=== [5/6] Contenedores de MangaLa ==="
docker compose --profile rpi ps

echo "=== [6/6] Verificación local ==="
sleep 5
if curl -fsS http://127.0.0.1:${MANGALA_API_PORT:-8090}/api/health >/dev/null; then
  echo "-> Backend OK en http://127.0.0.1:8090/api/health"
else
  echo "-> El backend aún no responde. Revisa: docker compose logs backend"
fi
echo "-> Swagger (solo en el RPi):  http://127.0.0.1:8090/docs"
echo "-> Adminer (solo en el RPi):  http://127.0.0.1:8091"
echo "-> Público (vía Worker):      https://mangala.miguelhg09.workers.dev/api/health"
