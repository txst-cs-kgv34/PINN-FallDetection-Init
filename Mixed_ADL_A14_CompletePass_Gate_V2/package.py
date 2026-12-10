#!/usr/bin/env python3
"""Package V2 GATE and detector manifests; keep trial arrays on the server."""
import csv
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent


def main():
    root = ROOT / "gate_results"
    required = [root / name for name in ("calibration.json", "candidate_gate.jsonl", "pass_summary.csv")]
    if any(not path.is_file() for path in required):
        raise FileNotFoundError("Run bash run.sh gate before packaging")
    calibration = json.loads((root / "calibration.json").read_text())
    if calibration.get("mixed_training_protocol") != "scaled_activity_balanced_ramp100_v2":
        raise ValueError("The GATE report was not produced for mixed V2")
    if len(calibration["calibration"]) != 40:
        raise ValueError("Expected 40 fold/activity calibration entries")
    with (root / "pass_summary.csv").open(newline="") as handle:
        if len(list(csv.DictReader(handle))) != 40:
            raise ValueError("Expected 40 fold/activity summary rows")
    candidate_count = sum(1 for _ in (root / "candidate_gate.jsonl").open())
    if candidate_count != 3042:
        raise ValueError("Expected 2,702 mixed V2 and 340 A14 candidate rows")
    files = [ROOT / name for name in ("README.md", "FINDINGS.md", "requirements.txt", "gate.py", "prepare_detector.py", "test_gate.py", "run.sh", "package.py")]
    files += required
    for name in ("detector_uniform", "detector_fall_only", "detector_adl_only"):
        directory = ROOT / name
        if directory.exists():
            files += [p for p in directory.rglob("*") if p.is_file() and "trials" not in p.parts]
    files = sorted(set(files))
    out = ROOT / "Mixed_ADL_A14_CompletePass_Gate_V2_Results.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr("PACKAGE_MANIFEST.json", json.dumps({
            "quality_report_only": True, "real_or_synthetic_trajectory_arrays_included": False,
            "candidate_rows": candidate_count,
            "data_archives_required_for_recheck": ["Mixed_ADL_Fall_DeepONet_V2_Results.zip",
                                                  "Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip"],
        }, indent=2) + "\n")
    with zipfile.ZipFile(out) as archive:
        if archive.testzip():
            raise ValueError("Archive integrity check failed")
    print(out)


if __name__ == "__main__":
    main()
