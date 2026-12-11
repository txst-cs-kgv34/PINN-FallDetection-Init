"""Make one 24-hour overview and one detailed plot per recorded hour."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def plot_file(source: Path, destination: Path, selected_date: str | None) -> None:
    columns = ["time", "acc_x", "acc_y", "acc_z", "gyro_x", "gyro_y", "gyro_z"]
    pieces = []
    for chunk in pd.read_csv(source, usecols=columns, chunksize=200_000):
        if selected_date:
            # CWA reader timestamps represent the device clock; no timezone shift.
            clock = pd.to_datetime(chunk["time"], unit="s", utc=True)
            chunk = chunk.loc[clock.dt.strftime("%Y-%m-%d") == selected_date].copy()
            if chunk.empty:
                continue
        accel = chunk[["acc_x", "acc_y", "acc_z"]].to_numpy()
        chunk["magnitude"] = np.linalg.norm(accel, axis=1)
        chunk["second"] = np.floor(chunk["time"]).astype("int64")
        grouped = chunk.groupby("second", sort=True).agg(
            count=("magnitude", "size"),
            magnitude_sum=("magnitude", "sum"),
            magnitude_min=("magnitude", "min"),
            magnitude_max=("magnitude", "max"),
            acc_x=("acc_x", "sum"), acc_y=("acc_y", "sum"), acc_z=("acc_z", "sum"),
            gyro_x=("gyro_x", "sum"), gyro_y=("gyro_y", "sum"), gyro_z=("gyro_z", "sum"),
        )
        pieces.append(grouped)
    if not pieces:
        raise ValueError(f"No samples for {selected_date or 'any date'} in {source.name}")

    seconds = pd.concat(pieces).groupby(level=0, sort=True).agg(
        {"count": "sum", "magnitude_sum": "sum", "magnitude_min": "min",
         "magnitude_max": "max", "acc_x": "sum", "acc_y": "sum", "acc_z": "sum",
         "gyro_x": "sum", "gyro_y": "sum", "gyro_z": "sum"}
    )
    seconds["magnitude_mean"] = seconds["magnitude_sum"] / seconds["count"]
    for axis in "xyz":
        for signal in ("acc", "gyro"):
            name = f"{signal}_{axis}"
            seconds[name] /= seconds["count"]

    clock = pd.to_datetime(seconds.index.to_numpy(), unit="s", utc=True)
    days = clock.strftime("%Y-%m-%d")
    for day in sorted(set(days)):
        day_directory = destination / source.stem / day
        day_directory.mkdir(parents=True, exist_ok=True)
        day_data = seconds.loc[days == day]
        day_clock = clock[days == day]
        minute_number = day_clock.hour * 60 + day_clock.minute
        minutes = day_data.groupby(minute_number).agg(
            count=("count", "sum"),
            magnitude_sum=("magnitude_sum", "sum"),
            magnitude_min=("magnitude_min", "min"),
            magnitude_max=("magnitude_max", "max"),
        ).reindex(range(1440))  # Empty minutes remain gaps on the plot.
        minutes["magnitude_mean"] = minutes["magnitude_sum"] / minutes["count"]
        fig, ax = plt.subplots(figsize=(16, 5))
        hours = np.arange(1440) / 60
        ax.fill_between(hours, minutes["magnitude_min"], minutes["magnitude_max"],
                        alpha=0.25, label="Min–max each minute")
        ax.plot(hours, minutes["magnitude_mean"], linewidth=0.7, label="Mean magnitude")
        ax.set(xlim=(0, 24), xticks=range(25), xlabel="Hour of day (device clock)",
               ylabel="Acceleration magnitude (g)", title=f"{source.stem} | {day}")
        ax.grid(alpha=0.2)
        ax.legend()
        fig.tight_layout()
        output = day_directory / "day.png"
        fig.savefig(output, dpi=130)
        plt.close(fig)
        print(f"Saved {output}", flush=True)

        for hour in sorted(set(day_clock.hour)):
            mask = day_clock.hour == hour
            part = day_data.loc[mask]
            hour_clock = day_clock[mask]
            minute = hour_clock.minute + hour_clock.second / 60
            fig, axes = plt.subplots(3, 1, figsize=(14, 9), sharex=True)
            axes[0].fill_between(minute, part["magnitude_min"], part["magnitude_max"],
                                 alpha=0.25, label="Min–max per second")
            axes[0].plot(minute, part["magnitude_mean"], linewidth=0.7, label="Mean magnitude")
            axes[0].set(ylabel="Magnitude (g)", title=f"{source.stem} | {day} {hour:02d}:00–{hour:02d}:59")
            axes[0].legend()
            for axis in "xyz":
                axes[1].plot(minute, part[f"acc_{axis}"], linewidth=0.7, label=f"acc_{axis}")
                axes[2].plot(minute, part[f"gyro_{axis}"], linewidth=0.7, label=f"gyro_{axis}")
            axes[1].set(ylabel="Mean acceleration (g)")
            axes[2].set(ylabel="Mean rotation (degrees/s)", xlabel="Minute within hour (device clock)")
            axes[1].legend(ncol=3)
            axes[2].legend(ncol=3)
            for ax in axes:
                ax.set_xlim(0, 60)
                ax.grid(alpha=0.2)
            fig.tight_layout()
            output = day_directory / f"hour_{hour:02d}.png"
            fig.savefig(output, dpi=130)
            plt.close(fig)
            print(f"Saved {output}", flush=True)


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=root / "csv",
                        help="One converted CSV or the CSV directory")
    parser.add_argument("--output", type=Path, default=root / "plots" / "by_day_hour")
    parser.add_argument("--date", help="Plot only this device-clock date (YYYY-MM-DD)")
    args = parser.parse_args()
    if args.date:
        try:
            parsed = pd.Timestamp(args.date)
            if parsed.strftime("%Y-%m-%d") != args.date:
                raise ValueError
        except ValueError:
            parser.error("--date must be a valid date in YYYY-MM-DD format")
    files = [args.input] if args.input.is_file() else sorted(args.input.glob("*.csv"))
    if not files:
        parser.error(f"No converted CSVs in {args.input}")
    for source in files:
        print(f"Reading {source.name}", flush=True)
        plot_file(source, args.output, args.date)


if __name__ == "__main__":
    main()
