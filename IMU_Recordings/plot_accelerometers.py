"""Plot three accelerometer axes and magnitude for every sensor in each recording."""

import argparse
from pathlib import Path

import h5py
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot(path: Path, output_dir: Path) -> Path:
    with h5py.File(path, "r") as recording:
        sensors = recording["Sensors"]
        sensor_ids = sorted(sensors, key=int)
        if not sensor_ids:
            raise ValueError(f"No sensors in {path}")
        figure, axes = plt.subplots(len(sensor_ids), 1, figsize=(14, 2.6 * len(sensor_ids)),
                                    sharex=True, squeeze=False)
        for axis, sensor_id in zip(axes[:, 0], sensor_ids):
            sensor = sensors[sensor_id]
            label = sensor["Configuration"].attrs["Label 0"].decode("utf-8")
            time_us = sensor["Time"][:]
            time_s = (time_us - time_us[0]) / 1_000_000
            acceleration = sensor["Accelerometer"][:]
            for index, name in enumerate(("x", "y", "z")):
                axis.plot(time_s, acceleration[:, index], label=name, linewidth=0.7)
            axis.plot(time_s, np.linalg.norm(acceleration, axis=1), label="magnitude",
                      linewidth=0.9, color="black", alpha=0.75)
            axis.set_title(f"{label} (sensor {sensor_id})", loc="left", fontsize=10)
            axis.set_ylabel("m/s²")
            axis.grid(alpha=0.2)
        axes[0, 0].legend(ncol=4, loc="upper right")
        axes[-1, 0].set_xlabel("Seconds since recording start")
        figure.suptitle(path.stem, fontsize=11)
        figure.tight_layout()
        output_dir.mkdir(parents=True, exist_ok=True)
        output = output_dir / f"{path.stem}.png"
        figure.savefig(output, dpi=130)
        plt.close(figure)
        return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=Path(__file__).parent / "recordings",
                        help="A .h5 file or directory of .h5 files (default: ./recordings)")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "plots")
    args = parser.parse_args()
    paths = [args.input] if args.input.is_file() else sorted(args.input.glob("*.h5"))
    if not paths:
        parser.error(f"No .h5 recordings found at {args.input}")
    for path in paths:
        output = plot(path, args.output)
        print(f"{path.name} -> {output}")


if __name__ == "__main__":
    main()
