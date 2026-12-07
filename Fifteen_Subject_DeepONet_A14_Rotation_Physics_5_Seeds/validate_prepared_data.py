#!/usr/bin/env python3
"""Verify the 49 prepared A14 rotation records and conditioning arrays."""

import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("smoke", "full"), default="full")
    args = parser.parse_args()
    root = ROOT / "outputs" / f"real_data_{args.mode}"
    trials = json.loads((root / "rotation_manifest.json").read_text())["included_trials"]
    if len(trials) != 49 or any(row["activity"] != "A14" for row in trials):
        raise ValueError("Expected exactly 49 A14 trials")
    required = {"time_s", "theta_rad", "x_m", "yaw_rad", "valid_mask",
                "physics_mask", "initial_state", "demographics", "mass_kg",
                "height_m", "fall_direction", "activity_vector"}
    for row in trials:
        path = root / "rotation" / row["data_file"]
        with np.load(path, allow_pickle=False) as data:
            if not required <= set(data.files):
                raise ValueError(f"{path}: missing arrays")
            n = len(data["time_s"])
            if data["initial_state"].shape != (6,) or data["activity_vector"].shape != (4,):
                raise ValueError(f"{path}: checkpoint-incompatible conditioning")
            for key in ("time_s", "theta_rad", "x_m", "yaw_rad", "valid_mask", "physics_mask"):
                if data[key].shape != (n,) or not np.isfinite(data[key]).all():
                    raise ValueError(f"{path}: invalid {key}")
            if np.any(data["physics_mask"] > data["valid_mask"]):
                raise ValueError(f"{path}: physics mask exceeds valid mask")
    print("PASS: 49 A14 rotation trials; arrays and masks valid")


if __name__ == "__main__":
    main()
