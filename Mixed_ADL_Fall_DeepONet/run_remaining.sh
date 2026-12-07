#!/usr/bin/env bash
# Run one stage of the five-fold, five-seed mixed experiment; resume completed work.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

usage() {
  echo "Usage: bash run_remaining.sh {train|evaluate} [seed-index ...]" >&2
  echo "       bash run_remaining.sh generate [fold ...]" >&2
  echo "       bash run_remaining.sh package" >&2
  exit 2
}

(( $# )) || usage
stage=$1
shift
case "$stage" in
  train|evaluate|generate)
    if [[ ! -f prepared/manifest.json ]]; then
      echo "Missing prepared/manifest.json; run python prepare.py first." >&2
      exit 1
    fi
    ;;
  package)
    (( $# == 0 )) || usage
    source "$HOME/.venv/bin/activate"
    python package.py
    exit
    ;;
  *) usage ;;
esac

source "$HOME/.venv/bin/activate"
export CUBLAS_WORKSPACE_CONFIG=:4096:8

# With no seed arguments, run seeds 1–5. Pass 1 first, then 2 3 4 5.
if (( $# )); then
  seeds=("$@")
else
  seeds=(1 2 3 4 5)
fi
for seed in "${seeds[@]}"; do
  if [[ ! "$seed" =~ ^[1-5]$ ]]; then
    echo "Seed index must be an integer from 1 to 5: $seed" >&2
    exit 2
  fi
done

complete_training() {
  local run_dir=$1
  [[ -s "$run_dir/best_model_state.pt" && -s "$run_dir/selection.json" ]] || return 1
  python - "$run_dir/selection.json" prepared/manifest.json <<'PY'
import hashlib
import json
import sys

try:
    with open(sys.argv[1]) as stream:
        record = json.load(stream)
    with open(sys.argv[2], "rb") as stream:
        digest = hashlib.sha256(stream.read()).hexdigest()
    sys.exit(0 if record["training_complete"] and record["source_manifest_sha256"] == digest
             and record.get("context_protocol") == "observed_only_gradient_v2" else 1)
except (OSError, ValueError, KeyError):
    sys.exit(1)
PY
}

complete_generation() {
  local out_dir=$1 selected_file=$2
  [[ -s "$out_dir/candidate_manifest.json" ]] || return 1
  python - "$out_dir" "$selected_file" <<'PY'
import json
import hashlib
from pathlib import Path
import sys

try:
    folder = Path(sys.argv[1])
    generated = json.loads((folder / "candidate_manifest.json").read_text())
    selected = json.loads(Path(sys.argv[2]).read_text())["selected"]
    ok = (generated["checkpoint_complete"]
          and generated.get("context_protocol") == "observed_only_gradient_v2"
          and generated.get("checkpoint_sha256") == hashlib.sha256((Path(sys.argv[2]).parent / f"lambda_{selected['weight']:g}" / "best_model_state.pt").read_bytes()).hexdigest()
          and generated["selected_physics_weight"] == selected["weight"]
          and generated["candidates"]
          and all((folder / row["generated_file"]).is_file()
                  for row in generated["candidates"]))
    sys.exit(0 if ok else 1)
except (OSError, ValueError, KeyError):
    sys.exit(1)
PY
}

if [[ "$stage" == generate ]]; then
  python select_seeds.py
  python - "${seeds[@]}" <<'PY' | while read -r fold seed; do
import json
import sys
from pathlib import Path
selection = json.loads(Path('runs/selected_physics_seeds.json').read_text())
requested = set(map(int, sys.argv[1:]))
for entry in selection['folds']:
    if entry['fold'] in requested:
        for chosen in entry['selected']:
            print(entry['fold'], chosen['seed_index'])
PY
    printf -v seed_dir 'runs/fold_%02d/seed_%02d' "$fold" "$seed"
    printf -v generated_dir 'generated_top2/fold_%02d/seed_%02d' "$fold" "$seed"
    if complete_generation "$generated_dir" "$seed_dir/selected_physics.json"; then
      echo "Generation already complete: $generated_dir"
    else
      python generate.py --fold "$fold" --seed-index "$seed" --device cuda
    fi
  done
  exit
fi

for seed in "${seeds[@]}"; do
  for fold in 1 2 3 4 5; do
    printf '\n=== Fold %s / seed index %s ===\n' "$fold" "$seed"
    printf -v fold_dir 'runs/fold_%02d' "$fold"
    printf -v seed_dir '%s/seed_%02d' "$fold_dir" "$seed"

    if [[ "$stage" == train ]]; then
      for weight in 0 0.0001 0.001 0.01; do
        run_dir="$seed_dir/lambda_$weight"
        if complete_training "$run_dir"; then
          echo "Training already complete: $run_dir"
        else
          python train.py --fold "$fold" --seed-index "$seed" \
            --physics-weight "$weight" --device cuda
        fi
      done
      python select.py --fold "$fold" --seed-index "$seed"
    elif [[ "$stage" == evaluate ]]; then
      selected_weight=$(python - "$seed_dir/selected_physics.json" <<'PY'
import json
import sys
with open(sys.argv[1]) as stream:
    print(f"{json.load(stream)['selected']['weight']:g}")
PY
      )
      if ! python - "$seed_dir/lambda_$selected_weight/heldout_evaluation.json" <<'PY'
import json, sys
try:
    assert json.load(open(sys.argv[1])).get('context_protocol') == 'observed_only_gradient_v2'
except (OSError, ValueError, AssertionError):
    sys.exit(1)
PY
      then
        python evaluate.py --fold "$fold" --seed-index "$seed" --device cuda
      else
        echo "Physics evaluation already complete: $seed_dir"
      fi
      if ! python - "$seed_dir/lambda_0/heldout_evaluation.json" <<'PY'
import json, sys
try:
    assert json.load(open(sys.argv[1])).get('context_protocol') == 'observed_only_gradient_v2'
except (OSError, ValueError, AssertionError):
    sys.exit(1)
PY
      then
        python evaluate.py --fold "$fold" --seed-index "$seed" --mode data_only --device cuda
      else
        echo "Data-only evaluation already complete: $seed_dir"
      fi
    fi
  done
done

echo "Completed $stage for the requested seeds."
