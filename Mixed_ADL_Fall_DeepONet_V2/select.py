#!/usr/bin/env python3
"""Choose a physics candidate using validation data within one fold and seed."""

import argparse
import hashlib
import json

from loss_calibration import TRAINING_PROTOCOL
from mixed_core import CONTEXT_PROTOCOL, HERE, config


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fold", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--seed-index", type=int, choices=range(1, 6), required=True)
    args = parser.parse_args()
    settings, _ = config()
    root = HERE / "runs" / f"fold_{args.fold:02d}" / f"seed_{args.seed_index:02d}"
    digest = hashlib.sha256((HERE / "prepared" / "manifest.json").read_bytes()).hexdigest()
    config_digest = hashlib.sha256((HERE / "config.json").read_bytes()).hexdigest()
    candidates = []
    for weight in settings["training"]["physics_weights"]:
        path = root / f"lambda_{weight:g}"
        record = json.loads((path / "selection.json").read_text())
        if (not record["training_complete"] or record["source_manifest_sha256"] != digest
                or record.get("config_sha256") != config_digest
                or record.get("context_protocol") != CONTEXT_PROTOCOL
                or record.get("training_protocol") != TRAINING_PROTOCOL
                or not (path / "best_model_state.pt").is_file()):
            raise ValueError(f"Incomplete or mismatched candidate: {path}")
        if record["seed_index"] != args.seed_index or record["fold"] != args.fold:
            raise ValueError(f"Mismatched fold or seed in {path}")
        candidates.append({"weight": weight, "score": record["best_validation_forecast_mse"],
                           "fall_score": record["best_validation_fall_forecast_mse"],
                           "adl_score": record["best_validation_adl_forecast_mse"],
                           "checkpoint_directory": str(path)})
    if len({json.loads((root / f"lambda_{w:g}" / "selection.json").read_text())["initial_state_sha256"]
            for w in settings["training"]["physics_weights"]}) != 1:
        raise ValueError(f"Weight arms do not share initialization: {root}")
    physics = min((c for c in candidates if c["weight"] > 0), key=lambda c: (c["score"], c["weight"]))
    overall = min(candidates, key=lambda c: (c["score"], c["weight"]))
    (root / "selected_physics.json").write_text(json.dumps(
        {"fold": args.fold, "seed_index": args.seed_index, "context_protocol": CONTEXT_PROTOCOL,
         "training_protocol": TRAINING_PROTOCOL, "overall_best": overall,
         "selected": physics,
         "no_physics": next(c for c in candidates if c["weight"] == 0), "candidates": candidates},
        indent=2) + "\n")
    print(f"Fold {args.fold} seed {args.seed_index}: best nonzero lambda={physics['weight']:g}; "
          f"overall best lambda={overall['weight']:g} on seven-activity validation")


if __name__ == "__main__":
    main()
