#!/usr/bin/env python3
"""Select two corrected physics seeds per fold using validation scores only."""

import hashlib
import json
import math

from loss_calibration import TRAINING_PROTOCOL
from mixed_core import CONTEXT_PROTOCOL, HERE, config


def main():
    settings, _ = config()
    digest = hashlib.sha256((HERE / "prepared/manifest.json").read_bytes()).hexdigest()
    config_digest = hashlib.sha256((HERE / "config.json").read_bytes()).hexdigest()
    folds = []
    for fold in range(1, 6):
        candidates = []
        for seed_index in range(1, 6):
            root = HERE / "runs" / f"fold_{fold:02d}" / f"seed_{seed_index:02d}"
            choice = json.loads((root / "selected_physics.json").read_text())
            if (choice.get("context_protocol") != CONTEXT_PROTOCOL
                    or choice.get("training_protocol") != TRAINING_PROTOCOL
                    or choice["fold"] != fold or choice["seed_index"] != seed_index):
                raise ValueError(f"Uncorrected fold/seed selection: {root}")
            weight = choice["selected"]["weight"]
            run = root / f"lambda_{weight:g}"
            record = json.loads((run / "selection.json").read_text())
            checkpoint = run / "best_model_state.pt"
            score = float(choice["selected"]["score"])
            if (weight <= 0 or not math.isfinite(score) or not record["training_complete"]
                    or record.get("context_protocol") != CONTEXT_PROTOCOL
                    or record.get("training_protocol") != TRAINING_PROTOCOL
                    or record["source_manifest_sha256"] != digest
                    or record.get("config_sha256") != config_digest
                    or score != record["best_validation_forecast_mse"]
                    or record["fold"] != fold or record["seed_index"] != seed_index
                    or not checkpoint.is_file()):
                raise ValueError(f"Incomplete corrected physics run: {run}")
            candidates.append({"seed_index": seed_index, "weight": weight, "score": score,
                               "checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest()})
        selected = sorted(candidates, key=lambda item: (item["score"], item["seed_index"]))[:2]
        folds.append({"fold": fold, "selected": selected, "candidates": candidates})
        print(f"Fold {fold}: physics seed indices {[item['seed_index'] for item in selected]}")
    (HERE / "runs/selected_physics_seeds.json").write_text(json.dumps({
        "context_protocol": CONTEXT_PROTOCOL,
        "training_protocol": TRAINING_PROTOCOL,
        "criterion": "two lowest validation forecast MSE physics seeds within each fold",
        "source_manifest_sha256": digest, "folds": folds,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
