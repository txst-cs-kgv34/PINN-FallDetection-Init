"""Package complete reports, predictions, hashes and scripts for review."""
import argparse
import json
from pathlib import Path
import zipfile


HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-models", action="store_true")
    parser.add_argument("--output", type=Path, default=HERE / "Mixed_ADL_A14_CoM_Transformer_GateV2_Ratios_Results.zip")
    args = parser.parse_args()
    summary = HERE / "outputs/comparison/comparison_summary.json"
    if not summary.exists() or json.loads(summary.read_text())["completed_runs"] != 175:
        raise ValueError("Run all 175 detector arms and compare before packaging")
    with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name in ("README.md", "FINDINGS.md", "requirements.txt", "config.json", "model.py", "detector_core.py", "ratio_sampler.py", "train_ratios.py", "compare_ratios.py", "prepare_all.py", "prepare_detector.py", "gate.py", "validate_setup.py", "run.sh", "run_sun.sh", "package_results.py", "tests/test_ratio_sampler.py", "tests/test_partitions.py"):
            archive.write(HERE / name, name)
        for name in ("data/dataset_info.json", "data/dataset_manifest.csv"):
            archive.write(HERE / name, name)
        for path in sorted((HERE / "outputs").rglob("*")):
            if path.is_file() and (args.include_models or path.suffix != ".pt"):
                archive.write(path, path.relative_to(HERE))
    print(f"Saved {args.output}; no trajectory arrays or model checkpoints by default")


if __name__ == "__main__":
    main()
