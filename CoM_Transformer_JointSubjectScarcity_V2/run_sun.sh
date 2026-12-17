#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
stage="${1:-}"; if [[ $# -gt 0 ]]; then shift; fi
if [[ "$stage" != train && "$stage" != evaluate ]]; then exec bash run.sh "$stage" "$@"; fi
source "${HOME}/.venv/bin/activate"
export CUBLAS_WORKSPACE_CONFIG=:4096:8
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
[[ -f prepared/input_audit.json ]] || { echo 'Run bash run.sh prepare first' >&2; exit 1; }
if ! gpu_list=$(nvidia-smi --query-gpu=index --format=csv,noheader 2>&1); then
  echo "GPU query failed: $gpu_list" >&2; exit 1
fi
mapfile -t visible < <(printf '%s\n' "$gpu_list" | sed 's/[[:space:]]//g; /^$/d')
[[ ${#visible[@]} -gt 0 ]] || { echo 'No GPUs visible' >&2; exit 1; }
if [[ -n "${SUN_GPU_IDS:-}" ]]; then IFS=',' read -r -a devices <<< "$SUN_GPU_IDS"; else devices=("${visible[@]}"); fi
for gpu in "${devices[@]}"; do
  [[ "$gpu" =~ ^[0-9]+$ && " ${visible[*]} " == *" $gpu "* ]] || { echo "Invalid GPU: $gpu" >&2; exit 1; }
done
[[ $(printf '%s\n' "${devices[@]}" | sort -u | wc -l) -eq ${#devices[@]} ]] || { echo 'Duplicate GPU IDs' >&2; exit 1; }
mapfile -t seeds < <(python -c 'import json; print(*json.load(open("config.json"))["seeds"],sep="\n")')
if [[ $# -gt 0 ]]; then
  for seed in "$@"; do [[ " ${seeds[*]} " == *" $seed "* ]] || { echo "Unknown seed: $seed" >&2; exit 1; }; done
  seeds=("$@")
fi
jobs=(); for fold in {1..5}; do for seed in "${seeds[@]}"; do jobs+=("$fold:$seed"); done; done
mkdir -p logs
pids=()
trap 'for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done; wait; exit 130' INT TERM
for ((slot=0;slot<${#devices[@]};slot++)); do
  (
    child=""
    trap '[[ -z "$child" ]] || kill "$child" 2>/dev/null || true; exit 130' INT TERM
    for ((index=slot;index<${#jobs[@]};index+=${#devices[@]})); do
      IFS=: read -r fold seed <<< "${jobs[index]}"
      log="logs/${stage}_fold_${fold}_seed_${seed}.log"
      echo "GPU ${devices[slot]}: $stage fold $fold seed $seed -> $log"
      CUDA_VISIBLE_DEVICES="${devices[slot]}" python train.py "$stage" --device cuda --folds "$fold" --seeds "$seed" > "$log" 2>&1 &
      child=$!
      wait "$child" || { echo "Failed: $log" >&2; exit 1; }
      child=""
    done
  ) &
  pids+=("$!")
done
failed=0; for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
[[ $failed -eq 0 ]] || exit 1
echo "$stage completed for requested seeds"
