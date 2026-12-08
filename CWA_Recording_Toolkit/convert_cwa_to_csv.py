"""Stream AX6 CWA recordings to full-rate CSV, one output per source file."""

import argparse
from pathlib import Path

from cwa_reader_rs import read_metadata, write_cwa_csv


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=root / "CWA-data",
                        help="One .cwa file or a folder of .cwa files (default: CWA-data)")
    parser.add_argument("--output", type=Path, default=root / "csv",
                        help="CSV output directory (default: csv)")
    args = parser.parse_args()
    files = [args.input] if args.input.is_file() else sorted(
        p for p in args.input.iterdir() if p.is_file() and p.suffix.lower() == ".cwa"
    ) if args.input.is_dir() else []
    if not files:
        parser.error(f"No .cwa files found in {args.input}")

    args.output.mkdir(parents=True, exist_ok=True)
    for source in files:
        target = args.output / (source.stem + ".csv")
        if target.exists():
            print(f"Exists, skipping: {target} (remove it to regenerate)", flush=True)
            continue
        metadata = read_metadata(str(source))
        print(f"Converting {source.name}: {metadata['hardware_type']}, "
              f"{metadata['sample_rate_hz']} Hz, {metadata['start_from_data_raw']} "
              f"to {metadata['end_from_data_raw']}", flush=True)
        temporary = target.with_name(target.name + ".partial")
        try:
            write_cwa_csv(str(source), str(temporary), include_magnetometer=True,
                          include_temperature=True, include_light=True,
                          include_battery=True)
            temporary.replace(target)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        print(f"Saved {target} ({target.stat().st_size / 1e9:.2f} GB)", flush=True)


if __name__ == "__main__":
    main()
