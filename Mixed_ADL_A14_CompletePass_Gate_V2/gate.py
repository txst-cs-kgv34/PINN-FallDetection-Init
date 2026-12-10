#!/usr/bin/env python3
"""Fold/activity complete-pass GATE for mixed V2 and separate A14 continuations."""
import argparse
from collections import defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np

LABELS = ("A08_WALK", "A08_TUG", "A09_SITSTAND", "A10", "A11", "A12", "A13", "A14")
CHANNELS = {name: ("theta_rad", "x_m", "yaw_rad") if name == "A14" else ("theta_rad", "x_m") for name in LABELS}
RATE = 100
BOUNDARY = 40
POINTS = 64
CALIBRATION_PAIRS = 200
CONTEXT_PROTOCOL = "observed_only_gradient_v2"
SPLIT_PROTOCOL = "mixed_young_aligned_v1"
MIXED_TRAINING_PROTOCOL = "scaled_activity_balanced_ramp100_v2"


def load_json(archive, name):
    return json.loads(archive.read(name))


def load_npz(source):
    with np.load(io.BytesIO(source), allow_pickle=False) as a:
        return {key: a[key].copy() for key in a.files}


def real_array(source, channels):
    count = int(np.count_nonzero(source["valid_mask"] > 0.5))
    if count <= BOUNDARY + 2:
        raise ValueError("real trial too short for the observed boundary")
    if not (np.all(source["valid_mask"][:count] > 0.5)
            and np.all(source["valid_mask"][count:] <= 0.5)):
        raise ValueError("real valid mask is not a contiguous prefix")
    return {k: np.asarray(source[k][:count], dtype=np.float64) for k in ("time_s", *channels)}


def checked_series(raw, channels):
    keys = ("time_s", *channels)
    if any(k not in raw or raw[k].ndim != 1 for k in keys):
        raise ValueError("missing or non-vector trajectory channel")
    n = len(raw["time_s"])
    if n <= BOUNDARY + 2 or any(len(raw[k]) != n for k in channels):
        raise ValueError("invalid trajectory length")
    if any(not np.isfinite(raw[k]).all() for k in keys):
        raise ValueError("nonfinite trajectory")
    t = raw["time_s"]
    if not np.allclose(np.diff(t), 1 / RATE, atol=2e-5, rtol=0):
        raise ValueError("time grid differs from 100 Hz")
    return raw


def boundary_metrics(trajectory, channels):
    out = {}
    t = trajectory["time_s"]
    for channel in channels[:2]:
        y = trajectory[channel]
        left = np.polyfit(t[BOUNDARY - 10:BOUNDARY + 1], y[BOUNDARY - 10:BOUNDARY + 1], 1)[0]
        right = np.polyfit(t[BOUNDARY + 1:BOUNDARY + 12], y[BOUNDARY + 1:BOUNDARY + 12], 1)[0]
        out[channel + "_position_step"] = abs(float(y[BOUNDARY + 1] - y[BOUNDARY]))
        out[channel + "_velocity_gap"] = abs(float(right - left))
    return out


def phase(trajectory, channels):
    t = trajectory["time_s"][BOUNDARY:]
    u = np.linspace(0, 1, POINTS)
    duration = float(t[-1] - t[0])
    states = np.stack([np.interp(u, (t - t[0]) / duration,
                                  trajectory[channel][BOUNDARY:] - trajectory[channel][BOUNDARY])
                       for channel in channels], axis=1)
    return states, duration


def dtw(a, b):
    # Mean Euclidean channel-normalized path cost; two-row dynamic program.
    prev = np.full(POINTS + 1, np.inf)
    prev[0] = 0.0
    for i in range(POINTS):
        current = np.full(POINTS + 1, np.inf)
        distances = np.sqrt(np.sum((a[i] - b) ** 2, axis=1) / a.shape[1])
        for j in range(1, POINTS + 1):
            current[j] = distances[j - 1] + min(current[j - 1], prev[j], prev[j - 1])
        prev = current
    return float(prev[-1] / POINTS)


