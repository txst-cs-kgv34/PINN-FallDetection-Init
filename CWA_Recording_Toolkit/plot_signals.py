"""Plot whole-recording acceleration overview and first two minutes of motion."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def plot_file(source: Path, destination: Path) -> None:
    with source.open(newline="", encoding="utf-8") as handle:
        columns = next(csv.reader(handle))
    needed = ["time", "acc_x", "acc_y", "acc_z"]
    if any(column not in columns for column in needed):
        raise ValueError(f"Missing accelerometer columns in {source}")
    gyro = all(name in columns for name in ("gyro_x", "gyro_y", "gyro_z"))
    if gyro:
        needed += ["gyro_x", "gyro_y", "gyro_z"]

    overview_time, overview_low, overview_high, overview_mean = [], [], [], []
    detail_time, detail_accel, detail_gyro = [], [], []
    start = None
    # Chunk and bin sizes divide exactly; only the last bin can be shorter.
    for chunk in pd.read_csv(source, usecols=needed, chunksize=200_000):
        time = chunk["time"].to_numpy(dtype=float)
        if start is None:
            start = time[0]
        relative_time = time - start
        accel = chunk[["acc_x", "acc_y", "acc_z"]].to_numpy(dtype=float)
        magnitude = np.linalg.norm(accel, axis=1)
        for offset in range(0, len(chunk), 1_000):
            end = min(offset + 1_000, len(chunk))
            overview_time.append(relative_time[offset:end].mean() / 3600)
            overview_low.append(magnitude[offset:end].min())
            overview_high.append(magnitude[offset:end].max())
            overview_mean.append(magnitude[offset:end].mean())
        mask = relative_time <= 120
        if mask.any():
            detail_time.append(relative_time[mask])
            detail_accel.append(accel[mask])
            if gyro:
                detail_gyro.append(chunk[["gyro_x", "gyro_y", "gyro_z"]].to_numpy(dtype=float)[mask])

    count = 3 if gyro else 2
    figure, axes = plt.subplots(count, 1, figsize=(14, 10 if gyro else 7))
    axes[0].fill_between(overview_time, overview_low, overview_high,
                         color="steelblue", alpha=0.3, label="Min–max per 1,000 samples")
    axes[0].plot(overview_time, overview_mean, color="navy", linewidth=0.8, label="Mean magnitude")
    axes[0].set(title="Whole recording: acceleration magnitude", xlabel="Hours since start", ylabel="g")
    axes[0].legend(loc="upper right")

    detail_t = np.concatenate(detail_time)
    acc = np.concatenate(detail_accel)
    for i, name in enumerate("xyz"):
        axes[1].plot(detail_t, acc[:, i], label=f"acc_{name}", linewidth=0.7)
    axes[1].plot(detail_t, np.linalg.norm(acc, axis=1), color="black",
                 linewidth=0.8, alpha=0.7, label="magnitude")
    axes[1].set(title="First 120 seconds: accelerometer", xlabel="Seconds since start", ylabel="g")
    axes[1].legend(loc="upper right", ncol=4)
    if gyro:
        rotation = np.concatenate(detail_gyro)
        for i, name in enumerate("xyz"):
            axes[2].plot(detail_t, rotation[:, i], label=f"gyro_{name}", linewidth=0.7)
        axes[2].set(title="First 120 seconds: gyroscope", xlabel="Seconds since start", ylabel="degrees/s")
        axes[2].legend(loc="upper right", ncol=3)
    for axis in axes:
        axis.grid(alpha=0.2)
    figure.suptitle(source.stem, fontsize=11)
    figure.tight_layout()
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=130)
    plt.close(figure)


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=root / "csv",
                        help="A converted CSV or a folder of CSVs (default: csv)")
    parser.add_argument("--output", type=Path, default=root / "plots")
    args = parser.parse_args()
    files = [args.input] if args.input.is_file() else sorted(args.input.glob("*.csv"))
    if not files:
        parser.error(f"No CSV files found in {args.input}; run convert_cwa_to_csv.py first")
    for source in files:
        destination = args.output / (source.stem + ".png")
        print(f"Plotting {source.name}", flush=True)
        plot_file(source, destination)
        print(f"Saved {destination}", flush=True)


if __name__ == "__main__":
    main()
