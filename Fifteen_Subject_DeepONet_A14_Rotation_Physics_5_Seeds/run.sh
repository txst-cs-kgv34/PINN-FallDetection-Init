#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
source "$HOME/.venv/bin/activate"
export CUBLAS_WORKSPACE_CONFIG=:4096:8

case "${1:-}" in
  select) python select.py ;;
  generate) python generate.py "${@:2}" ;;
  package) python package_results.py ;;
  *) echo 'Usage: bash run.sh {select|generate [--fold N] [--device cuda]|package}' >&2; exit 2 ;;
esac
