#!/usr/bin/env bash
# ==============================================================================
# Corre TODAS las pruebas del backend contra PostgreSQL, cada suite en una base nueva.
#
# Uso (desde la carpeta backend/):
#   PG_ADMIN_URL=postgresql://postgres:postgres@localhost:5432/postgres bash tests/run_all.sh
#
# PG_ADMIN_URL debe apuntar a una base existente con permiso para crear bases (p. ej. "postgres").
# Lo usa GitHub Actions en cada Pull Request (.github/workflows/pruebas.yml).
# ==============================================================================
set -uo pipefail
cd "$(dirname "$0")/.."
: "${PG_ADMIN_URL:?Define PG_ADMIN_URL (ver el encabezado de este archivo)}"
PY="${PYTHON:-python}"
export PYTHONPATH="$PWD"
# Las tareas automáticas (app/jobs.py) no corren solas durante las pruebas; se prueban a mano.
export MANGALA_JOBS="${MANGALA_JOBS:-off}"
# Las pruebas usan las obras de ejemplo anteriores (El Último Nahual, Crónicas de Copán…) como datos de prueba:
# no se aplica el catálogo de ejemplo nuevo de app/ejemplos.py.
export MANGALA_SEED_FIXTURES="${MANGALA_SEED_FIXTURES:-1}"

total_ok=0
suites_con_fallos=()
for prueba in tests/prueba_*.py; do
  nombre="$(basename "$prueba" .py)"
  # Base nueva para cada suite (sin depender de psql).
  url="$("$PY" - "$PG_ADMIN_URL" "mangala_${nombre}" <<'PYEOF'
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
admin, base = sys.argv[1], sys.argv[2]
engine = create_engine(admin, isolation_level="AUTOCOMMIT")
with engine.connect() as cx:
    cx.execute(text(f'DROP DATABASE IF EXISTS "{base}" WITH (FORCE)'))
    cx.execute(text(f'CREATE DATABASE "{base}"'))
print(make_url(admin).set(database=base).render_as_string(hide_password=False))
PYEOF
)"
  log="$(mktemp)"
  DATABASE_URL="$url" "$PY" "$prueba" >"$log" 2>&1
  codigo=$?
  ok=$(grep -c '^ok ' "$log" || true)
  total_ok=$((total_ok + ok))
  if [ "$codigo" -eq 0 ]; then
    echo "✔ ${nombre}: ${ok} comprobaciones"
  else
    echo "✘ ${nombre}: falló (código ${codigo}). Detalle:"
    grep -E '^FALLO|Traceback|Error' "$log" | head -20
    echo "--- últimas líneas ---"; tail -15 "$log"
    suites_con_fallos+=("$nombre")
  fi
  rm -f "$log"
done

echo "Total: ${total_ok} comprobaciones correctas."
if [ "${#suites_con_fallos[@]}" -gt 0 ]; then
  echo "Suites con fallos: ${suites_con_fallos[*]}"
  exit 1
fi
