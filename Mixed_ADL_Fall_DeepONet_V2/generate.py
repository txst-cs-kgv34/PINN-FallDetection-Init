#!/usr/bin/env python3
"""Generate conditional theta/CoM-x continuations from real training contexts."""

import argparse
import hashlib
import json

import numpy as np

from loss_calibration import TRAINING_PROTOCOL
from mixed_core import CONTEXT_PROTOCOL, HERE, config, core, model, records, split


def stitch(observed, forecast, boundary, tau, dt):
    """Match the observed position and velocity at the 0.40-second boundary."""
    result = forecast.copy()
    width = min(11, boundary + 1)
    time = np.arange(width, dtype=float) * dt
    left = np.polyfit(time, observed[boundary - width + 1:boundary + 1], 1)[0]
    right = (forecast[boundary + 1] - forecast[boundary - 1]) / (2 * dt)
    dq = observed[boundary] - forecast[boundary]
    dv = left - right
    s = np.arange(len(forecast) - boundary, dtype=float) * dt
    correction = (dq + (dv + dq / tau) * s) * np.exp(-s / tau)
    result[boundary:] += correction
    result[:boundary + 1] = observed[:boundary + 1]
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fold", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--seed-index", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    import torch

    settings, cfg = config()
    seed_choices = json.loads((HERE / "runs/selected_physics_seeds.json").read_text())
    if (seed_choices.get("context_protocol") != CONTEXT_PROTOCOL
            or seed_choices.get("training_protocol") != TRAINING_PROTOCOL):
        raise ValueError("Select the corrected physics seeds before generation")
    fold_choice = next(item for item in seed_choices["folds"] if item["fold"] == args.fold)
    selected_seed = next((item for item in fold_choice["selected"] if item["seed_index"] == args.seed_index), None)
    if selected_seed is None:
        raise ValueError("Only the two validation-selected physics seeds may generate")
    selection_file = HERE / "runs" / f"fold_{args.fold:02d}" / f"seed_{args.seed_index:02d}" / "selected_physics.json"
    chosen = json.loads(selection_file.read_text())["selected"]
    if chosen["weight"] <= 0 or chosen["weight"] != selected_seed["weight"]:
        raise ValueError("Selected physics weight differs from the seed selection")
    source = HERE / "runs" / f"fold_{args.fold:02d}" / f"seed_{args.seed_index:02d}" / f"lambda_{chosen['weight']:g}"
    selection = json.loads((source / "selection.json").read_text())
    if (not selection["training_complete"] or selection.get("context_protocol") != CONTEXT_PROTOCOL
            or selection.get("training_protocol") != TRAINING_PROTOCOL):
        raise ValueError("A completed past-only physics checkpoint is required")
    manifest = (HERE / "prepared" / "manifest.json").read_bytes()
    if selection["source_manifest_sha256"] != hashlib.sha256(manifest).hexdigest():
        raise ValueError("Prepared data changed since training")
    if selection.get("config_sha256") != hashlib.sha256((HERE / "config.json").read_bytes()).hexdigest():
        raise ValueError("Training config changed since checkpoint selection")
    if seed_choices["source_manifest_sha256"] != hashlib.sha256(manifest).hexdigest():
        raise ValueError("Selected seed scope differs from prepared data")
    groups = split(settings, cfg, args.fold)
    if selection["training_subjects"] != groups["train"]:
        raise ValueError("Checkpoint subject scope differs from current split")
    cfg["training"]["cartpole_physics_weight"] = chosen["weight"]
    checkpoint = source / "best_model_state.pt"
    checkpoint_sha = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    if checkpoint_sha != selected_seed["checkpoint_sha256"]:
        raise ValueError("Selected checkpoint changed after validation ranking")
    device = core.choose_torch_device(args.device)
    net = model(cfg).to(device)
    try:
        state = torch.load(checkpoint, map_location=device, weights_only=True)
    except TypeError:
        state = torch.load(checkpoint, map_location=device)
    net.load_state_dict(state)
    net.eval()
    out = HERE / "generated_top2" / f"fold_{args.fold:02d}" / f"seed_{args.seed_index:02d}"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for record in records(settings):
        if record.subject not in groups["train"]:
            continue
        dataset = core.TrajectoryDataset([record])
        batch = core.batch_to_device(next(iter(core.iter_batches(dataset, 1, False, 0))), device)
        with torch.no_grad():
            prediction, _, _ = core.infer(net, batch, cfg, "planar")
        pred = prediction[0].cpu().numpy()
        count = int(record.valid_mask.sum())
        boundary = int(round(0.4 * settings["data"]["target_rate_hz"]))
        dt = 1 / settings["data"]["target_rate_hz"]
        tau = settings["generation"]["bridge_tau_s"]
        theta = stitch(record.theta_rad[:count], pred[:count, 0], boundary, tau, dt)
        x = stitch(record.x_m[:count], pred[:count, 1], boundary, tau, dt)
        np.savez_compressed(out / (record.trial + ".npz"),
                            time_s=record.time_s[:count], theta_rad=theta.astype(np.float32),
                            x_m=x.astype(np.float32))
        rows.append({"trial": record.trial, "source_subject": record.subject,
                     "activity": record.activity, "motion_label": "non_fall" if record.activity.startswith("A08_") or record.activity == "A09_SITSTAND" else "fall",
                     "source_scope": "train", "observed_context_s": 0.4,
                     "generated_file": record.trial + ".npz", "quality_status": "ungated"})
    (out / "candidate_manifest.json").write_text(json.dumps({
        "fold": args.fold, "seed_index": args.seed_index, "selected_physics_weight": chosen["weight"],
        "context_protocol": CONTEXT_PROTOCOL, "training_protocol": TRAINING_PROTOCOL,
        "checkpoint_sha256": checkpoint_sha,
        "source_checkpoint": str(checkpoint),
        "checkpoint_complete": selection["training_complete"],
        "generated_channels": ["theta_rad", "x_m"], "candidates": rows,
    }, indent=2) + "\n")
    print(f"Generated {len(rows)} ungated conditional trajectories in {out}")


if __name__ == "__main__":
    main()
