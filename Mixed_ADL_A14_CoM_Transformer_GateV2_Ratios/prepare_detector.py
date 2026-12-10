#!/usr/bin/env python3
"""Materialize 30 Hz real and GATE-eligible synthetic theta/x data for fold-safe ratios."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np

from gate import CHANNELS, LABELS, MIXED_TRAINING_PROTOCOL, load_json, load_npz, real_array


def resample(raw):
    time = np.asarray(raw["time_s"], dtype=np.float64)
    duration = float(time[-1] - time[0])
    new_time = np.arange(int(np.floor(duration * 30 + 1e-8)) + 1) / 30.0 + time[0]
    result = {"time_s": (new_time - new_time[0]).astype(np.float32),
              "theta_rad": np.interp(new_time, time, raw["theta_rad"]).astype(np.float32),
              "x_m": np.interp(new_time, time, raw["x_m"]).astype(np.float32)}
    if "yaw_rad" in raw:
        result["yaw_rad"] = np.interp(new_time, time, raw["yaw_rad"]).astype(np.float32)
    if len(new_time) < 2:
        raise ValueError("Trajectory shorter than two 30 Hz samples")
    return result


def write_trial(output, relative, raw, label, activity, mass_height):
    path = output / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return
    signal = resample(raw)
    signal.update({"valid_mask": np.ones(len(signal["time_s"]), dtype=np.uint8),
                   "label": np.int8(label), "activity_id": np.int16(int(activity[1:3])),
                   "sample_rate_hz": np.float32(30),
                   "mass_kg": np.float32(mass_height[0]),
                   "height_m": np.float32(mass_height[1])})
    np.savez_compressed(path, **signal)


def order_key(row):
    return hashlib.sha256(f"{row['fold']}|{row['activity']}|{row['trial']}|{row['seed_index']}".encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", type=Path, required=True)
    parser.add_argument("--mixed-results", type=Path, required=True)
    parser.add_argument("--a14-results", type=Path, required=True)
    parser.add_argument("--mixed-prepared", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ratios", default="0,0.05,0.1,0.15,0.25,0.5,1")
    parser.add_argument("--placement", choices=("uniform", "fall_only", "adl_only"), default="uniform")
    args = parser.parse_args()
    ratios = sorted({float(value) for value in args.ratios.split(",")})
    if not ratios or any(value < 0 or value > 1 for value in ratios):
        raise ValueError("Ratios must lie in [0,1]; one variant per real source trial maximum")
    gate_config = json.loads((args.gate / "calibration.json").read_text())
    if (gate_config.get("protocol") != "train_only_complete_pass_v1"
            or gate_config.get("mixed_training_protocol") != MIXED_TRAINING_PROTOCOL
            or gate_config.get("source_experiment") != "Mixed_ADL_A14_CompletePass_Gate_V2"):
        raise ValueError("GATE report does not belong to the mixed V2 experiment")
    candidates = [json.loads(line) for line in (args.gate / "candidate_gate.jsonl").read_text().splitlines()]
    if len(candidates) != 3042:
        raise ValueError("Incomplete candidate GATE report")
    if (args.output / "dataset_info.json").exists():
        raise FileExistsError("Use a new output directory for a new preparation run")
    with zipfile.ZipFile(args.mixed_results) as mixed, zipfile.ZipFile(args.a14_results) as a14:
        if (hashlib.sha256(args.mixed_results.read_bytes()).hexdigest() != gate_config["mixed_results_sha256"]
                or hashlib.sha256(args.a14_results.read_bytes()).hexdigest() != gate_config["a14_results_sha256"]):
            raise ValueError("Result archive changed after GATE calibration")
        mixed_rows = load_json(mixed, "prepared/manifest.json")["included"]
        local_rows = json.loads((args.mixed_prepared / "manifest.json").read_text())["included"]
        source = {row["trial"]: row for row in mixed_rows}
        local = {row["trial"]: row for row in local_rows}
        if source.keys() != local.keys() or any(
            (source[k]["label"], source[k]["sha256"], source[k]["usable_samples"])
            != (local[k]["label"], local[k]["sha256"], local[k]["usable_samples"])
            for k in source
        ):
            raise ValueError("Mixed real preparation differs from GATE source")
        a14_names = sorted(name for name in a14.namelist()
                           if name.startswith("outputs/real_data_full/rotation/") and name.endswith(".npz"))
        a14_config = load_json(a14, "experiment.json")
        a14_fold = {entry["id"]: entry for entry in a14_config["folds"]}
        selected = load_json(mixed, "runs/selected_physics_seeds.json")
        if selected.get("training_protocol") != MIXED_TRAINING_PROTOCOL:
            raise ValueError("Mixed results are not from the V2 training protocol")
        real = {}
        for row in mixed_rows:
            source_bytes = (args.mixed_prepared / local[row["trial"]]["file"]).read_bytes()
            if hashlib.sha256(source_bytes).hexdigest() != gate_config["mixed_prepared_array_sha256"][row["trial"]]:
                raise ValueError(f"{row['trial']}: prepared real array changed after GATE")
            raw = load_npz(source_bytes)
            real[row["trial"]] = (row["label"], row["subject"], raw)
        for name in a14_names:
            trial = Path(name).stem
            real[trial] = ("A14", trial[:3], load_npz(a14.read(name)))
        if len(real) != 459:
            raise ValueError("Expected 410 mixed and 49 A14 real trajectories")
        args.output.mkdir(parents=True, exist_ok=True)
        real_rows = {}
        for trial, (activity, subject, raw) in real.items():
            relative = Path("trials") / ("real_fall" if activity.startswith("A1") else "real_adl") / f"REAL_{trial}.npz"
            signal = real_array(raw, CHANNELS[activity])
            physical = (float(raw["mass_kg"]), float(raw["height_m"]))
            write_trial(args.output, relative, signal, int(activity.startswith("A1")), activity, physical)
            real_rows[trial] = {"sample_id": f"REAL_{trial}", "label": int(activity.startswith("A1")),
                                "class_name": "fall" if activity.startswith("A1") else "adl",
                                "activity": activity, "activity_id": int(activity[1:3]),
                                "activity_code": activity[:3],
                                "subject": subject, "source_subject": subject, "split_group": subject,
                                "source_kind": "real_fall" if activity.startswith("A1") else "real_adl",
                                "is_synthetic": False, "trial": trial, "data_file": relative.as_posix(),
                                "sample_rate_hz": 30, "sample_count": len(resample(signal)["time_s"]),
                                "duration_s": float(resample(signal)["time_s"][-1]),
                                "mass_kg": physical[0], "height_m": physical[1],
                                "source_real_trial": trial,
                                "channels": list(CHANNELS[activity])}
        eligible = defaultdict(lambda: defaultdict(list))
        for row in candidates:
            if row["detector_eligible"]:
                eligible[(row["fold"], row["activity"])][row["trial"]].append(row)
        per_fold_real = {}
        per_fold_choice = {}
        for fold in range(1, 6):
            selected_seed = next(x["selected"][0] for x in selected["folds"] if x["fold"] == fold)
            seed = selected_seed["seed_index"]
            run = f"runs/fold_{fold:02d}/seed_{seed:02d}/lambda_{selected_seed['weight']:g}/selection.json"
            groups = load_json(mixed, run)
            roles = {"train": set(groups["training_subjects"]),
                     "validation": set(groups["validation_subjects"]),
                     "test": set(groups["test_subjects"])}
            af = a14_fold[fold]
            for role, key in (("train", "train"), ("validation", "validation"), ("test", "test")):
                if not set(af[key]) <= roles[role]:
                    raise ValueError(f"Fold {fold}: A14 and mixed {role} groups differ")
            per_fold_real[fold] = []
            for row in real_rows.values():
                role = next((key for key, subjects in roles.items() if row["subject"] in subjects), None)
                if role is None:
                    raise ValueError(f"Fold {fold}: unassigned real subject {row['subject']}")
                per_fold_real[fold].append({**row, "fold": fold, "split": role})
            per_fold_choice[fold] = roles
        availability = []
        planned = defaultdict(list)
        for ratio in ratios:
            feasible = True
            for fold in range(1, 6):
                for activity in LABELS:
                    trial_ids = sorted(row["trial"] for row in per_fold_real[fold]
                                       if row["split"] == "train" and row["activity"] == activity)
                    enabled = (args.placement == "uniform" or
                               (args.placement == "fall_only" and activity.startswith("A1")) or
                               (args.placement == "adl_only" and not activity.startswith("A1")))
                    target = int(np.floor(ratio * len(trial_ids) + 0.5)) if enabled else 0
                    options = eligible[(fold, activity)]
                    ordered = sorted((trial for trial in trial_ids if trial in options),
                                     key=lambda trial: hashlib.sha256(f"{fold}|{activity}|{trial}".encode()).hexdigest())
                    available = len(ordered)
                    availability.append({"placement": args.placement, "ratio": ratio, "fold": fold, "activity": activity,
                                         "real_train": len(trial_ids), "target": target, "eligible_source_trials": available,
                                         "sufficient": available >= target})
                    if available < target:
                        feasible = False
                    planned[(ratio, fold, activity)] = [min(options[trial], key=order_key)
                                                         for trial in ordered[:target]]
            if feasible:
                label = f"ratio_{ratio:g}".replace(".", "p")
                for fold in range(1, 6):
                    rows = list(per_fold_real[fold])
                    for activity in LABELS:
                        for candidate in planned[(ratio, fold, activity)]:
                            trial = candidate["trial"]
                            if candidate["source_subject"] not in per_fold_choice[fold]["train"]:
                                raise ValueError("Synthetic source leaked outside training partition")
                            archive = mixed if candidate["family"] == "mixed" else a14
                            raw = load_npz(archive.read(candidate["generated_member"]))
                            seed = candidate["seed_index"]
                            sample_id = f"SYN_{trial}_F{fold:02d}_S{seed:02d}"
                            relative = Path("trials") / ("synthetic_fall" if activity.startswith("A1") else "synthetic_adl") / f"{sample_id}.npz"
                            write_trial(args.output, relative, raw, int(activity.startswith("A1")), activity,
                                        (float(real[trial][2]["mass_kg"]), float(real[trial][2]["height_m"])))
                            rows.append({"sample_id": sample_id, "label": int(activity.startswith("A1")),
                                         "class_name": "fall" if activity.startswith("A1") else "adl",
                                         "activity": activity, "activity_id": int(activity[1:3]),
                                         "activity_code": activity[:3],
                                         "subject": candidate["source_subject"],
                                         "source_subject": candidate["source_subject"],
                                         "split_group": candidate["source_subject"], "source_kind":
                                         "synthetic_fall" if activity.startswith("A1") else "synthetic_adl",
                                         "is_synthetic": True, "trial": trial, "source_real_trial": trial,
                                         "fold": fold, "split": "train", "seed_index": seed,
                                         "checkpoint_sha256": candidate["checkpoint_sha256"],
                                         "generator_fold": fold, "generator_seed_index": seed,
                                         "quality_gate_protocol": gate_config["protocol"],
                                         "quality_gate_pass": True, "quality_approved": False,
                                         "review_status": "pending_metric_protocol_review",
                                         "data_file": relative.as_posix(), "sample_rate_hz": 30,
                                         "sample_count": len(resample(raw)["time_s"]),
                                         "duration_s": float(resample(raw)["time_s"][-1]),
                                         "mass_kg": float(real[trial][2]["mass_kg"]),
                                         "height_m": float(real[trial][2]["height_m"]),
                                         "channels": list(CHANNELS[activity])})
                    destination = args.output / label
                    destination.mkdir(exist_ok=True)
                    with (destination / f"fold_{fold:02d}.jsonl").open("w") as target_file:
                        for row in rows:
                            target_file.write(json.dumps(row) + "\n")
                    (destination / f"fold_{fold:02d}.json").write_text(json.dumps({
                        "fold": fold, "placement": args.placement,
                        "synthetic_to_real_ratio_per_included_activity": ratio,
                        "canonical_features": ["theta_rad", "x_m"], "sample_rate_hz": 30,
                        "split_assignment_applied": True,
                        "samples": rows,
                    }, indent=2) + "\n")
                print(f"Prepared complete {ratio:g}:1 synthetic:real manifests for all five folds")
            else:
                print(f"Skipped {ratio:g}:1 ratio: at least one fold/activity lacks eligible source trials")
        with (args.output / "ratio_availability.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(availability[0]))
            writer.writeheader()
            writer.writerows(availability)
        (args.output / "dataset_info.json").write_text(json.dumps({
            "canonical_features": ["theta_rad", "x_m"], "optional_a14_channel": "yaw_rad",
            "sample_rate_hz": 30, "labels": {"0": "non-fall", "1": "fall"},
            "splits": "subject-disjoint, real-only validation/test; synthetic train only",
            "ratio_definition": "at most one accepted generator variant per real training trial within each activity/fold",
            "placement": args.placement,
            "gate_protocol": gate_config["protocol"], "real_trial_count": len(real),
            "available_ratios": [r for r in ratios if all(x["sufficient"] for x in availability if x["ratio"] == r)],
            "mixed_results_sha256": gate_config["mixed_results_sha256"],
            "a14_results_sha256": gate_config["a14_results_sha256"],
        }, indent=2) + "\n")
        print(f"Wrote 30 Hz real data and feasible ratio manifests to {args.output}")


if __name__ == "__main__":
    main()
