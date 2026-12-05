#!/usr/bin/env python3
"""Plot representative real prepared CoM trajectories for a coordinate audit."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from mixed_core import HERE


EXAMPLES = [
    ("S43A08T01", "A08 walking"),
    ("S43A09T01", "A09 sit/stand"),
    ("S17A08T01", "A08 older TUG"),
    ("S43A11T02", "A11 front fall"),
    ("S43A14T02", "A14 rotate fall"),
]


def main():
    fig, axes = plt.subplots(len(EXAMPLES), 2, figsize=(12, 12))
    for row, (trial, label) in enumerate(EXAMPLES):
        with np.load(HERE / "prepared" / f"{trial}.npz") as data:
            n = int(data["valid_mask"].sum())
            t = data["time_s"][:n]
            axes[row, 0].plot(t, np.degrees(data["theta_rad"][:n]))
            axes[row, 1].plot(t, data["x_m"][:n])
        axes[row, 0].set_ylabel(f"{label}\nθ (degrees)")
        axes[row, 1].set_ylabel("CoM-x (m)")
        for axis in axes[row]:
            axis.axvline(0.4, color="gray", ls="--", lw=1)
            axis.grid(alpha=0.25)
    axes[-1, 0].set_xlabel("Time (s)")
    axes[-1, 1].set_xlabel("Time (s)")
    fig.suptitle("Real trajectories; dashed line is the observed context boundary")
    fig.tight_layout()
    dest = HERE / "figures"
    dest.mkdir(exist_ok=True)
    fig.savefig(dest / "real_trajectory_examples.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    main()
