#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source "${HOME}/.venv/bin/activate"
export CUBLAS_WORKSPACE_CONFIG=:4096:8
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
stage="${1:-}"; if [[ $# -gt 0 ]]; then shift; fi
case "$stage" in
  build) python build_data.py "$@" ;;
  prepare) python prepare.py "$@" ;;
  train|evaluate) python train.py "$stage" "$@" ;;
  compare) python compare.py "$@" ;;
  test) python -m unittest discover -s tests -v "$@" ;;
  package) python package.py "$@" ;;
  *) echo 'Usage: bash run.sh {build|prepare|train|evaluate|compare|test|package} [options]' >&2; exit 2 ;;
esac
