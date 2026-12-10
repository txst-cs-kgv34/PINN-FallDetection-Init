#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
command_name="${1:-}"
[[ $# -gt 0 ]] && shift || true
if [[ "$command_name" != train ]]; then exec bash run.sh "$command_name" "$@"; fi
PYTHON_BIN="${HOME}/.venv/bin/python"
[[ -x "$PYTHON_BIN" ]] || { echo "Missing ${HOME}/.venv/bin/python" >&2; exit 1; }
export CUBLAS_WORKSPACE_CONFIG=:4096:8
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
if ! gpu_list=$(nvidia-smi --query-gpu=index --format=csv,noheader 2>&1); then
  echo "GPU query failed: ${gpu_list}. Check the NVIDIA driver and retry." >&2
  exit 1
fi
mapfile -t visible < <(printf '%s\n' "$gpu_list" | tr -d '[:space:]' | sed '/^$/d')
[[ ${#visible[@]} -gt 0 ]] || { echo "No GPUs visible" >&2; exit 1; }
if [[ -n "${SUN_GPU_IDS:-}" ]]; then
  IFS=',' read -r -a devices <<< "$SUN_GPU_IDS"
else
  devices=("${visible[@]}")
fi
for gpu in "${devices[@]}"; do
  [[ "$gpu" =~ ^[0-9]+$ ]] || { echo "Invalid GPU index: $gpu" >&2; exit 1; }
  [[ " ${visible[*]} " == *" $gpu "* ]] || { echo "GPU $gpu is not visible" >&2; exit 1; }
done
[[ -f data/dataset_info.json ]] || { echo "Run bash run.sh prepare and validate first" >&2; exit 1; }
mapfile -t seeds < <("$PYTHON_BIN" -c 'import json; print(*json.load(open("config.json"))["seeds"],sep="\n")')
if [[ $# -gt 0 ]]; then
  requested=("$@")
  for seed in "${requested[@]}"; do
    [[ " ${seeds[*]} " == *" $seed "* ]] || { echo "Unknown seed: $seed" >&2; exit 1; }
  done
  seeds=("${requested[@]}")
fi
mkdir -p logs
jobs=()
for fold in {1..5}; do
  for seed in "${seeds[@]}"; do jobs+=("$fold:$seed"); done
done
echo "Launching ${#jobs[@]} fold/seed workers on ${#devices[@]} GPUs: ${devices[*]}"
pids=()
for ((slot=0;slot<${#devices[@]};slot++)); do
  (
    for ((index=slot;index<${#jobs[@]};index+=${#devices[@]})); do
      IFS=: read -r fold seed <<< "${jobs[index]}"
      logfile="logs/fold_${fold}_seed_${seed}.log"
      echo "GPU ${devices[slot]} fold ${fold} seed ${seed} -> ${logfile}"
      CUDA_VISIBLE_DEVICES="${devices[slot]}" "$PYTHON_BIN" train_ratios.py \
        --device cuda --folds "$fold" --seeds "$seed" --no-summary > "$logfile" 2>&1 || {
          echo "Failed fold ${fold} seed ${seed}; inspect ${logfile}" >&2
          exit 1
        }
    done
  ) &
  pids+=("$!")
done
failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
[[ $failed -eq 0 ]] || exit 1
"$PYTHON_BIN" train_ratios.py --summary-only
echo "All requested runs completed; bash run.sh compare, then bash run.sh package"
