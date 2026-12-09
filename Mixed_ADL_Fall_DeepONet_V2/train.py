#!/usr/bin/env python3
"""Train one subject-disjoint fold with the unchanged planar CartPole residual."""

import argparse
import hashlib
import json
import math
from collections import defaultdict

import numpy as np

from loss_calibration import (TRAINING_PROTOCOL, calibrated_losses, gradient_norm,
                              model_state_sha256, ramped_weight)
from mixed_core import CONTEXT_PROTOCOL, HERE, config, core, model, records, split


def validate(net, dataset, cfg, device):
    import torch

    net.eval()
    by_cell = defaultdict(list)
    with torch.no_grad():
        for raw in core.iter_batches(dataset, 1, False, 0):
            batch = core.batch_to_device(raw, device)
            loss = core.real_losses(net, batch, cfg, "planar", False)["data"]
            by_cell[(raw["subject"][0], raw["activity"][0])].append(float(loss))
    groups = {
        "all": by_cell,
        "fall": {key: values for key, values in by_cell.items() if key[1].startswith("A1")},
        "adl": {key: values for key, values in by_cell.items() if not key[1].startswith("A1")},
    }
    return {name: float(np.mean([np.mean(v) for v in cells.values()]))
            for name, cells in groups.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fold", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--seed-index", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--physics-weight", type=float, required=True)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--epochs", type=int, help="Smoke/diagnostic override; full run uses config.json")
    args = parser.parse_args()
    import torch

    settings, cfg = config()
    weight = args.physics_weight
    if weight not in settings["training"]["physics_weights"]:
        raise ValueError("physics weight must be one of the prespecified grid")
    cfg["training"]["cartpole_physics_weight"] = weight
    split_groups = split(settings, cfg, args.fold)
    if set(split_groups["train"]) & (set(split_groups["validation"]) | set(split_groups["test"])):
        raise ValueError("subject overlap across partitions")
    all_records = records(settings)
    train = core.build_dataset(all_records, split_groups["train"])
    validation = core.build_dataset(all_records, split_groups["validation"])
    device = core.choose_torch_device(args.device)
    seed = int(settings["training"]["seeds"][args.seed_index - 1])
    core.seed_everything(seed)
    net = model(cfg).to(device)
    initial_state_sha256 = model_state_sha256(net)
    optimizer = torch.optim.AdamW(net.parameters(), lr=settings["training"]["learning_rate"], weight_decay=1e-6)
    output = HERE / "runs" / f"fold_{args.fold:02d}" / f"seed_{args.seed_index:02d}" / f"lambda_{weight:g}"
    output.mkdir(parents=True, exist_ok=True)
    best = math.inf
    best_epoch = 0
    best_scores = None
    history = []
    epochs = args.epochs or settings["training"]["epochs"]
    for epoch in range(1, epochs + 1):
        net.train()
        current_weight = ramped_weight(weight, epoch, settings["training"]["ramp_epochs"])
        values = {"total": [], "data": [], "angular": [], "horizontal": []}
        by_activity = defaultdict(list)
        diagnostic = {}
        for raw in core.iter_batches(train, settings["training"]["batch_size"], True, seed + epoch, "subject_activity"):
            batch = core.batch_to_device(raw, device)
            loss = calibrated_losses(net, batch, cfg, current_weight, settings["activity_labels"])
            if not values["total"] and weight > 0 and (epoch == 1 or epoch % 10 == 0):
                parameters = list(net.parameters())
                data_grad = gradient_norm(loss["data"], parameters)
                physics_grad = gradient_norm(loss["angular"] + loss["horizontal"], parameters)
                diagnostic = {"physics_to_data_gradient_ratio":
                              current_weight * physics_grad / max(data_grad, 1e-12)}
            optimizer.zero_grad(set_to_none=True)
            loss["total"].backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 5.0)
            optimizer.step()
            for name in values:
                values[name].append(float(loss[name if name != "total" else "total"].detach()))
            for label, residual in loss["by_activity"].items():
                by_activity[label].append(float(residual.detach()))
        scores = validate(net, validation, cfg, device)
        score = scores["all"]
        history.append({"epoch": epoch, "current_physics_weight": current_weight,
                        "train_loss": float(np.mean(values["total"])),
                        "train_data": float(np.mean(values["data"])),
                        "train_angular_physics": float(np.mean(values["angular"])),
                        "train_horizontal_physics": float(np.mean(values["horizontal"])),
                        "train_physics_by_activity": {k: float(np.mean(v)) for k, v in by_activity.items()},
                        "validation_forecast_mse": score,
                        "validation_fall_forecast_mse": scores["fall"],
                        "validation_adl_forecast_mse": scores["adl"], **diagnostic})
        print(f"fold={args.fold} seed={seed} lambda={weight:g} epoch={epoch} train={history[-1]['train_loss']:.4f} val={score:.4f} fall={scores['fall']:.4f} adl={scores['adl']:.4f}", flush=True)
        if math.isfinite(score) and score < best:
            best, best_epoch, best_scores = score, epoch, scores
            torch.save(net.state_dict(), output / "best_model_state.pt")
        if epoch >= settings["training"]["minimum_epochs"] and epoch - best_epoch >= settings["training"]["patience"]:
            break
    if best_epoch == 0:
        raise RuntimeError("No finite validation checkpoint; inspect residual and data scaling")
    manifest = (HERE / "prepared" / "manifest.json").read_bytes()
    (output / "selection.json").write_text(json.dumps({
        "fold": args.fold, "seed": seed, "seed_index": args.seed_index, "best_epoch": best_epoch,
        "best_validation_forecast_mse": best, "training_subjects": split_groups["train"],
        "best_validation_fall_forecast_mse": best_scores["fall"],
        "best_validation_adl_forecast_mse": best_scores["adl"],
        "initial_state_sha256": initial_state_sha256,
        "training_protocol": TRAINING_PROTOCOL,
        "validation_subjects": split_groups["validation"], "test_subjects": split_groups["test"],
        "source_manifest_sha256": hashlib.sha256(manifest).hexdigest(),
        "config_sha256": hashlib.sha256((HERE / "config.json").read_bytes()).hexdigest(),
        "physics_equation_source": str(core.__file__),
        "physics_weight": weight,
        "context_protocol": CONTEXT_PROTOCOL,
        "training_complete": args.epochs is None,
    }, indent=2) + "\n")
    (output / "history.json").write_text(json.dumps(history, indent=2) + "\n")


if __name__ == "__main__":
    main()
