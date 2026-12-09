#!/usr/bin/env python3
"""Prepare existing fall CoM records and ADL skeletons for the shared operator."""

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np

from mixed_core import BASE, HERE, config
from audit_adapter.skeleton_model import com_proxy, segment_model
from audit_adapter.subject_frame import normalize, to_subject_frame
from prepare_data import initial_state, pad, target_grid


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def camera_vertical_frame(pose):
    """Orient from the first five frames only, including seated TUG starts."""
    first = np.median(pose[:5], axis=0)
    vertical = np.array([0.0, -1.0, 0.0])
    lateral = first[22] - first[18]
    lateral -= np.dot(lateral, vertical) * vertical
    lateral = normalize(lateral, "initial hip lateral")
    forward = normalize(np.cross(lateral, vertical), "initial forward")
    nose = first[27] - first[26]
    nose -= np.dot(nose, vertical) * vertical
    nose -= np.dot(nose, lateral) * lateral
    if np.linalg.norm(nose) > 1e-8 and np.dot(forward, nose) < 0:
        forward = -forward
    return {
        "origin_camera_m": (first[21] + first[25]) / 2,
        "basis_camera_columns": np.column_stack([lateral, vertical, forward]),
    }


def prepared_adl(raw, subject, label, demo, settings):
    pose = np.loadtxt(io.BytesIO(raw), delimiter=",", ndmin=2)
    if pose.shape[1] != 96 or not np.isfinite(pose).all():
        raise ValueError(f"{subject} {label}: invalid 32-joint skeleton")
    pose = pose.reshape(-1, 32, 3) * 0.001
    frame = camera_vertical_frame(pose)
    body = to_subject_frame(pose, frame)
    com = to_subject_frame(com_proxy(pose, segment_model(demo["Gender"].lower()))[0], frame)
    foot = (body[:, 21] + body[:, 25]) / 2
    pivot = foot[0]
    # A08 uses the forward direction fixed by the initial pose; A09 shares it.
    direction = np.array([0.0, 1.0], dtype=np.float32)
    x = (com[:, [0, 2]] - pivot[[0, 2]]) @ direction
    y = com[:, 1] - pivot[1]
    theta = np.unwrap(np.arctan2(x, y))
    source_time, target_time = target_grid(len(pose), 30.0, 100.0)
    theta = np.interp(target_time, source_time, theta)
    x = np.interp(target_time, source_time, x)
    x -= np.median(x[:min(50, len(x))])
    count = int(100 * settings["data"]["horizon_s"]) + 1
    if len(x) > count:
        raise ValueError(f"{subject} {label}: trial exceeds {settings['data']['horizon_s']} s")
    valid = np.zeros(count, dtype=np.float32)
    valid[:len(x)] = 1
    physics = valid.copy()
    physics[max(0, len(x) - 3):] = 0
    state = initial_state([theta, x], 100, 11)
    weight = float(demo["Weight(lb)"]) * 0.45359237
    height = (12 * int(demo["Height(ft)"]) + int(demo["(inch)"])) * 0.0254
    onehot = np.zeros(len(settings["activity_labels"]), dtype=np.float32)
    onehot[settings["activity_labels"].index(label)] = 1
    return {
        "time_s": np.arange(count, dtype=np.float32) / 100,
        "theta_rad": pad(theta, count)[0], "x_m": pad(x, count)[0],
        "valid_mask": valid, "physics_mask": physics, "initial_state": state,
        "demographics": np.array([weight / 80, height / 1.70], np.float32),
        "mass_kg": np.float32(weight), "height_m": np.float32(height),
        "fall_direction": direction, "activity_vector": onehot,
    }


