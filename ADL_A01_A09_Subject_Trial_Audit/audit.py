#!/usr/bin/env python3
"""Audit A01–A09 young-subject skeleton trials before detector preparation."""

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
ACTIVITIES = [f"A{i:02d}" for i in range(1, 10)]
TRIAL = re.compile(r"S(?P<subject>\d+)A(?P<activity>0[1-9])T(?P<trial>\d+)\.csv$", re.I)
FOLDER = re.compile(r"S(?P<subject>\d+)_ADLSamples$", re.I)
KNOWN_EXCLUDED = {
    "S23A08T01", "S23A08T02", "S23A08T03",
    "S45A09T01", "S49A09T01", "S49A09T04",
}


def sources(directory, archive):
    if archive:
        with zipfile.ZipFile(archive) as handle:
            for member in sorted(handle.infolist(), key=lambda item: item.filename):
                parts = member.filename.split("/")
                if member.is_dir() or "__MACOSX" in parts or member.filename.endswith(".DS_Store"):
                    continue
                if len(parts) < 2 or not FOLDER.fullmatch(parts[-2]) or not parts[-1].lower().endswith(".csv"):
                    continue
                yield member.filename, handle.read(member)
    else:
        for path in sorted(directory.rglob("*.csv")):
            if FOLDER.fullmatch(path.parent.name) and not path.name.startswith("._"):
                yield str(path), path.read_bytes()


def inspect(path, raw):
    parts = path.replace("\\", "/").split("/")
    folder = FOLDER.fullmatch(parts[-2])
    match = TRIAL.fullmatch(parts[-1])
    if not match or not folder:
        return None
    subject = "S" + match["subject"]
    if subject != "S" + folder["subject"]:
        return dict(subject=subject, activity="A" + match["activity"], trial=parts[-1][:-4],
                    source=path, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                    frames=0, duration_s="", status="subject_mismatch", review_flags="")
    trial = parts[-1][:-4]
    row = dict(subject=subject, activity="A" + match["activity"], trial=trial,
               source=path, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
               frames=0, duration_s="", status="usable", review_flags="")
    if not raw.strip():
        row["status"] = "empty_file"
        return row
    try:
        pose = np.loadtxt(io.BytesIO(raw), delimiter=",", ndmin=2)
    except (ValueError, UnicodeError) as exc:
        row["status"] = "parse_error"
        row["review_flags"] = str(exc).replace("\n", " ")[:150]
        return row
    row["frames"] = len(pose)
    row["duration_s"] = f"{len(pose) / 30:.3f}"
    if pose.shape[1] != 96:
        row["status"] = "wrong_column_count"
    elif len(pose) < 5:
        row["status"] = "too_few_frames"
    elif not np.isfinite(pose).all():
        row["status"] = "nonfinite_values"
    elif not np.any(pose):
        row["status"] = "all_zero"
    else:
        # Camera coordinates are in millimetres; a large pelvis jump is a review
        # flag, not an automatic trial exclusion.
        pelvis_step_m = np.linalg.norm(np.diff(pose[:, :3], axis=0), axis=1).max(initial=0) / 1000
        flags = []
        if pelvis_step_m > 0.5:
            flags.append(f"pelvis_step_gt_0.5m:{pelvis_step_m:.3f}m")
        if np.any(np.all(pose == 0, axis=1)):
            flags.append("all_zero_frame")
        row["review_flags"] = ";".join(flags)
    if trial in KNOWN_EXCLUDED:
        row["status"] = "previously_excluded" if row["status"] == "usable" else row["status"]
        row["review_flags"] = ";".join(filter(None, [row["review_flags"], "prior_mixed_experiment_exclusion"]))
    return row


