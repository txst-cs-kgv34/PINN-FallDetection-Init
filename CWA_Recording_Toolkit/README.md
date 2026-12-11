# Axivity CWA recording tools

Place this folder inside `PINN-FallDetection-Init/`. Put your professor's **unzipped**
`CWA-data/` folder directly inside it; keep the original `.cwa` files intact.

```text
PINN-FallDetection-Init/
└── CWA_Recording_Toolkit/
    ├── README.md
    ├── requirements.txt
    ├── convert_cwa_to_csv.py
    ├── plot_signals.py
    ├── plot_by_day_hour.py
    ├── CWA-data/              # add this folder yourself
    │   ├── *.cwa
    ├── csv/                   # created by converter
    └── plots/                 # created by plotter
```

## Setup and use

Python 3.10 or newer is required. On your Mac, open Terminal in
`CWA_Recording_Toolkit/` and run:

```bash
python3 -m pip install -r requirements.txt
python3 convert_cwa_to_csv.py
python3 plot_signals.py
python3 plot_by_day_hour.py
```

You may first try only the small laboratory file, using quoted paths because
its filename contains spaces:

```bash
python3 convert_cwa_to_csv.py "CWA-data/HS 1106-202_HS 1106-201_Laboratory_Data.cwa"
python3 plot_signals.py "csv/HS 1106-202_HS 1106-201_Laboratory_Data.csv"
python3 plot_by_day_hour.py "csv/HS 1106-202_HS 1106-201_Laboratory_Data.csv"
```

Each input `CWA-data/<name>.cwa` produces `csv/<name>.csv` and then
`plots/<name>.png`. The converter streams its output in bounded batches; it
does not assemble the full recording in a Python DataFrame. A temporary
`.partial` file is replaced with the final CSV only after conversion succeeds.
Already completed CSVs are skipped on rerun; delete a CSV to regenerate it.
Do not run the plotting script until the converter has finished.

**Storage:** the seven source files in the supplied listing total roughly
4 GB; full-rate text CSVs may require tens of GB of additional free space,
and conversion/plotting will take time. The `.gitignore` excludes the raw
recordings, generated CSVs, and plots from Git.

## What the two supplied samples contain

Both are genuine Axivity **AX6** CWA files, not HDF5 files. Each begins with
an `MD` metadata header and has 512-byte `AX` data packets. In both samples
the packets contain **40 six-axis samples per packet**, with a **100 Hz**
nominal rate: acceleration X/Y/Z and angular velocity X/Y/Z. The header says
the magnetometer was disabled. The reader also exports temperature, light,
and battery values recorded at packet level. Unlike the earlier HDF5 archive,
neither of these files has per-sensor body placement labels.

| Supplied sample | Device ID | Embedded code | Recorded interval (device clock) | Samples | Notes |
| --- | ---: | --- | --- | ---: | --- |
| `HS 1052-201 Axivity data 01.OCT-02.OCT.2026.cwa` | 6035635 | `_sc=HS+1052-201` | Oct 1, 2026 13:30:04 to Oct 3, 2026 13:30:01 | 17,090,080 | About 48 hours; recording extends into Oct 3 despite the filename ending in Oct 2. |
| `HS 1106-202_HS 1106-201_Laboratory_Data.cwa` | 6036224 | `_c=OHSU&_s=PKAN` | May 8, 2026 08:52:13 to 09:30:40 | 232,640 | About 38 minutes; filename mentions two HS IDs but the header does not assign samples to either ID. |

Times above are the **device's recorded clock values**; the files do not
establish a reliable time zone or prove synchronization to the earlier HDF5
sessions. Do not join files by absolute timestamp, or treat the clock as UTC,
without the acquisition protocol and clock/time-zone information.

The other five filenames from your listing were **not supplied for inspection**:

| File (uninspected) | Listed size |
| --- | ---: |
| `2026-05-18_HS 1106-201.cwa` | 740 MB |
| `2026-05-29_HS 1025-201.cwa` | 789 MB |
| `2025-12-23_HS 1025-201.cwa` | 749 MB |
| `2026-05-18_HS 1106-202.cwa` | 750 MB |
| `2026-05-29_HS 1025-202.cwa` | 822 MB |