def prepared_fall(source, entry, settings):
    label = entry["activity"]
    with np.load(source, allow_pickle=False) as data:
        count = int(100 * settings["data"]["horizon_s"]) + 1
        old_valid = data["valid_mask"]
        if len(old_valid) > count:
            raise ValueError(f"{source}: horizon too short")
        onehot = np.zeros(len(settings["activity_labels"]), dtype=np.float32)
        onehot[settings["activity_labels"].index(label)] = 1
        theta = data["theta_rad"][:int(old_valid.sum())]
        x = data["x_m"][:int(old_valid.sum())]
        return {
            "time_s": np.arange(count, dtype=np.float32) / 100,
            "theta_rad": pad(theta, count)[0],
            "x_m": pad(x, count)[0],
            "valid_mask": np.pad(old_valid, (0, count - len(old_valid))),
            "physics_mask": np.pad(data["physics_mask"], (0, count - len(old_valid))),
            "initial_state": data["initial_state"], "demographics": data["demographics"],
            "mass_kg": data["mass_kg"], "height_m": data["height_m"],
            "fall_direction": data["fall_direction"],
            "activity_vector": onehot,
        }


def adl_sources(directory, archive):
    pattern = re.compile(r"ADLSamples/(S\d+)_(ADLSamples|TUGSamples)/(S\d+A(08|09)T\d+)\.csv$")
    if archive:
        with zipfile.ZipFile(archive) as z:
            for name in sorted(z.namelist()):
                match = pattern.fullmatch(name)
                if match:
                    yield match.groups(), z.read(name), name
    else:
        for path in sorted(directory.glob("S*_*Samples/*.csv")):
            name = "ADLSamples/" + path.relative_to(directory).as_posix()
            match = pattern.fullmatch(name)
            if match:
                yield match.groups(), path.read_bytes(), str(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--adl-root", type=Path, default=HERE.parent / "ADLSamples")
    parser.add_argument("--adl-zip", type=Path)
    args = parser.parse_args()
    settings, _ = config()
    with (HERE.parent / "human_subjects_demographics.csv").open(newline="") as handle:
        demographics = {r["Participant#"]: r for r in csv.DictReader(handle)}
    dest = HERE / "prepared"
    dest.mkdir(exist_ok=True)
    rows = []
    excluded = []
    for (subject, folder, trial, activity), raw, source in adl_sources(args.adl_root, args.adl_zip):
        label = "A08_TUG" if folder == "TUGSamples" else "A08_WALK" if activity == "08" else "A09_SITSTAND"
        if trial in settings["excluded_trials"]:
            excluded.append({"trial": trial, "source": source, "reason": "preidentified discontinuity or incomplete sit/stand"})
            continue
        data = prepared_adl(raw, subject, label, demographics[subject], settings)
        np.savez_compressed(dest / (trial + ".npz"), **data)
        rows.append({"subject": subject, "trial": trial, "label": label, "file": trial + ".npz",
                     "source": source, "sha256": sha256(raw), "usable_samples": int(data["valid_mask"].sum())})
    if not rows:
        raise ValueError("No A08/A09 ADL records found; provide --adl-root or --adl-zip")
    path = BASE / "outputs" / "real_data_full"
    manifest = json.loads((path / "planar_manifest.json").read_text())
    for entry in manifest["included_trials"]:
        label = entry["activity"]
        source = path / "planar" / entry["data_file"]
        data = prepared_fall(source, entry, settings)
        np.savez_compressed(dest / (entry["trial"] + ".npz"), **data)
        rows.append({"subject": entry["subject"], "trial": entry["trial"], "label": label,
                     "file": entry["trial"] + ".npz", "source": str(source),
                     "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                     "usable_samples": int(data["valid_mask"].sum())})
    report = {"included": rows, "excluded": excluded, "counts": dict(Counter(r["label"] for r in rows)),
              "coordinate_note": "ADL: first-five-frame anatomical forward with camera vertical; falls: existing prepared axes",
              "target_rate_hz": 100, "horizon_s": settings["data"]["horizon_s"]}
    (dest / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Prepared", len(rows), "trials:", report["counts"], "; excluded", len(excluded))


if __name__ == "__main__":
    main()
