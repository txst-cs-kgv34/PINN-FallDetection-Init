#!/usr/bin/env python3
"""Evaluate a frozen physics checkpoint on real held-out subjects."""

import argparse
import hashlib
import json
from collections import defaultdict

import numpy as np

from loss_calibration import TRAINING_PROTOCOL
from mixed_core import CONTEXT_PROTOCOL, HERE, config, core, model, records, split


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fold", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--seed-index", type=int, choices=range(1, 6), required=True)
    parser.add_argument("--mode", choices=["physics", "data_only"], default="physics")
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    import torch

    settings, cfg = config()
    selection_root = HERE / "runs" / f"fold_{args.fold:02d}" / f"seed_{args.seed_index:02d}"
    chosen = json.loads((selection_root / "selected_physics.json").read_text())
    arm = chosen["selected"] if args.mode == "physics" else chosen["no_physics"]
    run = selection_root / f"lambda_{arm['weight']:g}"
    selection = json.loads((run / "selection.json").read_text())
    if (not selection["training_complete"] or selection.get("context_protocol") != CONTEXT_PROTOCOL
            or selection.get("training_protocol") != TRAINING_PROTOCOL):
        raise ValueError("Only completed past-only checkpoints are eligible for evaluation")
    if selection.get("config_sha256") != hashlib.sha256((HERE / "config.json").read_bytes()).hexdigest():
        raise ValueError("Training config changed since checkpoint selection")
    checkpoint = run / "best_model_state.pt"
    subjects = split(settings, cfg, args.fold)["test"]
    if subjects != selection["test_subjects"]:
        raise ValueError("Checkpoint and current test partition disagree")
    device = core.choose_torch_device(args.device)
    net = model(cfg).to(device)
    net.load_state_dict(torch.load(checkpoint, map_location=device, weights_only=True))
    net.eval()
    rows = []
    with torch.no_grad():
        for record in records(settings):
            if record.subject not in subjects:
                continue
            batch = core.batch_to_device(
                next(iter(core.iter_batches(core.TrajectoryDataset([record]), 1, False, 0))),
                device,
            )
            prediction, _, _ = core.infer(net, batch, cfg, "planar")
            actual = core.trajectory_target(batch, "planar")
            selected = (batch["valid_mask"][0] > 0.5) & (batch["time_s"][0] >= 0.4)
            difference = (prediction[0, selected] - actual[0, selected]).cpu().numpy()
            rows.append({"subject": record.subject, "trial": record.trial, "activity": record.activity,
                         "theta_rmse_deg": float(np.degrees(np.sqrt(np.mean(difference[:, 0] ** 2)))),
                         "x_rmse_cm": float(100 * np.sqrt(np.mean(difference[:, 1] ** 2)))})
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["activity"]].append(row)
    summary = {label: {"trials": len(items),
                       "theta_rmse_deg": float(np.mean([x["theta_rmse_deg"] for x in items])),
                       "x_rmse_cm": float(np.mean([x["x_rmse_cm"] for x in items]))}
               for label, items in grouped.items()}
    (run / "heldout_evaluation.json").write_text(json.dumps(
        {"fold": args.fold, "seed_index": args.seed_index, "mode": args.mode,
         "context_protocol": CONTEXT_PROTOCOL, "training_protocol": TRAINING_PROTOCOL,
         "checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
         "by_activity": summary, "trials": rows}, indent=2) + "\n")
    print("Held-out real trials:", len(rows), summary)


if __name__ == "__main__":
    main()