The filenames suggest IDs and dates, but the recordings' actual contents,
activity protocols, placement, and any subject handoff remain unverified.
The combined laboratory file must **not** be split or labeled by participant
using its filename alone. Ask for the sensor placement and session log if
you plan to compare these measurements with falls or skeleton CoM.

## CSV columns and plots

The streaming exporter writes `time` (seconds from the device clock's
epoch-like timebase), `acc_x`, `acc_y`, `acc_z` (**g**), `gyro_x`, `gyro_y`,
`gyro_z` (**degrees/second**), `temperature` (**°C**), `light` (reader's
light estimate), and `battery` (**V**). It adds `mag_x/y/z` only if a source
actually contains magnetometer data. The first CSV row is a header. This
is **full-resolution raw-sample output**, not one summary per second, and
is not intentionally resampled to a fixed grid. The packet-level auxiliary
channels are represented at sample times by the reader.

For plotting, `plot_signals.py` reads the CSV in 200,000-row chunks. Each PNG
has a whole-recording overview of acceleration magnitude
`sqrt(acc_x² + acc_y² + acc_z²)`: mean plus minimum/maximum envelope per
1,000 samples. It also shows the first 120 seconds of acceleration (all three
axes and magnitude) and gyroscope axes. The overview keeps large movement
peaks visible while avoiding millions of plot points; the short detail keeps
the original sample resolution. The plot time axis is **elapsed time since
the first CSV row**, so the time-zone uncertainty does not affect the plot.

### Daily and hourly plots for activity diaries

Run `plot_by_day_hour.py` after CSV conversion. It writes a 24-hour overview
for every recorded date and a separate plot for each hour containing samples:

```text
plots/by_day_hour/
└── 2025-12-23_HS 1025-201/
    ├── 2025-12-23/
    │   ├── day.png
    │   ├── hour_05.png
    │   ├── hour_17.png
    │   └── hour_18.png
    └── 2025-12-25/
        ├── day.png
        └── hour_11.png
```

These example filenames illustrate the layout; folders and hour files appear
only where the recording actually contains samples. The overview covers
midnight to midnight with blank regions where samples are missing. Hourly
plots show the acceleration magnitude envelope (minimum and maximum per
second), mean acceleration axes, and mean gyroscope axes. This bins the
full-rate measurements for a readable plot; consult the CSV for individual
samples or the first two minutes in `plot_signals.py` for sample-level detail.

For example, once `2025-12-23_HS 1025-201.cwa` has been converted:

```bash
python3 plot_by_day_hour.py "csv/2025-12-23_HS 1025-201.csv" --date 2025-12-23
python3 plot_by_day_hour.py "csv/2025-12-23_HS 1025-201.csv" --date 2025-12-25
```

The second command will report that no samples were found if the recording
does not extend through December 25. The script groups dates and hours as
represented by the **device clock**, without applying a time-zone shift.
Confirm the device clock against the diary before treating a 5:15–7:00 pm
plot region as the diary event. Acceleration can reveal movement changes but
cannot by itself establish that the participant was standing continuously.
Plots made with the previous version in the root of `plots/by_day_hour/`
remain there; after checking the new folder layout, you can remove the old
flat PNGs.

Acceleration is in g here, whereas the earlier HDF5 files stored m/s²:
`1 g ≈ 9.80665 m/s²`. A stationary device may read near `1 g` because of
gravity. Coordinate axes are attached to the device; without placement and
orientation calibration these signals are not body/world X/Y/Z motion or
center-of-mass trajectories. These two files carry no explicit walking,
fall, or frame-level activity annotations.

## How this was checked

The smaller laboratory sample was converted end-to-end (232,640 data rows)
and plotted. The larger sample was read for metadata and a 400-sample slice
was converted. The remaining five files require validation after they are
placed in `CWA-data/`.

Reference documentation: [Open Movement CWA structure](https://github.com/openmovementproject/openmovement/blob/master/Docs/ax3/ax3-technical.md)
and the [streaming CWA reader, CSV API, and timestamp guidance](https://pypi.org/project/cwa-reader-rs/).
