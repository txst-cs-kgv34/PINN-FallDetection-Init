#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
source "$HOME/.venv/bin/activate"

mixed_results=${MIXED_RESULTS:-../Mixed_ADL_Fall_DeepONet_V2/Mixed_ADL_Fall_DeepONet_V2_Results.zip}
a14_results=${A14_RESULTS:-../Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds/Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip}
mixed_prepared=${MIXED_PREPARED:-../Mixed_ADL_Fall_DeepONet_V2/prepared}

case "${1:-}" in
  gate)
    python gate.py --mixed-results "$mixed_results" --a14-results "$a14_results" \
      --mixed-prepared "$mixed_prepared" --output gate_results
    ;;
  prepare|prepare_fall|prepare_adl)
    case "$1" in
      prepare) placement=uniform; output=detector_uniform ;;
      prepare_fall) placement=fall_only; output=detector_fall_only ;;
      prepare_adl) placement=adl_only; output=detector_adl_only ;;
    esac
    python prepare_detector.py --gate gate_results --mixed-results "$mixed_results" \
      --a14-results "$a14_results" --mixed-prepared "$mixed_prepared" \
      --placement "$placement" --output "$output"
    ;;
  package) python package.py ;;
  *) echo 'Usage: bash run.sh {gate|prepare|prepare_fall|prepare_adl|package}' >&2; exit 2 ;;
esac