def write_csv(path, rows, fields):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def fold_tiers(plans, trials):
    by_subject = defaultdict(Counter)
    for row in trials:
        if row["status"] == "usable":
            by_subject[row["subject"]][row["activity"]] += 1
    output = []
    for plan in plans:
        if plan["synthetic_percent"] != 0:
            continue
        subjects = plan["active_subjects"]
        counts = Counter()
        for subject in subjects:
            counts.update(by_subject[subject])
        output.append(dict(fold=plan["fold"], fall_subject_tier=plan["subjects"],
                           active_subjects=";".join(subjects), adl_subjects_with_trials=sum(bool(by_subject[s]) for s in subjects),
                           usable_adl_trials=sum(counts.values()),
                           **{a: counts[a] for a in ACTIVITIES},
                           missing_activities=";".join(a for a in ACTIVITIES if counts[a] == 0)))
    return sorted(output, key=lambda row: (row["fold"], -row["fall_subject_tier"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--adl-root", type=Path, default=HERE.parent / "ADLSamples")
    source.add_argument("--adl-zip", type=Path)
    parser.add_argument("--plans", type=Path, default=HERE.parent / "CoM_Transformer_FallScarcity_FrozenDeepONet" / "prepared" / "plans.json")
    parser.add_argument("--output", type=Path, default=HERE / "audit_results")
    args = parser.parse_args()
    if args.adl_zip and not args.adl_zip.is_file():
        parser.error(f"Missing archive: {args.adl_zip}")
    if not args.adl_zip and not args.adl_root.is_dir():
        parser.error(f"Missing ADLSamples directory: {args.adl_root}")
    trials = [row for path, raw in sources(args.adl_root, args.adl_zip) if (row := inspect(path, raw))]
    if not trials:
        parser.error("No A01–A09 files found under S*_ADLSamples")
    seen = Counter(row["trial"] for row in trials)
    for row in trials:
        if seen[row["trial"]] > 1:
            row["status"] = "duplicate_trial_id"
    trials.sort(key=lambda row: (row["subject"], row["activity"], row["trial"]))
    subjects = sorted({row["subject"] for row in trials})
    subject_rows = []
    detail_rows = []
    for subject in subjects:
        subset = [row for row in trials if row["subject"] == subject]
        counts = Counter(row["activity"] for row in subset if row["status"] == "usable")
        subject_rows.append(dict(subject=subject, usable_total=sum(counts.values()),
                                 flagged_or_excluded=len(subset) - sum(counts.values()),
                                 **{a: counts[a] for a in ACTIVITIES}))
        for activity in ACTIVITIES:
            activity_rows = [row for row in subset if row["activity"] == activity]
            present = {row["trial"] for row in activity_rows}
            detail_rows.append(dict(subject=subject, activity=activity,
                                    present_trials=";".join(sorted(present)),
                                    usable_trials=";".join(sorted(row["trial"] for row in activity_rows if row["status"] == "usable")),
                                    missing_T01_T05=";".join(f"{subject}{activity}T{i:02d}" for i in range(1, 6)
                                                             if f"{subject}{activity}T{i:02d}" not in present)))
    plans = json.loads(args.plans.read_text()) if args.plans.is_file() else None
    tiers = fold_tiers(plans, trials) if plans else []
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "trial_audit.csv", trials,
              ["subject", "activity", "trial", "source", "bytes", "sha256", "frames", "duration_s", "status", "review_flags"])
    write_csv(args.output / "subject_activity_counts.csv", subject_rows,
              ["subject", "usable_total", "flagged_or_excluded", *ACTIVITIES])
    write_csv(args.output / "subject_activity_detail.csv", detail_rows,
              ["subject", "activity", "present_trials", "usable_trials", "missing_T01_T05"])
    if plans:
        write_csv(args.output / "fold_tier_counts.csv", tiers,
                  ["fold", "fall_subject_tier", "active_subjects", "adl_subjects_with_trials", "usable_adl_trials", *ACTIVITIES, "missing_activities"])
    usable = Counter(row["activity"] for row in trials if row["status"] == "usable")
    fall_cohort = {subject for plan in plans for subject in plan["subject_order"]} if plans else set()
    report = dict(input=str(args.adl_zip or args.adl_root), plans=str(args.plans) if plans else None,
                  sample_rate_hz=30, coordinate_columns=96, activities=ACTIVITIES,
                  total_files=len(trials), young_subjects=subjects,
                  status_counts=dict(Counter(row["status"] for row in trials)),
                  usable_trials_by_activity={a: usable[a] for a in ACTIVITIES},
                  missing_activities=[a for a in ACTIVITIES if usable[a] == 0],
                  fall_subjects_without_adl=sorted(fall_cohort - set(subjects)),
                  adl_subjects_without_falls=sorted(set(subjects) - fall_cohort) if plans else [],
                  trials_with_review_flags=sum(bool(row["review_flags"]) for row in trials),
                  fold_tier_rows=len(tiers))
    (args.output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
