#!/usr/bin/env python3
"""Generate ungated A14 continuations from two validation-chosen physics seeds."""

import argparse
import hashlib
import json

import numpy as np

from operator_core import (CONTEXT_PROTOCOL, SPLIT_PROTOCOL, ROOT, TrajectoryDataset, batch_to_device,
                           choose_torch_device, create_model, infer, iter_batches,
                           load_config, load_real_records)


def stitch(observed, forecast, boundary, tau, dt):
    """Match observed position and local velocity at the context boundary."""
    result = forecast.copy()
    width = min(11, boundary + 1)
    left = np.polyfit(np.arange(width) * dt, observed[boundary - width + 1:boundary + 1], 1)[0]
    right = (forecast[boundary + 1] - forecast[boundary - 1]) / (2 * dt)
    dq = observed[boundary] - forecast[boundary]
    dv = left - right
    elapsed = np.arange(len(forecast) - boundary) * dt
    result[boundary:] += (dq + (dv + dq / tau) * elapsed) * np.exp(-elapsed / tau)
    result[:boundary + 1] = observed[:boundary + 1]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fold", type=int, choices=range(1, 6), help="default: all folds")
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    import torch

    config = load_config(ROOT / "experiment.json")
    selection = json.loads((ROOT / "results/rotation/full/selected_physics_seeds.json").read_text())
    if selection.get("context_protocol") != CONTEXT_PROTOCOL or selection.get("split_protocol") != SPLIT_PROTOCOL:
        raise ValueError("Select the newly retrained aligned A14 physics models first")
    mixed = json.loads((ROOT / "MIXED_SPLITS.json").read_text())
    records = load_real_records("full", "rotation")
    device = choose_torch_device(args.device)
    boundary = int(round(config["model"]["context_region_s"] * config["data"]["target_rate_hz"]))
    dt = 1.0 / config["data"]["target_rate_hz"]

    for entry in selection["folds"]:
        fold_id = entry["fold"]
        if args.fold and args.fold != fold_id:
            continue
        fold = next(f for f in config["folds"] if f["id"] == fold_id)
        if entry["validation_subjects"] != fold["validation"] or entry["test_subjects"] != fold["test"] or len(entry["selected"]) != 2:
            raise ValueError(f"Fold {fold_id}: selected partition or count changed")
        other = next(f for f in mixed["folds"] if f["id"] == fold_id)
        if not set(fold["test"]) <= set(other["test_subjects"]):
            raise ValueError(f"Fold {fold_id}: A14 and mixed held-out subjects differ")
        allowed = set(fold["train"]) & set(other["training_subjects"])
        if not allowed or allowed & (set(other["validation_subjects"]) | set(other["test_subjects"])):
            raise ValueError(f"Fold {fold_id}: invalid source subject intersection")
        source_records = [record for record in records if record.subject in allowed]
        if not source_records:
            raise ValueError(f"Fold {fold_id}: no eligible A14 records")

        for selected in entry["selected"]:
            seed_index = selected["seed_index"]
            checkpoint = ROOT / selected["checkpoint"]
            checkpoint_sha = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
            if checkpoint_sha != selected["checkpoint_sha256"]:
                raise ValueError(f"Fold {fold_id} seed {seed_index}: checkpoint changed after selection")
            output = ROOT / "generated_top2" / f"fold_{fold_id:02d}" / f"seed_{seed_index:02d}"
            output.mkdir(parents=True, exist_ok=True)
            target = output / "candidate_manifest.json"
            if target.is_file():
                old = json.loads(target.read_text())
                if (old.get("checkpoint_sha256") == checkpoint_sha
                        and old.get("mixed_source_manifest_sha256") == other["source_manifest_sha256"]
                        and old.get("candidates")
                        and all((output / row["generated_file"]).is_file() for row in old["candidates"])):
                    print(f"Already generated: {output}")
                    continue

            model = create_model(config, "rotation").to(device)
            model.load_state_dict(torch.load(checkpoint, map_location=device, weights_only=True))
            model.eval()
            candidates = []
            for record in source_records:
                raw = next(iter(iter_batches(TrajectoryDataset([record]), 1, False, 0)))
                batch = batch_to_device(raw, device)
                count = int(record.valid_mask.sum())
                if count <= boundary + 1:
                    raise ValueError(f"{record.trial}: insufficient valid forecast frames")
                with torch.no_grad():
                    predicted, _, _ = infer(model, batch, config, "rotation")
                forecast = predicted[0, :count].cpu().numpy()
                theta = stitch(record.theta_rad[:count], forecast[:, 0], boundary, .15, dt)
                x = stitch(record.x_m[:count], forecast[:, 1], boundary, .15, dt)
                yaw = stitch(record.yaw_rad[:count], forecast[:, 2], boundary, .15, dt)
                if not all(np.isfinite(value).all() for value in (theta, x, yaw)):
                    raise ValueError(f"{record.trial}: nonfinite generated trajectory")
                np.savez_compressed(output / f"{record.trial}.npz",
                                    time_s=record.time_s[:count], theta_rad=theta.astype(np.float32),
                                    x_m=x.astype(np.float32), yaw_rad=yaw.astype(np.float32))
                candidates.append({"trial": record.trial, "source_subject": record.subject,
                                   "activity": "A14", "motion_label": "fall", "source_scope": "common_train",
                                   "observed_context_s": .4, "generated_file": f"{record.trial}.npz",
                                   "quality_status": "ungated"})
            target.write_text(json.dumps({"fold": fold_id, "seed_index": seed_index,
                                          "context_protocol": CONTEXT_PROTOCOL, "split_protocol": SPLIT_PROTOCOL,
                                          "validation_score": selected["score"],
                                          "source_checkpoint": selected["checkpoint"],
                                          "checkpoint_sha256": checkpoint_sha,
                                          "mixed_source_manifest_sha256": other["source_manifest_sha256"],
                                          "generated_channels": ["theta_rad", "x_m", "yaw_rad"],
                                          "source_subjects": sorted(allowed), "candidates": candidates}, indent=2) + "\n")
            print(f"Generated {len(candidates)} ungated A14 candidates: {output}")


if __name__ == "__main__":
    main()
