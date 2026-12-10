#!/usr/bin/env bash
# One independent fold/seed at a time on each selected GPU. Safe to resume.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

usage() {
  if (( $# )); then echo "Invalid launcher input: $1" >&2; fi
  echo 'Usage: bash run_sun.sh {train|evaluate} [seed-index ...]' >&2
  echo '       bash run_sun.sh generate [fold ...]' >&2
  echo '       bash run_sun.sh package' >&2
  echo 'GPU selection: SUN_GPU_IDS=0,1,...,7 (default: all visible GPUs)' >&2
  exit 2
}

(( $# )) || usage 'missing stage'
stage=$1; shift
case "$stage" in train|evaluate|generate|package) ;; *) usage "unknown stage: $stage" ;; esac
source "$HOME/.venv/bin/activate"
export CUBLAS_WORKSPACE_CONFIG=:4096:8
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-2}"
if [[ "$stage" == package ]]; then
  (( $# == 0 )) || usage 'package takes no indices'
  python package.py
  exit
fi
[[ -s prepared/manifest.json ]] || { echo 'Run python prepare.py first.' >&2; exit 1; }

if (( $# )); then requested=("$@"); else requested=(1 2 3 4 5); fi
for number in "${requested[@]}"; do
  [[ "$number" =~ ^[1-5]$ ]] || usage "invalid ${stage/generate/fold} index: $number (expected 1–5)"
done

command -v nvidia-smi >/dev/null || { echo 'nvidia-smi is required for GPU scheduling.' >&2; exit 1; }
if ! gpu_report=$(nvidia-smi --query-gpu=index --format=csv,noheader 2>&1); then
  printf 'Cannot query GPUs; training did not start. nvidia-smi reported:\n%s\n' "$gpu_report" >&2
  exit 1
fi
mapfile -t available <<< "$gpu_report"
(( ${#available[@]} )) || { echo 'No GPUs visible.' >&2; exit 1; }
for i in "${!available[@]}"; do
  available[i]=${available[i]//[[:space:]]/}
  [[ "${available[i]}" =~ ^[0-9]+$ ]] || {
    echo "Unexpected GPU index from nvidia-smi: '${available[i]}'" >&2; exit 1;
  }
done
if [[ -n "${SUN_GPU_IDS:-}" ]]; then
  IFS=, read -r -a gpus <<< "$SUN_GPU_IDS"
else
  gpus=("${available[@]}")
fi
(( ${#gpus[@]} )) || usage 'SUN_GPU_IDS contains no GPU indices'
for i in "${!gpus[@]}"; do
  gpus[i]=${gpus[i]//[[:space:]]/}
  gpu=${gpus[i]}
  [[ "$gpu" =~ ^[0-9]+$ ]] || usage "invalid GPU ID '$gpu' in SUN_GPU_IDS; use comma-separated integers"
  [[ " ${available[*]} " == *" $gpu "* ]] || { echo "GPU $gpu is not visible." >&2; exit 2; }
done
[[ $(printf '%s\n' "${gpus[@]}" | sort -u | wc -l) -eq ${#gpus[@]} ]] || { echo 'Duplicate GPU IDs.' >&2; exit 2; }

# Jobs are independent subject folds and random seeds. Four weight arms run
# sequentially on the same GPU, then selection checks their shared initialization.
jobs=()
if [[ "$stage" == generate ]]; then
  python select_seeds.py
  while read -r fold seed; do
    jobs+=("$fold:$seed")
  done < <(python - "${requested[@]}" <<'PY'
import json, sys
from pathlib import Path
choices = json.loads(Path('runs/selected_physics_seeds.json').read_text())
for fold in choices['folds']:
    if fold['fold'] in {int(x) for x in sys.argv[1:]}:
        for seed in fold['selected']:
            print(fold['fold'], seed['seed_index'])
PY
  )
else
  for seed in "${requested[@]}"; do
    for fold in 1 2 3 4 5; do jobs+=("$fold:$seed"); done
  done
fi

complete_training() {
  python - "$1" <<'PY'
import hashlib, json, sys
from pathlib import Path
try:
    root = Path(sys.argv[1]); record = json.loads((root / 'selection.json').read_text())
    from loss_calibration import TRAINING_PROTOCOL
    from mixed_core import CONTEXT_PROTOCOL
    assert (root / 'best_model_state.pt').stat().st_size > 0
    assert record['training_complete'] and record['training_protocol'] == TRAINING_PROTOCOL
    assert record['context_protocol'] == CONTEXT_PROTOCOL
    assert record['source_manifest_sha256'] == hashlib.sha256(Path('prepared/manifest.json').read_bytes()).hexdigest()
    assert record['config_sha256'] == hashlib.sha256(Path('config.json').read_bytes()).hexdigest()