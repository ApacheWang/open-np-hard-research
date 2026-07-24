#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
exec "$PYTHON_BIN" "$HERE/reproduce.py" \
  --workdir "${WORKDIR:-$HERE/dpll-agreement-audit}" \
  --python "$(command -v "$PYTHON_BIN")" \
  --full-dpll "$@"
