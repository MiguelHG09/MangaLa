#!/usr/bin/env bash
# ==============================================================================
# Auto-despliegue del backend en el Raspberry Pi — MangaLa
#
# Lo ejecutan:
#   - systemd (mangala-autodeploy.path) cuando el webhook firmado de GitHub deja
#     el archivo .deploy/solicitud  -> despliegue en segundos.
#   - cron cada 5 minutos como respaldo.
#
# Qué hace con cada commit nuevo de main:
#   1. Lo publica: git reset a origin/main. Si cambió requirements.txt, el Dockerfile o
#      docker-compose.yml, reconstruye; si solo cambió Python, Uvicorn (--reload) recarga solo.
#   2. Comprueba que el backend arrancó con la versión nueva (GET /api/health).
#   3. Si NO arrancó: vuelve solo a la versión anterior y marca ese commit como rechazado
#      (no lo reintenta; el siguiente commit de main se publica normal).
#   4. Deja el resultado en .deploy/estado.json (lo muestra /api/health) y lo reporta en GitHub
#      junto al commit como "deploy/raspberry-pi" ✅/❌ (si el token tiene permiso de "Commit statuses").
#
# Nadie del equipo necesita entrar al Pi: basta con fusionar en main y mirar GitHub o /api/health.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_DIR}"
mkdir -p .deploy

log() { echo "[$(date -Is)] [MangaLa AutoDeploy] $*"; }

# Evita dos despliegues simultáneos (systemd + cron).
exec 9>"${REPO_DIR}/.deploy/.candado"
if ! flock -n 9; then
  log "Ya hay un despliegue en curso; se omite."
  exit 0
fi

# Consumir la solicitud del webhook (si existe) para que systemd no vuelva a dispararse.
rm -f "${REPO_DIR}/.deploy/solicitud"

# --- Configuración (se lee del .env del Pi sin ejecutarlo) ---------------------
leer_env() { grep -E "^$1=" .env 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '\r' | sed -e 's/^"//' -e 's/"$//' || true; }
API_PORT="$(leer_env MANGALA_API_PORT)"
HEALTH_URL="${MANGALA_HEALTH_URL:-http://127.0.0.1:${API_PORT:-8090}/api/health}"
PUBLIC_HEALTH_URL="https://mangala.miguelhg09.workers.dev/api/health"
# Token para reportar ✅/❌ en GitHub: GITHUB_STATUS_TOKEN del .env o, si no existe, el mismo token
# con el que el Pi hace git pull (credential.helper store). Necesita "Commit statuses: Read and write".
STATUS_TOKEN="$(leer_env GITHUB_STATUS_TOKEN)"
if [ -z "${STATUS_TOKEN}" ]; then
  STATUS_TOKEN="$(printf 'protocol=https\nhost=github.com\n\n' | GIT_TERMINAL_PROMPT=0 git credential fill 2>/dev/null \
    | sed -n 's/^password=//p' | head -1 || true)"
fi
GITHUB_API="${GITHUB_API_URL:-https://api.github.com}"
ESPERA_MAX="${MANGALA_DEPLOY_TIMEOUT:-180}"   # segundos para que el backend nuevo responda
COMPOSE="${MANGALA_COMPOSE:-docker compose --profile rpi}"
REPO_SLUG="$(git remote get-url origin | sed -E 's#^(https://([^@/]+@)?github\.com/|git@github\.com:)##; s#\.git$##')"

# --- Ayudantes ------------------------------------------------------------------
reportar_github() {  # $1=sha  $2=pending|success|failure|error  $3=descripción
  [ -n "${STATUS_TOKEN}" ] || return 0
  local cuerpo codigo
  cuerpo="$(python3 -c 'import json,sys; print(json.dumps({"state": sys.argv[1], "context": "deploy/raspberry-pi", "description": sys.argv[2][:140], "target_url": sys.argv[3]}))' "$2" "$3" "${PUBLIC_HEALTH_URL}")"
  codigo="$(curl -sS -m 15 -o /dev/null -w '%{http_code}' -X POST \
    -H "Authorization: Bearer ${STATUS_TOKEN}" -H "Accept: application/vnd.github+json" \
    "${GITHUB_API}/repos/${REPO_SLUG}/statuses/$1" -d "${cuerpo}" || echo 000)"
  [ "${codigo}" = "201" ] || log "Aviso: GitHub respondió ${codigo} al reportar el estado (revisa GITHUB_STATUS_TOKEN)."
}

escribir_estado() {  # $1=ok|rolled_back|failed  $2=commit en vivo  $3=commit de main  $4=detalle
  python3 - "$1" "$2" "$3" "$4" "$(git log -1 --format=%s "$2" 2>/dev/null || true)" > .deploy/estado.json.tmp <<'PY'
import json, sys
from datetime import datetime, timezone
result, live, main, detail, message = sys.argv[1:6]
print(json.dumps({
    "result": result,
    "live_commit": live,
    "live_commit_short": live[:7],
    "live_message": message,
    "main_commit": main,
    "deployed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "detail": detail,
}, ensure_ascii=False))
PY
  mv .deploy/estado.json.tmp .deploy/estado.json
}

