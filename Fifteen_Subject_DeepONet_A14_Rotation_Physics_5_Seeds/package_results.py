#!/usr/bin/env python3
"""Archive only A14 rotation code, source data, checkpoints, and candidates."""

import json
import zipfile

from operator_core import ROOT, load_config


def main():
    config = load_config(ROOT / "experiment.json")
    destination = ROOT / config["result_archive"]
    source_files = ("README.md", "SOURCE_PROVENANCE.json", "MIXED_SPLITS.json",
                    "experiment.json", "source_experiment.json", "requirements.txt",
                    "operator_core.py", "prepare_data.py", "train_fold.py", "aggregate_results.py",
                    "validate_setup.py", "validate_prepared_data.py", "select.py", "generate.py",
                    "package_results.py", "run.sh", "audit_adapter")
    files = [ROOT / name for name in source_files if (ROOT / name).is_file()]
    files.extend((ROOT / "audit_adapter").glob("*.py"))
    files.extend((ROOT / "outputs/real_data_full/rotation").glob("*.npz"))
    files.append(ROOT / "outputs/real_data_full/rotation_manifest.json")
    files.extend((ROOT / "results/rotation/full").rglob("*"))
    if (ROOT / "generated").exists():
        files.extend((ROOT / "generated").rglob("*"))
    files = sorted({p for p in files if p.is_file() and "__pycache__" not in p.parts})
    checkpoints = [p for p in files if p.name == "best_model_state.pt"]
    if len(checkpoints) != 25:
        raise ValueError(f"Expected 25 A14 full checkpoints; found {len(checkpoints)}")
    if any(not (ROOT / name).exists() for name in source_files):
        raise FileNotFoundError("A14 source file missing")
    manifests = [p for p in files if p.name == "candidate_manifest.json"]
    for manifest in manifests:
        rows = json.loads(manifest.read_text())["candidates"]
        if any(not (manifest.parent / row["generated_file"]).is_file() for row in rows):
            raise FileNotFoundError(f"Missing generated A14 candidate in {manifest.parent}")
    summary = {"model_group": "A14 rotation only", "checkpoint_count": len(checkpoints),
               "generated_manifests": len(manifests), "quality_status": "ungated"}
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr("PACKAGE_MANIFEST.json", json.dumps(summary, indent=2) + "\n")
    with zipfile.ZipFile(destination) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Corrupt archive member: {bad}")
    print(f"Created {destination} ({len(files)} A14-only files)")


if __name__ == "__main__":
    main()
