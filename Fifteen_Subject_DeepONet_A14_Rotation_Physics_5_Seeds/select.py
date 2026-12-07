#!/usr/bin/env python3
"""Select two A14 physics checkpoints per fold using validation scores only."""

import json
import math
import hashlib

from operator_core import CONTEXT_PROTOCOL, SPLIT_PROTOCOL, ROOT, load_config, seed_spec


def main():
    config = load_config(ROOT / "experiment.json")
    if not config["training"]["use_physics"]:
        raise ValueError("A14 physics training must be enabled")
    selected = []
    for fold in config["folds"]:
        candidates = []
        for seed_index in range(1, 6):
            seed, label = seed_spec(config, seed_index)
            run = ROOT / "results" / "rotation" / "full" / label / f"fold_{fold['id']:02d}"
            record = json.loads((run / "training_selection.json").read_text())
            manifest = json.loads((run / "fold_manifest.json").read_text())
            summary = json.loads((run / "summary.json").read_text())
            score = float(record["best_validation_forecast_mse"])
            if (not math.isfinite(score) or not record["selection_subject_only"]
                    or record.get("context_protocol") != CONTEXT_PROTOCOL
                    or record.get("split_protocol") != SPLIT_PROTOCOL
                    or manifest["model_group"] != "rotation" or not manifest["physics_enabled"]
                    or manifest.get("context_protocol") != CONTEXT_PROTOCOL
                    or manifest.get("split_protocol") != SPLIT_PROTOCOL
                    or manifest["fold"] != fold or manifest["seed_index"] != seed_index
                    or summary.get("context_protocol") != CONTEXT_PROTOCOL
                    or summary.get("split_protocol") != SPLIT_PROTOCOL
                    or manifest["base_seed"] != seed or not (run / "best_model_state.pt").is_file()):
                raise ValueError(f"Invalid A14 validation run: {run}")
            candidates.append({"seed_index": seed_index, "seed": seed, "score": score,
                               "checkpoint_sha256": hashlib.sha256((run / "best_model_state.pt").read_bytes()).hexdigest(),
                               "checkpoint": str((run / "best_model_state.pt").relative_to(ROOT))})
        chosen = sorted(candidates, key=lambda c: (c["score"], c["seed_index"]))[:2]
        selected.append({"fold": fold["id"], "validation_subjects": fold["validation"],
                         "test_subjects": fold["test"], "selected": chosen,
                         "candidate_scores": sorted(candidates, key=lambda c: c["seed_index"])})
        print(f"Fold {fold['id']}: A14 physics seeds {[c['seed_index'] for c in chosen]}")
    path = ROOT / "results" / "rotation" / "full" / "selected_physics_seeds.json"
    path.write_text(json.dumps({"criterion": "lowest A14 validation forecast MSE per fold",
                                "context_protocol": CONTEXT_PROTOCOL, "split_protocol": SPLIT_PROTOCOL,
                                "selection_scope": "physics-only; held-out test metrics unused",
                                "folds": selected}, indent=2) + "\n")
    print(path)


if __name__ == "__main__":
    main()