def comparison(a, b, scales, channels):
    aa, duration_a = phase(a, channels)
    bb, duration_b = phase(b, channels)
    aa = aa / scales
    bb = bb / scales
    difference = aa - bb
    result = {"normalized_rmse": float(np.sqrt(np.mean(difference ** 2))),
              "normalized_dtw": dtw(aa, bb)}
    # Six physical-time kinematic checks: velocity/acceleration/jerk for planar
    # theta and x; velocity/acceleration for rotation theta, x, and yaw.
    orders = (1, 2) if len(channels) == 3 else (1, 2, 3)
    left, right = aa, bb
    for order in range(1, max(orders) + 1):
        left = np.gradient(left, duration_a / (POINTS - 1), axis=0)
        right = np.gradient(right, duration_b / (POINTS - 1), axis=0)
        if order in orders:
            for index, name in enumerate(channels):
                result[f"{name}_d{order}_rmse"] = float(np.sqrt(np.mean((left[:, index] - right[:, index]) ** 2)))
    return result


def complete_pass(checks, boundary_keys, kinematic_keys):
    return (all(checks[key] for key in boundary_keys)
            and checks["normalized_rmse"] and checks["normalized_dtw"]
            and sum(checks[key] for key in kinematic_keys) >= 5)


def calibration(trials, channels, fold, activity):
    if len({subject for subject, _ in trials}) < 2:
        raise ValueError(f"fold {fold} {activity}: need two real training subjects for calibration")
    states = [phase(a, channels)[0] for _, a in trials]
    values = np.concatenate(states)
    scales = np.maximum(np.percentile(values, 95, axis=0) - np.percentile(values, 5, axis=0),
                        np.array([0.05, 0.05, 0.10][:len(channels)]))
    boundary = defaultdict(list)
    for _, trajectory in trials:
        for key, value in boundary_metrics(trajectory, channels).items():
            boundary[key].append(value)
    pairs = [(i, j) for i in range(len(trials)) for j in range(i + 1, len(trials))
             if trials[i][0] != trials[j][0]]
    rng = np.random.default_rng(811 + 31 * fold + LABELS.index(activity))
    if len(pairs) > CALIBRATION_PAIRS:
        pairs = [pairs[i] for i in sorted(rng.choice(len(pairs), CALIBRATION_PAIRS, replace=False))]
    distances = defaultdict(list)
    for i, j in pairs:
        for key, value in comparison(trials[i][1], trials[j][1], scales, channels).items():
            distances[key].append(value)
    # Boundary 99th percentile of real transitions; shape/kinematic 95th of
    # different-subject real pairs. Floors only prevent a zero comparison limit.
    limits = {key: max(float(np.percentile(value, 99)), 1e-8) for key, value in boundary.items()}
    limits.update({key: max(float(np.percentile(value, 95)), 1e-8) for key, value in distances.items()})
    return scales, limits, len(pairs)


