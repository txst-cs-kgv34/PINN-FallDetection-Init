"""Use the existing planar operator and residual with eight activity conditions."""

import json
import sys
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "Fifteen_Subject_DeepONet_A10_A13_Activity_Specific_Physics_V2_5_Seeds"
ROTATION = HERE.parent / "Fifteen_Subject_DeepONet_A10_A13_Unified_A14_Rotation_Physics_5_Seeds"
sys.path.insert(0, str(BASE))
import operator_core as core  # noqa: E402


def config():
    settings = json.loads((HERE / "config.json").read_text())
    base = json.loads((BASE / "experiment.json").read_text())
    base["data"]["horizon_s"] = settings["data"]["horizon_s"]
    base["model"]["activity_count"] = len(settings["activity_labels"])
    # Walking can travel metres relative to the fixed initial foot pivot.
    base["model"]["x_scale_m"] = 1.0
    base["training"]["use_physics"] = True
    base["training"]["cartpole_physics_weight"] = settings["training"]["physics_weight"]
    return settings, base


def split(settings, base, fold_id):
    original = next(f for f in base["folds"] if f["id"] == fold_id)
    older = ["S16", "S17", "S19", "S23", "S26"]
    test_old = older[fold_id - 1]
    val_old = older[fold_id % len(older)]
    groups = {
        "train": [*original["train"], "S31" if "S59" in original["train"] else None,
                  *(s for s in older if s not in (test_old, val_old))],
        "validation": [*original["validation"], "S31" if "S59" in original["validation"] else None, val_old],
        "test": [*original["test"], "S31" if "S59" in original["test"] else None, test_old],
    }
    return {key: [s for s in value if s is not None] for key, value in groups.items()}


def records(settings):
    manifest = json.loads((HERE / "prepared" / "manifest.json").read_text())
    output = []
    for row in manifest["included"]:
        with np.load(HERE / "prepared" / row["file"], allow_pickle=False) as data:
            output.append(core.RealRecord(
                subject=row["subject"], trial=row["trial"], activity=row["label"],
                model_group="planar", time_s=data["time_s"].astype(np.float32),
                theta_rad=data["theta_rad"].astype(np.float32),
                x_m=data["x_m"].astype(np.float32),
                yaw_rad=np.zeros_like(data["theta_rad"], dtype=np.float32),
                valid_mask=data["valid_mask"].astype(np.float32),
                physics_mask=data["physics_mask"].astype(np.float32),
                initial_state=data["initial_state"].astype(np.float32),
                demographics=data["demographics"].astype(np.float32),
                mass_kg=float(data["mass_kg"]), height_m=float(data["height_m"]),
                fall_direction=data["fall_direction"].astype(np.float32),
                activity_vector=data["activity_vector"].astype(np.float32),
            ))
    return output


def model(base):
    return core.create_model(base, "planar")
