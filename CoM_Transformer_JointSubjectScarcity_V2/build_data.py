"""Prepare the reviewed young ADLs and reuse reviewed fall/gated arrays."""
import argparse
import csv
import hashlib
import io
import json
import os
import shutil
from pathlib import Path

import numpy as np

from audit_adapter.skeleton_model import com_proxy, segment_model
from audit_adapter.subject_frame import to_subject_frame
import detector_core as core
import scarcity as sc

YOUNG_ADLS = {"A01", "A02", "A03", "A05", "A06", "A07", "A08", "A09"}
NEW_ADLS = YOUNG_ADLS - {"A08", "A09"}


def frame_from_start(pose):
    first = np.median(pose[:5], axis=0)
    vertical = np.array([0.0, -1.0, 0.0])
    lateral = first[22] - first[18]
    lateral -= np.dot(lateral, vertical) * vertical
    lateral /= np.linalg.norm(lateral)
    forward = np.cross(lateral, vertical)
    forward /= np.linalg.norm(forward)
    nose = first[27] - first[26]
    nose -= np.dot(nose, vertical) * vertical
    nose -= np.dot(nose, lateral) * lateral
    if np.linalg.norm(nose) > 1e-8 and np.dot(forward, nose) < 0:
        forward = -forward
    return {"origin_camera_m": (first[21] + first[25]) / 2,
            "basis_camera_columns": np.column_stack([lateral, vertical, forward])}


def trajectory(raw, gender):
    pose = np.loadtxt(io.BytesIO(raw), delimiter=",", ndmin=2).reshape(-1, 32, 3) * .001
    frame = frame_from_start(pose)
    body = to_subject_frame(pose, frame)
    com = to_subject_frame(com_proxy(pose, segment_model(gender.lower()))[0], frame)
    pivot = ((body[:, 21] + body[:, 25]) / 2)[0]
    x = com[:, 2] - pivot[2]
    y = com[:, 1] - pivot[1]
    theta = np.unwrap(np.arctan2(x, y))
    source_time = np.arange(len(pose), dtype=np.float64) / 30
    count100 = int(round(source_time[-1] * 100)) + 1
    time100 = np.arange(count100, dtype=np.float64) / 100
    time100[-1] = min(time100[-1], source_time[-1])
    x100 = np.interp(time100, source_time, x)
    theta100 = np.interp(time100, source_time, theta)
    x100 -= np.median(x100[:min(50, len(x100))])
    time30 = np.arange(int(np.floor(time100[-1] * 30 + 1e-8)) + 1) / 30
    return dict(time_s=time30.astype(np.float32),
                theta_rad=np.interp(time30, time100, theta100).astype(np.float32),
                x_m=np.interp(time30, time100, x100).astype(np.float32),
                valid_mask=np.ones(len(time30), dtype=np.uint8))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--adl-root", type=Path)
    p.add_argument("--demographics", type=Path)
    a = p.parse_args()
    cfg = sc.load()
    root = Path(cfg["data_root"])
    if root.exists():
        raise FileExistsError(f"{root} already exists; preparation requires a fresh destination")
    source = Path(cfg["source_data_root"])
    if sc.digest(source / "dataset_manifest.csv") != cfg["expected_manifest_sha256"]:
        raise ValueError("Reviewed source detector manifest changed")
    info = json.loads((source / "dataset_info.json").read_text())
    original = info["folds"]
    audit = list(csv.DictReader(Path(cfg["audit_csv"]).open(newline="")))
    young = {r["trial"]: r for r in audit if r["status"] == "usable" and r["activity"] in YOUNG_ADLS}
    if len(young) != 540 or {r["activity"] for r in young.values()} != YOUNG_ADLS:
        raise ValueError("Expected the reviewed 540 young ADL trials across eight activities")
    subjects = {r["subject"] for r in young.values()} | {"S59"}
    for i, fold in enumerate(original):
        for role in ("train", "validation", "test"):
            if cfg["folds"][i][role] != [s for s in fold[role] if s in subjects]:
                raise ValueError("Young-subject fold assignments differ from the frozen source")
    demo_path = a.demographics or sc.HERE.parent / "human_subjects_demographics.csv"
    demo = {r["Participant#"]: r for r in csv.DictReader(demo_path.open(newline=""))}
    adl_root = a.adl_root or Path(cfg["adl_root"])
    rows = []
    try:
        for row in core.read_manifest(source):
            kind = row["source_kind"]
            if kind not in ("real_fall", "synthetic_fall", "real_adl"):
                continue
            if kind == "real_adl" and row["trial"] not in young:
                continue
            if kind == "real_adl" and row["activity_code"] not in {"A08", "A09"}:
                raise ValueError("Unexpected real ADL in reviewed source")
            if kind == "real_fall" and row["subject"] not in subjects:
                raise ValueError("Unexpected fall subject outside reviewed cohort")
            if kind == "synthetic_fall" and row["source_subject"] not in subjects:
                raise ValueError("Unexpected synthetic fall source")
            src = source / row["data_file"]
            dst = root / row["data_file"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)
            rows.append(row)
        reused = {r["trial"] for r in rows if r["source_kind"] == "real_adl"}
        if reused != {t for t, r in young.items() if r["activity"] in {"A08", "A09"}}:
            raise ValueError("Reviewed A08/A09 young trial set differs from the source dataset")
        for trial, checked in sorted(young.items()):
            if checked["activity"] not in NEW_ADLS:
                continue
            raw_path = adl_root / f'{checked["subject"]}_ADLSamples' / f"{trial}.csv"
            raw = raw_path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != checked["sha256"]:
                raise ValueError(f"Audit hash mismatch: {trial}")
            subject, activity = checked["subject"], checked["activity"]
            signal = trajectory(raw, demo[subject]["Gender"])
            if len(signal["time_s"]) < 2 or not np.isfinite(signal["theta_rad"]).all() or not np.isfinite(signal["x_m"]).all():
                raise ValueError(f"Invalid CoM: {trial}")
            relative = f"trials/real_adl/REAL_{trial}.npz"
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(path, **signal)
            rows.append(dict(sample_id=f"REAL_{trial}", source_kind="real_adl", generator_fold="",
                             detector_eligible="", subject=subject, source_subject=subject,
                             split_group=subject, source_real_trial=trial, trial=trial,
                             activity=activity, activity_code=activity, label=0, data_file=relative,
                             sample_count=len(signal["time_s"]), duration_s=float(signal["time_s"][-1]),
                             sample_rate_hz=30))
        fields = list(dict.fromkeys(k for row in rows for k in row))
        with (root / "dataset_manifest.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        core.write_json(root / "dataset_info.json", dict(folds=cfg["folds"],
            source_manifest_sha256=cfg["expected_manifest_sha256"],
            audit_csv_sha256=sc.digest(cfg["audit_csv"]),
            activities=sorted(YOUNG_ADLS), coordinate_convention="Initial-camera vertical and fixed first-five-frame body forward; CoM relative to initial foot midpoint"))
        print(f"Prepared {len(rows)} real and synthetic records; {len(young)} young ADL trials")
    except BaseException:
        shutil.rmtree(root)
        raise


if __name__ == "__main__":
    main()
