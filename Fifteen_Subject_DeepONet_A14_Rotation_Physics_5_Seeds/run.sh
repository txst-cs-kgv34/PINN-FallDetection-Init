#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
source "$HOME/.venv/bin/activate"
export CUBLAS_WORKSPACE_CONFIG=:4096:8

case "${1:-}" in
  train)
    for seed in 1 2 3 4 5; do
      for fold in 1 2 3 4 5; do
        python train_fold.py --model-group rotation --mode full --fold "$fold" --seed-index "$seed" --device cuda
      done
    done
    ;;
  evaluate) python aggregate_results.py --model-group rotation --mode full ;;
  select) python select.py ;;
  generate) python generate.py "${@:2}" ;;
  package) python package_results.py ;;
  *) echo 'Usage: bash run.sh {train|evaluate|select|generate [--fold N] [--device cuda]|package}' >&2; exit 2 ;;
esac
