"""Export each recording as one wide, synchronized, numeric CSV."""

import argparse
import csv
from pathlib import Path

import h5py
import numpy as np


SIGNALS = {
    "Accelerometer": ("x", "y", "z"),
    "Gyroscope": ("x", "y", "z"),
    "Magnetometer": ("x", "y", "z"),
    "Barometer": ("value",),
    "Temperature": ("value",),
    "Metrics/STM Time": ("microseconds",),
}


def convert(path: Path, output_dir: Path) -> Path:
    with h5py.File(path, "r") as recording:
        sensors = recording["Sensors"]
        sensor_ids = sorted(sensors, key=int)
        if not sensor_ids:
            raise ValueError(f"No sensors in {path}")

        reference = sensors[sensor_ids[0]]["Time"][:]
        columns = [("time_unix_us", reference),
                   ("time_seconds", (reference - reference[0]) / 1_000_000)]

        for sensor_id in sensor_ids:
            sensor = sensors[sensor_id]
            if not np.array_equal(sensor["Time"][:], reference):
                raise ValueError(f"Sensor {sensor_id} has different timestamps in {path}")
            label = sensor["Configuration"].attrs["Label 0"].decode("utf-8")
            prefix = f"{label.lower().replace(' ', '_')}__{sensor_id}"
            for signal, axes in SIGNALS.items():
                values = sensor[signal][:]
                if values.shape[0] != len(reference):
                    raise ValueError(f"Different sample count: {path}, {sensor_id}/{signal}")
                for index, axis in enumerate(axes):
                    column = values[:, index] if values.ndim == 2 else values
                    columns.append((f"{prefix}__{signal.lower().replace('/', '_').replace(' ', '_')}__{axis}", column))
            orientation = recording["Processed"][sensor_id]["Orientation"][:]
            if orientation.shape != (len(reference), 4):
                raise ValueError(f"Unexpected orientation shape in {path}, sensor {sensor_id}")
            for index in range(4):
                columns.append((f"{prefix}__orientation__q{index}", orientation[:, index]))

        output_dir.mkdir(parents=True, exist_ok=True)
        output = output_dir / f"{path.stem}.csv"
        with output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow([name for name, _ in columns])
            writer.writerows(zip(*(values for _, values in columns)))
        return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=Path(__file__).parent / "recordings",
                        help="A .h5 file or directory of .h5 files (default: ./recordings)")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "csv")
    args = parser.parse_args()
    paths = [args.input] if args.input.is_file() else sorted(args.input.glob("*.h5"))
    if not paths:
        parser.error(f"No .h5 recordings found at {args.input}")
    for path in paths:
        output = convert(path, args.output)
        print(f"{path.name} -> {output}")


if __name__ == "__main__":
    main()
