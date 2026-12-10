"""Materialize all V2 GATE-eligible θ/x trajectories for exact batch-ratio experiments."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

from gate import CHANNELS, MIXED_TRAINING_PROTOCOL, load_json, load_npz, real_array
from prepare_detector import resample, write_trial


HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate-results", type=Path, required=True)
    parser.add_argument("--mixed-results", type=Path, required=True)
    parser.add_argument("--a14-results", type=Path, required=True)
    parser.add_argument("--mixed-prepared", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=HERE / "data")
    args = parser.parse_args()
    if args.output.exists() and any(args.output.iterdir()):
        raise FileExistsError("Data directory exists; preparation never silently overwrites files")
    config = json.loads((HERE / "config.json").read_text())
    with (zipfile.ZipFile(args.gate_results) as gate_zip,
          zipfile.ZipFile(args.mixed_results) as mixed_zip,
          zipfile.ZipFile(args.a14_results) as a14_zip):
        gate_config = load_json(gate_zip, "gate_results/calibration.json")
        if (gate_config["source_experiment"] != "Mixed_ADL_A14_CompletePass_Gate_V2"
                or gate_config["mixed_training_protocol"] != MIXED_TRAINING_PROTOCOL
                or gate_config["protocol"] != "train_only_complete_pass_v1"
                or gate_config["mixed_results_sha256"] != digest(args.mixed_results)
                or gate_config["a14_results_sha256"] != digest(args.a14_results)):
            raise ValueError("Generator archives differ from the reviewed V2 GATE run")
        candidate_rows = [json.loads(line) for line in gate_zip.read("gate_results/candidate_gate.jsonl").splitlines()]
        if len(candidate_rows) != 3042 or sum(bool(x["detector_eligible"]) for x in candidate_rows) != 2447:
            raise ValueError("Incomplete or unexpected V2 GATE report")
        summary = list(csv.DictReader(io.StringIO(gate_zip.read("gate_results/pass_summary.csv").decode())))
        if len(summary) != 40:
            raise ValueError("Expected 40 activity/fold summary cells")
        mixed_manifest = load_json(mixed_zip, "prepared/manifest.json")["included"]
        local = json.loads((args.mixed_prepared / "manifest.json").read_text())["included"]
        if {x["trial"]: (x["file"], x["label"], x["usable_samples"]) for x in local} != {
                x["trial"]: (x["file"], x["label"], x["usable_samples"]) for x in mixed_manifest}:
            raise ValueError("Mixed prepared manifest differs from generator archive")
        selected = load_json(mixed_zip, "runs/selected_physics_seeds.json")
        if selected["training_protocol"] != MIXED_TRAINING_PROTOCOL:
            raise ValueError("Mixed experiment is not V2")
        a14_config = load_json(a14_zip, "experiment.json")
        for fold, (entry, a14_fold) in enumerate(zip(config["folds"], a14_config["folds"]), 1):
            chosen = next(x for x in selected["folds"] if x["fold"] == fold)["selected"][0]
            run = (f"runs/fold_{fold:02d}/seed_{chosen['seed_index']:02d}/"
                   f"lambda_{chosen['weight']:g}/selection.json")
            training = load_json(mixed_zip, run)
            if any(set(entry[role]) != set(training[f"{role if role != 'train' else 'training'}_subjects"])
                   for role in ("train", "validation", "test")):
                raise ValueError(f"Detector fold {fold} differs from mixed V2 subjects")
            if any(not set(a14_fold[role]) <= set(entry[role]) for role in ("train", "validation", "test")):
                raise ValueError(f"Detector fold {fold} differs from aligned A14 subjects")

        records = []
        real = {}
        for item in local:
            trial = item["trial"]
            source = args.mixed_prepared / item["file"]
            if digest(source) != gate_config["mixed_prepared_array_sha256"][trial]:
                raise ValueError(f"Real source changed after GATE: {trial}")
            real[trial] = (item["label"], item["subject"], load_npz(source.read_bytes()))
        a14_files = sorted(name for name in a14_zip.namelist()
                           if name.startswith("outputs/real_data_full/rotation/") and name.endswith(".npz"))
        if len(real) != 410 or len(a14_files) != 49:
            raise ValueError("Expected 410 mixed and 49 A14 real trajectories")
        for name in a14_files:
            trial = Path(name).stem
            real[trial] = ("A14", trial[:3], load_npz(a14_zip.read(name)))
        for trial, (activity, subject, raw) in sorted(real.items()):
            signal = real_array(raw, CHANNELS[activity])
            relative = Path("trials") / ("real_fall" if activity.startswith("A1") else "real_adl") / f"REAL_{trial}.npz"
            metadata = {"sample_id": f"REAL_{trial}", "source_kind": relative.parent.name,
                        "generator_fold": "", "generator_seed": "", "checkpoint_sha256": "",
                        "detector_eligible": "", "gate_protocol": ""}
            records.append((metadata, trial, subject, activity, signal, raw, relative))
        seen = set()
        for item in candidate_rows:
            if not item["detector_eligible"]:
                continue
            fold, trial, activity, seed = (item[k] for k in ("fold", "trial", "activity", "seed_index"))
            key = (fold, trial, seed)
            if (key in seen or trial not in real or activity != real[trial][0]
                    or item["source_subject"] != real[trial][1]
                    or item["source_subject"] not in config["folds"][fold - 1]["train"]
                    or not item["complete_pass"] or item["source_yaw_step_flag"] or item["yaw_direction_review_flag"]):
                raise ValueError(f"Invalid eligible candidate: {key}")
            seen.add(key)
            source_zip = mixed_zip if item["family"] == "mixed" else a14_zip
            if (item["family"] == "a14") != (activity == "A14"):
                raise ValueError(f"Candidate family/activity mismatch: {key}")
            member = item["generated_member"]
            if member not in source_zip.namelist():
                raise ValueError(f"Missing generator array: {member}")
            raw = load_npz(source_zip.read(member))
            sample_id = f"SYN_{trial}_F{fold:02d}_S{seed:02d}"
            relative = Path("trials") / ("synthetic_fall" if activity.startswith("A1") else "synthetic_adl") / f"{sample_id}.npz"
            metadata = {"sample_id": sample_id, "source_kind": relative.parent.name,
                        "generator_fold": fold, "generator_seed": seed,
                        "checkpoint_sha256": item["checkpoint_sha256"],
                        "detector_eligible": "true", "gate_protocol": gate_config["protocol"]}
            records.append((metadata, trial, real[trial][1], activity, raw, real[trial][2], relative))
        if len(records) != 2906:
            raise ValueError(f"Expected 459 real plus 2447 eligible synthetic trajectories: {len(records)}")
        args.output.mkdir(parents=True, exist_ok=True)
        manifest = []
        for metadata, trial, subject, activity, raw, physical_source, relative in records:
            mass = float(physical_source["mass_kg"])
            height = float(physical_source["height_m"])
            write_trial(args.output, relative, raw, int(activity.startswith("A1")), activity, (mass, height))
            sampled = resample(raw)
            manifest.append({**metadata, "subject": subject, "source_subject": subject,
                             "split_group": subject, "source_real_trial": trial,
                             "trial": trial, "activity": activity, "activity_code": activity[:3],
                             "label": int(activity.startswith("A1")), "data_file": relative.as_posix(),
                             "sample_count": len(sampled["time_s"]), "duration_s": float(sampled["time_s"][-1]),
                             "sample_rate_hz": 30, "mass_kg": mass, "height_m": height})
        with (args.output / "dataset_manifest.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(manifest[0]))
            writer.writeheader()
            writer.writerows(manifest)
        (args.output / "dataset_info.json").write_text(json.dumps({
            "experiment": config["experiment_name"], "gate_protocol": gate_config["protocol"],
            "gate_results_sha256": digest(args.gate_results), "mixed_results_sha256": digest(args.mixed_results),
            "a14_results_sha256": digest(args.a14_results), "real_count": 459,
            "eligible_synthetic_count": 2447, "label_0": "ADL", "label_1": "fall",
            "channels": ["theta_rad", "x_m"], "sample_rate_hz": 30,
            "folds": config["folds"]}, indent=2) + "\n")
        print("Prepared 459 real and 2447 GATE-eligible synthetic trajectories at 30 Hz")


if __name__ == "__main__":
    main()