# Espera a que /api/health responda "ok". Con $2=si exige además un proceso NUEVO
# (server_started_epoch >= $1), para no confundir la versión vieja con la nueva.
esperar_backend() {
  local inicio="$1" requiere_reinicio="$2" limite=$((SECONDS + ESPERA_MAX)) respuesta
  while [ "${SECONDS}" -lt "${limite}" ]; do
    respuesta="$(curl -s -m 5 "${HEALTH_URL}" || true)"
    if python3 - "${respuesta}" "${inicio}" "${requiere_reinicio}" <<'PY'
import json, sys
texto, inicio, requiere = sys.argv[1], float(sys.argv[2]), sys.argv[3] == "si"
try:
    data = json.loads(texto)
except ValueError:
    sys.exit(1)
ok = data.get("status") == "ok" and (not requiere or float(data.get("server_started_epoch") or 0) >= inicio)
sys.exit(0 if ok else 1)
PY
    then
      return 0
    fi
    sleep 3
  done
  return 1
}

ultimo_error() {
  ${COMPOSE} logs backend --tail 120 2>/dev/null | grep -E "Error|Exception|error:" | tail -1 \
    | sed -E 's/^[^|]*\| *//' | cut -c1-110 || true
}

# --- Despliegue -------------------------------------------------------------------
git config core.fileMode false
git fetch origin main --quiet
LOCAL_HASH="$(git rev-parse HEAD)"
REMOTE_HASH="$(git rev-parse origin/main)"

if [ "${LOCAL_HASH}" = "${REMOTE_HASH}" ]; then
  # Sin cambios. Si aún no hay estado registrado (primera vez con este script), lo crea.
  if [ ! -f .deploy/estado.json ] && esperar_backend 0 no; then
    escribir_estado ok "${LOCAL_HASH}" "${REMOTE_HASH}" ""
    reportar_github "${LOCAL_HASH}" success "Publicado en el Raspberry Pi"
    log "Estado inicial registrado (${LOCAL_HASH:0:7})."
  fi
  exit 0
fi

if [ -f .deploy/rechazado ] && [ "$(cat .deploy/rechazado)" = "${REMOTE_HASH}" ]; then
  log "El commit ${REMOTE_HASH:0:7} ya falló al arrancar; se espera un commit nuevo en main."
  exit 0
fi

CHANGED_FILES="$(git diff --name-only "${LOCAL_HASH}" "${REMOTE_HASH}")"
RECONSTRUIR=no
REINICIO=no
if echo "${CHANGED_FILES}" | grep -qE '^backend/(requirements\.txt|Dockerfile)$|^docker-compose\.yml$'; then
  RECONSTRUIR=si
  REINICIO=si
fi
if echo "${CHANGED_FILES}" | grep -qE '^backend/app/.*\.py$'; then
  REINICIO=si
fi

log "Nuevo commit ${REMOTE_HASH:0:7}. Publicando (reconstruir=${RECONSTRUIR})..."
reportar_github "${REMOTE_HASH}" pending "Publicando en el Raspberry Pi…"
INICIO="$(date +%s)"
git reset --hard "${REMOTE_HASH}"
if [ "${RECONSTRUIR}" = "si" ]; then
  ${COMPOSE} up -d --build
fi

if esperar_backend "${INICIO}" "${REINICIO}"; then
  rm -f .deploy/rechazado
  escribir_estado ok "${REMOTE_HASH}" "${REMOTE_HASH}" ""
  reportar_github "${REMOTE_HASH}" success "Publicado en el Raspberry Pi"
  log "Listo: ${REMOTE_HASH:0:7} en línea."
  exit 0
fi

# --- El backend nuevo no arrancó: volver a la versión anterior ----------------------
MOTIVO="$(ultimo_error)"
log "El backend NO arrancó con ${REMOTE_HASH:0:7} (${MOTIVO:-sin detalle}). Volviendo a ${LOCAL_HASH:0:7}..."
echo "${REMOTE_HASH}" > .deploy/rechazado
INICIO="$(date +%s)"
git reset --hard "${LOCAL_HASH}"
if [ "${RECONSTRUIR}" = "si" ]; then
  ${COMPOSE} up -d --build
fi

if esperar_backend "${INICIO}" "${REINICIO}"; then
  escribir_estado rolled_back "${LOCAL_HASH}" "${REMOTE_HASH}" "${MOTIVO}"
  reportar_github "${REMOTE_HASH}" failure "No arrancó; sigue en línea ${LOCAL_HASH:0:7}. ${MOTIVO}"
  log "Versión anterior ${LOCAL_HASH:0:7} restaurada y en línea."
else
  escribir_estado failed "${LOCAL_HASH}" "${REMOTE_HASH}" "${MOTIVO}"
  reportar_github "${REMOTE_HASH}" error "No arrancó y la versión anterior tampoco responde: avisa a Miguel. ${MOTIVO}"
  log "ATENCIÓN: tampoco responde la versión anterior. Revisar el Pi."
fi
# El fallo ya quedó registrado y reportado: se sale con 0 para que systemd siga atento.
exit 0
