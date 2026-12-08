#!/usr/bin/env python3
"""Package GATE and detector manifests for review; keep trial arrays at the source site."""
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent


def main():
    root = ROOT / "gate_results"
    required = [root / name for name in ("calibration.json", "candidate_gate.jsonl", "pass_summary.csv")]
    if any(not path.is_file() for path in required):
        raise FileNotFoundError("Run bash run.sh gate before packaging")
    files = [ROOT / name for name in ("README.md", "FINDINGS.md", "PILOT_FINDINGS.md", "requirements.txt", "gate.py", "prepare_detector.py", "test_gate.py", "run.sh", "package.py")]
    files += required
    for name in ("detector_uniform", "detector_fall_only", "detector_adl_only"):
        directory = ROOT / name
        if directory.exists():
            files += [p for p in directory.rglob("*") if p.is_file() and "trials" not in p.parts]
    files = sorted(set(files))
    out = ROOT / "Mixed_ADL_A14_CompletePass_Gate_Results.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr("PACKAGE_MANIFEST.json", json.dumps({
            "quality_report_only": True, "real_or_synthetic_trajectory_arrays_included": False,
            "candidate_rows": sum(1 for _ in (root / "candidate_gate.jsonl").open()),
            "data_archives_required_for_recheck": ["Mixed_ADL_Fall_DeepONet_Results.zip",
                                                  "Fifteen_Subject_DeepONet_A14_Rotation_Physics_5_Seeds_Results.zip"],
        }, indent=2) + "\n")
    with zipfile.ZipFile(out) as archive:
        if archive.testzip():
            raise ValueError("Archive integrity check failed")
    print(out)


if __name__ == "__main__":
    main()
