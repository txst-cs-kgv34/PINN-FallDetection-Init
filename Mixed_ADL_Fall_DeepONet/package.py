#!/usr/bin/env python3
"""Archive mixed DeepONet runs and generated trajectories for review."""

import argparse
import json
import zipfile
from collections import Counter
from pathlib import Path

from mixed_core import HERE


SOURCE_FILES = (
    "README.md", "config.json", "prepare.py", "mixed_core.py", "train.py",
    "select.py", "evaluate.py", "generate.py", "plot_examples.py", "package.py",
)


def package(root: Path, destination: Path) -> dict:
    manifest = root / "prepared" / "manifest.json"
    runs = root / "runs"
    if not manifest.is_file():
        raise FileNotFoundError(f"Prepare the data first: {manifest}")
    completed = sorted(runs.glob("fold_*/seed_*/lambda_*/selection.json"))
    if not completed:
        raise FileNotFoundError("No training selections found under runs/; nothing to package")

    files = [root / name for name in SOURCE_FILES]
    files.append(manifest)
    for directory in ("figures", "runs", "generated", "quality"):
        path = root / directory
        if path.exists():
            files.extend(p for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    files = sorted(set(files))
    for path in files:
        if not path.is_file():
            raise FileNotFoundError(f"Missing package source: {path}")
    for path in files:
        if path.name != "candidate_manifest.json":
            continue
        candidates = json.loads(path.read_text())["candidates"]
        missing = [c["generated_file"] for c in candidates if not (path.parent / c["generated_file"]).is_file()]
        if missing:
            raise FileNotFoundError(f"{path}: {len(missing)} generated candidates missing; first: {missing[0]}")

    selections = [json.loads(p.read_text()) for p in completed]
    counts = Counter("complete" if s["training_complete"] else "diagnostic" for s in selections)
    contents = {
        "archive_kind": "mixed_deeponet_results",
        "included_files": len(files),
        "trained_candidate_runs": len(completed),
        "completed_runs": counts["complete"],
        "diagnostic_runs": counts["diagnostic"],
        "validation_selections": len(list(runs.glob("fold_*/seed_*/selected_physics.json"))),
        "heldout_evaluations": len(list(runs.glob("fold_*/seed_*/lambda_*/heldout_evaluation.json"))),
        "generated_manifests": len(list((root / "generated").glob("fold_*/seed_*/candidate_manifest.json"))),
        "has_quality_results": (root / "quality").exists(),
        "note": "Presence in this archive does not imply quality GATE approval.",
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
        for path in files:
            if path.resolve() != destination.resolve():
                archive.write(path, path.relative_to(root).as_posix())
        archive.writestr("PACKAGE_MANIFEST.json", json.dumps(contents, indent=2) + "\n")
    with zipfile.ZipFile(destination) as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Corrupt archive member: {bad}")
    return contents


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=HERE / "Mixed_ADL_Fall_DeepONet_Results.zip")
    args = parser.parse_args()
    result = package(HERE, args.output.resolve())
    print(f"Created {args.output.resolve()}")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
