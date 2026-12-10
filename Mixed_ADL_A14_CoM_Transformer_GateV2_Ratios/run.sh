#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
PYTHON_BIN="${HOME}/.venv/bin/python"
[[ -x "$PYTHON_BIN" ]] || { echo "Missing ${HOME}/.venv/bin/python" >&2; exit 1; }
export CUBLAS_WORKSPACE_CONFIG=:4096:8
command_name="${1:-}"
[[ $# -gt 0 ]] && shift || true
case "$command_name" in
  prepare)
    "$PYTHON_BIN" prepare_all.py \
      --gate-results "${GATE_RESULTS:-../Mixed_ADL_A14_CompletePass_Gate_V2/Mixed_ADL_A14_CompletePass_Gate_V2_Results.zip}" \
      --mixed-results "${MIXED_RESULTS:-../Mixed_ADL_Fall_DeepONet_V2/Mixed_ADL_Fall_DeepONet_V2_Results.zip}" \
      --mixed-prepared "${MIXED_PREPARED:-../Mixed_ADL_Fall_DeepONet_V2/prepared}" \
      --a14-results "${A14_RESULTS:-../Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds/Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip}" "$@" ;;
  validate) "$PYTHON_BIN" validate_setup.py "$@" ;;
  train) "$PYTHON_BIN" train_ratios.py "$@" ;;
  compare) "$PYTHON_BIN" compare_ratios.py "$@" ;;
  package) "$PYTHON_BIN" package_results.py "$@" ;;
  test) "$PYTHON_BIN" -m unittest discover -s tests -v ;;
  *) echo "Usage: bash run.sh {prepare|validate|train|compare|package|test} [options]" >&2; exit 2 ;;
esac