def validate_provenance(mixed, a14, prepared):
    mixed_manifest = load_json(mixed, "prepared/manifest.json")
    original = {row["trial"]: row for row in mixed_manifest["included"]}
    local = {row["trial"]: row for row in prepared}
    if original.keys() != local.keys() or any(
        (original[k]["label"], original[k]["sha256"], original[k]["usable_samples"])
        != (local[k]["label"], local[k]["sha256"], local[k]["usable_samples"])
        for k in original
    ):
        raise ValueError("Local mixed preparation differs from the trained source records")
    selected = load_json(mixed, "runs/selected_physics_seeds.json")
    digest = hashlib.sha256(mixed.read("prepared/manifest.json")).hexdigest()
    if (selected.get("context_protocol") != CONTEXT_PROTOCOL
            or selected.get("training_protocol") != MIXED_TRAINING_PROTOCOL
            or selected["source_manifest_sha256"] != digest):
        raise ValueError("Mixed V2 selection/training protocol differs from packaged preparation")
    rotation = load_json(a14, "results/rotation/full/selected_physics_seeds.json")
    if rotation.get("context_protocol") != CONTEXT_PROTOCOL or rotation.get("split_protocol") != SPLIT_PROTOCOL:
        raise ValueError("A14 rotation checkpoint protocol differs")
    if {r["activity"] for r in load_json(a14, "outputs/real_data_full/rotation_manifest.json")["included_trials"]} != {"A14"}:
        raise ValueError("A14 prepared manifest differs")
    frozen = load_json(a14, "MIXED_SPLITS.json")
    config = load_json(a14, "experiment.json")
    return selected, rotation, frozen, config, original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mixed-results", type=Path, required=True)
    parser.add_argument("--a14-results", type=Path, required=True)
    parser.add_argument("--mixed-prepared", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.mixed_results) as mixed, zipfile.ZipFile(args.a14_results) as a14:
        prepared = load_json(mixed, "prepared/manifest.json")
        local_manifest = json.loads((args.mixed_prepared / "manifest.json").read_text())
        mixed_selection, rotation, frozen, config, mixed_by_trial = validate_provenance(
            mixed, a14, local_manifest["included"])
        frozen_by_fold = {entry["id"]: entry for entry in frozen["folds"]}
        a14_by_fold = {entry["id"]: entry for entry in config["folds"]}
        datasets = {}
        mixed_array_hashes = {}
        for row in prepared["included"]:
            source_bytes = (args.mixed_prepared / row["file"]).read_bytes()
            mixed_array_hashes[row["trial"]] = hashlib.sha256(source_bytes).hexdigest()
            raw = load_npz(source_bytes)
            trajectory = checked_series(real_array(raw, CHANNELS[row["label"]]), CHANNELS[row["label"]])
            if len(trajectory["time_s"]) != row["usable_samples"]:
                raise ValueError(f"{row['trial']}: local valid length changed")
            datasets[row["trial"]] = trajectory
        a14_names = [name for name in a14.namelist()
                     if name.startswith("outputs/real_data_full/rotation/") and name.endswith(".npz")]
        if len(a14_names) != 49:
            raise ValueError("Expected 49 prepared A14 trials")
        for name in a14_names:
            trial = Path(name).stem
            datasets[trial] = checked_series(real_array(load_npz(a14.read(name)), CHANNELS["A14"]), CHANNELS["A14"])
        if len(datasets) != 459:
            raise ValueError("Real trial count differs from expected 410 + 49")
        rows = []
        calib_out = []
        for fold in range(1, 6):
            mixed_fold = next(entry for entry in mixed_selection["folds"] if entry["fold"] == fold)
            a14_fold = a14_by_fold[fold]
            other = frozen_by_fold[fold]
            if other["source_manifest_sha256"] != hashlib.sha256(mixed.read("prepared/manifest.json")).hexdigest():
                raise ValueError("A14 frozen mixed source manifest differs from actual mixed rerun")
            if not (set(a14_fold["train"]) <= set(other["training_subjects"])
                    and set(a14_fold["validation"]) <= set(other["validation_subjects"])
                    and set(a14_fold["test"]) <= set(other["test_subjects"])):
                raise ValueError("A14 and mixed subject partitions differ")
            if len(mixed_fold["selected"]) != 2:
                raise ValueError("Mixed selection must contain two seeds per fold")
            pairs = []
            for item in mixed_fold["selected"]:
                seed = item["seed_index"]
                root = f"runs/fold_{fold:02d}/seed_{seed:02d}"
                source = f"{root}/lambda_{item['weight']:g}"
                record = load_json(mixed, f"{source}/selection.json")
                if (record.get("context_protocol") != CONTEXT_PROTOCOL
                        or record.get("training_protocol") != MIXED_TRAINING_PROTOCOL
                        or not record["training_complete"]):
                    raise ValueError("Mixed V2 run is incomplete or from old training protocol")
                if any(set(record[key]) != set(other[role]) for key, role in (
                        ("training_subjects", "training_subjects"),
                        ("validation_subjects", "validation_subjects"),
                        ("test_subjects", "test_subjects"))):
                    raise ValueError("Mixed V2 and frozen A14 subject partitions differ")
                if hashlib.sha256(mixed.read(f"{source}/best_model_state.pt")).hexdigest() != item["checkpoint_sha256"]:
                    raise ValueError("Mixed checkpoint changed after seed selection")
                if (set(record["training_subjects"]) & set(record["validation_subjects"])
                        or set(record["training_subjects"]) & set(record["test_subjects"])):
                    raise ValueError("Mixed subject partition overlap")
                pairs.append(("mixed", mixed, item, record["training_subjects"],
                              f"generated_top2/fold_{fold:02d}/seed_{seed:02d}/"))
            a14_selected = next(entry for entry in rotation["folds"] if entry["fold"] == fold)
            if len(a14_selected["selected"]) != 2 or a14_selected["validation_subjects"] != a14_fold["validation"] or a14_selected["test_subjects"] != a14_fold["test"]:
                raise ValueError("A14 seed selection differs from fold configuration")
            for item in a14_selected["selected"]:
                if hashlib.sha256(a14.read(item["checkpoint"])).hexdigest() != item["checkpoint_sha256"]:
                    raise ValueError("A14 checkpoint changed after seed selection")
                pairs.append(("a14", a14, item, a14_fold["train"],
                              f"generated_top2/fold_{fold:02d}/seed_{item['seed_index']:02d}/"))
            grouped = defaultdict(list)
            for row in prepared["included"]:
                if row["subject"] in pairs[0][3]:
                    grouped[row["label"]].append((row["subject"], datasets[row["trial"]]))
            for name in a14_names:
                trial = Path(name).stem
                if trial[:3] in a14_fold["train"]:
                    grouped["A14"].append((trial[:3], datasets[trial]))
            params = {}
            for activity in LABELS:
                channels = CHANNELS[activity]
                scale, limits, n_pairs = calibration(grouped[activity], channels, fold, activity)
                params[activity] = (scale, limits)
                calib_out.append({"fold": fold, "activity": activity, "training_trials": len(grouped[activity]),
                                  "calibration_subjects": len(set(subject for subject, _ in grouped[activity])),
                                  "real_pair_count": n_pairs, "scales": dict(zip(channels, map(float, scale))),
                                  "limits": limits})
            for family, archive, item, training_subjects, directory in pairs:
                manifest = load_json(archive, directory + "candidate_manifest.json")
                if (manifest["fold"] != fold or manifest["seed_index"] != item["seed_index"]
                        or manifest["checkpoint_sha256"] != item["checkpoint_sha256"]
                        or manifest["context_protocol"] != CONTEXT_PROTOCOL):
                    raise ValueError("Generated manifest differs from selected physics checkpoint")
                if family == "mixed" and manifest.get("training_protocol") != MIXED_TRAINING_PROTOCOL:
                    raise ValueError("Mixed candidate was not generated by the V2 training protocol")
                if family == "mixed" and manifest["selected_physics_weight"] != item["weight"]:
                    raise ValueError("Mixed generation is not selected physics arm")
                seen = set()
                for candidate in manifest["candidates"]:
                    trial = candidate["trial"]
                    activity = candidate["activity"]
                    if (activity not in LABELS or (activity == "A14") != (family == "a14")
                            or trial not in datasets or trial in seen or candidate["source_subject"] not in training_subjects
                            or candidate["source_scope"] not in ("train", "common_train")
                            or candidate["quality_status"] != "ungated"):
                        raise ValueError(f"Candidate source/scope mismatch: {directory}{trial}")
                    if family == "mixed" and (trial not in mixed_by_trial or mixed_by_trial[trial]["label"] != activity):
                        raise ValueError(f"Mixed label mismatch: {trial}")
                    seen.add(trial)
                    channels = CHANNELS[activity]
                    real = datasets[trial]
                    generated_file = directory + candidate["generated_file"]
                    raw = load_npz(archive.read(generated_file))
                    reason = ""
                    try:
                        syn = checked_series(raw, channels)
                        if len(syn["time_s"]) != len(real["time_s"]):
                            raise ValueError("duration differs from real source")
                        for key in ("time_s", *channels):
                            if not np.array_equal(syn[key][:BOUNDARY + 1], real[key][:BOUNDARY + 1]):
                                raise ValueError("observed context differs from real source")
                        boundary = boundary_metrics(syn, channels)
                        scales, limits = params[activity]
                        rest = comparison(syn, real, scales, channels)
                        metrics = {**boundary, **rest}
                        b_keys = list(boundary)
                        k_keys = [name for name in rest if name not in ("normalized_rmse", "normalized_dtw")]
                        passed = {key: bool(value <= limits[key]) for key, value in metrics.items()}
                        source_flag = bool(activity == "A14" and np.max(np.abs(np.diff(real["yaw_rad"]))) > np.deg2rad(30))
                        yaw_direction_flag = bool(activity == "A14"
                                                  and abs(real["yaw_rad"][-1] - real["yaw_rad"][BOUNDARY]) >= np.deg2rad(30)
                                                  and (syn["yaw_rad"][-1] - syn["yaw_rad"][BOUNDARY])
                                                  * (real["yaw_rad"][-1] - real["yaw_rad"][BOUNDARY]) < 0)
                        complete = complete_pass(passed, b_keys, k_keys)
                    except ValueError as exc:
                        metrics, passed, complete, source_flag, yaw_direction_flag = {}, {}, False, False, False
                        reason = str(exc)
                    rows.append({"fold": fold, "activity": activity, "source_subject": candidate["source_subject"],
                                 "trial": trial, "seed_index": item["seed_index"], "family": family,
                                 "motion_label": candidate["motion_label"], "generated_member": generated_file,
                                 "real_source": (str((args.mixed_prepared / mixed_by_trial[trial]["file"]).resolve())
                                                 if family == "mixed" else "a14-results.zip:outputs/real_data_full/rotation/" + trial + ".npz"),
                                 "checkpoint_sha256": item["checkpoint_sha256"], "complete_pass": bool(complete),
                                 "detector_eligible": bool(complete and not source_flag and not yaw_direction_flag),
                                 "source_yaw_step_flag": source_flag,
                                 "yaw_direction_review_flag": yaw_direction_flag, "error": reason,
                                 "metrics": metrics, "checks": passed})
        if len(rows) != 3042:
            raise ValueError(f"Candidate coverage {len(rows)} differs from expected 2702 + 340")
    (args.output / "calibration.json").write_text(json.dumps({
        "protocol": "train_only_complete_pass_v1", "boundary_frame": BOUNDARY,
        "source_experiment": "Mixed_ADL_A14_CompletePass_Gate_V2",
        "mixed_training_protocol": MIXED_TRAINING_PROTOCOL,
        "calibration": calib_out, "boundary_quantile": 0.99, "comparison_quantile": 0.95,
        "max_real_pairs": CALIBRATION_PAIRS,
        "mixed_prepared_array_sha256": mixed_array_hashes,
        "mixed_results_sha256": hashlib.sha256(args.mixed_results.read_bytes()).hexdigest(),
        "a14_results_sha256": hashlib.sha256(args.a14_results.read_bytes()).hexdigest(),
    }, indent=2) + "\n")
    with (args.output / "candidate_gate.jsonl").open("w") as target:
        for row in rows:
            target.write(json.dumps(row, allow_nan=False) + "\n")
    summary = defaultdict(lambda: {"total": 0, "passed": 0, "eligible": 0})
    for row in rows:
        bucket = summary[(row["fold"], row["activity"])]
        bucket["total"] += 1
        bucket["passed"] += row["complete_pass"]
        bucket["eligible"] += row["detector_eligible"]
    with (args.output / "pass_summary.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["fold", "activity", "total", "passed", "detector_eligible", "pass_rate"])
        for (fold, activity), count in sorted(summary.items()):
            writer.writerow([fold, activity, count["total"], count["passed"], count["eligible"],
                             f"{count['passed'] / count['total']:.6f}"])
    print(f"Audited {len(rows)} candidates; complete pass {sum(x['complete_pass'] for x in rows)}; "
          f"detector eligible {sum(x['detector_eligible'] for x in rows)}. See {args.output}")


if __name__ == "__main__":
    main()
