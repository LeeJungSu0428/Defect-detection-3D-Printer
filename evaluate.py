"""Numbers behind the README.

1. Band power change inside each defect interval, relative to the same file's steady printing
   before any defect (420-510 s). The three normal prints over the same intervals give the
   run-to-run spread that a change must exceed.
2. The speed detector run on every other recording against normal1, to check false alarms.

    python evaluate.py [--data-dir data/sample]
"""
import argparse
from pathlib import Path

import numpy as np

from common import DEFAULT_DATA_DIR, DEFECT_INTERVALS, band_power_series, load
from speed_peak_frequency import detect

BANDS = [("low 3-15 Hz", 3, 15), ("mid 15-50 Hz", 15, 50), ("high 50-130 Hz", 50, 130)]
REFERENCE = (420.0, 510.0)   # steady printing in every file, before the earliest defect (520 s)
NORMALS = ["normal1", "normal2", "normal3"]


def ratio(times, power, interval):
    ref = (times >= REFERENCE[0]) & (times < REFERENCE[1])
    m = (times >= interval[0]) & (times < interval[1])
    return np.nanmedian(power[m]) / np.nanmedian(power[ref])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR, type=Path)
    args = parser.parse_args()

    series = {name: band_power_series(load(name, args.data_dir), BANDS) for name in NORMALS + list(DEFECT_INTERVALS)}

    print("## Band power in the defect interval / band power at 420-510 s\n")
    print("| Defect interval | Band | Defect file | Normal 1 / 2 / 3, same interval |")
    print("|---|---|---|---|")
    for defect, intervals in DEFECT_INTERVALS.items():
        for label, start, end in intervals:
            for band, _, _ in BANDS:
                t, p = series[defect]
                d = ratio(t, p[band], (start, end))
                normal = [ratio(series[n][0], series[n][1][band], (start, end)) for n in NORMALS]
                print(f"| {defect}: {label} ({start:.0f}-{end:.0f} s) | {band} | **{d:.2f}x** | "
                      + " / ".join(f"{x:.2f}x" for x in normal) + " |")

    print("\n## Speed detector (peak frequency > normal1 + 4 Hz for >= 10 windows)\n")
    print("| Test recording | Detected regions [s] |")
    print("|---|---|")
    ref = load("normal1", args.data_dir)
    for name in ["normal2", "normal3", "hole", "pattern", "speed"]:
        regions = detect(load(name, args.data_dir), ref)[-1]
        print(f"| {name} | {[(round(a), round(b)) for a, b in regions] or 'none'} |")


if __name__ == "__main__":
    main()
