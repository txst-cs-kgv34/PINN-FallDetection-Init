#!/usr/bin/env python3
"""Train one subject-disjoint fold with the unchanged planar CartPole residual."""

import argparse
import hashlib
import json
import math
from collections import defaultdict

import numpy as np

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
    return float(np.mean([np.mean(values) for values in by_cell.values()]))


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
    optimizer = torch.optim.AdamW(net.parameters(), lr=settings["training"]["learning_rate"], weight_decay=1e-6)
    output = HERE / "runs" / f"fold_{args.fold:02d}" / f"seed_{args.seed_index:02d}" / f"lambda_{weight:g}"
    output.mkdir(parents=True, exist_ok=True)
    best = math.inf
    best_epoch = 0
    history = []
    epochs = args.epochs or settings["training"]["epochs"]
    for epoch in range(1, epochs + 1):
        net.train()
        values = []
        for raw in core.iter_batches(train, settings["training"]["batch_size"], True, seed + epoch, "subject_activity"):
            batch = core.batch_to_device(raw, device)
            loss = core.real_losses(net, batch, cfg, "planar", weight > 0)
            optimizer.zero_grad(set_to_none=True)
            loss["total"].backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 5.0)
            optimizer.step()
            values.append(float(loss["total"].detach()))
        score = validate(net, validation, cfg, device)
        history.append({"epoch": epoch, "train_loss": float(np.mean(values)), "validation_forecast_mse": score})
        print(f"fold={args.fold} seed={seed} lambda={weight:g} epoch={epoch} train={history[-1]['train_loss']:.4f} val={score:.4f}", flush=True)
        if math.isfinite(score) and score < best:
            best, best_epoch = score, epoch
            torch.save(net.state_dict(), output / "best_model_state.pt")
        if epoch - best_epoch >= settings["training"]["patience"]:
            break
    if best_epoch == 0:
        raise RuntimeError("No finite validation checkpoint; inspect residual and data scaling")
    manifest = (HERE / "prepared" / "manifest.json").read_bytes()
    (output / "selection.json").write_text(json.dumps({
        "fold": args.fold, "seed": seed, "seed_index": args.seed_index, "best_epoch": best_epoch,
        "best_validation_forecast_mse": best, "training_subjects": split_groups["train"],
        "validation_subjects": split_groups["validation"], "test_subjects": split_groups["test"],
        "source_manifest_sha256": hashlib.sha256(manifest).hexdigest(),
        "physics_equation_source": str(core.__file__),
        "physics_weight": weight,
        "context_protocol": CONTEXT_PROTOCOL,
        "training_complete": args.epochs is None,
    }, indent=2) + "\n")
    (output / "history.json").write_text(json.dumps(history, indent=2) + "\n")


if __name__ == "__main__":
    main()
