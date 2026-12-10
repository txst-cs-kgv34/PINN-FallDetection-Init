"""Audit materialized data, fold isolation, and every planned exact batch quota."""
from collections import Counter
import json
from pathlib import Path

import detector_core as core
from ratio_sampler import ActivityFamilyBatchSampler, ADL_ACTIVITIES, FALL_ACTIVITIES


HERE = Path(__file__).resolve().parent


def main():
    config = core.load_config(HERE / "config.json")
    root = Path(config["data_root"])
    info = json.loads((root / "dataset_info.json").read_text())
    rows = core.read_manifest(root)
    if len(rows) != 2906 or info["real_count"] != 459 or info["eligible_synthetic_count"] != 2447:
        raise ValueError("Incomplete prepared GATE dataset")
    if len({r["sample_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate sample IDs")
    counts = Counter(r["source_kind"] for r in rows)
    if counts != {"real_fall": 306, "real_adl": 153, "synthetic_fall": 1741, "synthetic_adl": 706}:
        raise ValueError(f"Unexpected candidate coverage: {counts}")
    for row in rows:
        path = root / row["data_file"]
        values, mask = core.load_trajectory(str(path.resolve()))
        if len(values) != int(row["sample_count"]) or not mask.all() or row["source_kind"].startswith("synthetic_") and row["detector_eligible"] != "true":
            raise ValueError(f"Invalid trajectory: {path}")
    for fold_index in range(5):
        for condition, quota in config["conditions"].items():
            split, subjects = core.split_rows(rows, config, fold_index, bool(quota["synthetic_falls"] or quota["synthetic_adls"]))
            if any(r["source_kind"].startswith("synthetic_") for part in ("validation", "test") for r in split[part]):
                raise ValueError("Synthetic held-out example")
            train = split["train"]
            kinds = [r["source_kind"] for r in train]
            if condition == "real_only" and any(k.startswith("synthetic_") for k in kinds):
                raise ValueError("Baseline includes synthetic training examples")
            scaler = core.fit_real_training_scaler(train, root)
            ds = core.TrajectoryWindowDataset(train, root, scaler, 64, 32, True, 4)
            sampled = [ds.rows[s.row_index] for s in ds.specs]
            sampler = ActivityFamilyBatchSampler(ds.labels, [r["source_kind"] for r in sampled],
                                                  [r["activity"] for r in sampled],
                                                  [r["source_real_trial"] for r in sampled], 60, 4, 11, **quota)
            for batch in sampler:
                actual = Counter(sampled[i]["source_kind"] for i in batch)
                if any(actual[kind] != count for kind, count in sampler.counts.items()):
                    raise ValueError(f"Batch ratio mismatch: fold {fold_index + 1}, {condition}")
                for kind in ("real_fall", "synthetic_fall", "real_adl", "synthetic_adl"):
                    if not sampler.counts[kind]:
                        continue
                    activity_counts = Counter(sampled[i]["activity"] for i in batch if sampled[i]["source_kind"] == kind)
                    expected = FALL_ACTIVITIES if kind.endswith("fall") else ADL_ACTIVITIES
                    if set(activity_counts) != set(expected) or max(activity_counts.values()) - min(activity_counts.values()) > 1:
                        raise ValueError(f"Activity imbalance: {activity_counts}")
    print(f"PASS: {len(rows)} trajectories; 5 subject folds, 7 conditions, exact 30+30 batches")


if __name__ == "__main__":
    main()
