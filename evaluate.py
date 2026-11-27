"""Numbers behind the README.

1. Band power change inside each defect interval, relative to the same file's steady printing
   before any defect (420-510 s). The three normal prints over the same intervals give the
   run-to-run spread that a change must exceed.
2. The speed detector run on every other recording against normal1, to check false alarms.
3. Online timing of the speed detector: the same rule with past-only smoothing, and the time at
   which the 10-window run is first complete (the earliest moment an online alarm could fire).
4. Exploratory mid-band drop rule for the pattern defect: mid-band (15-50 Hz) power, normalised to
   420-510 s, below DROP_FACTOR x the lowest normal print at the same clock time for DROP_SUSTAIN
   consecutive windows. The factor and run length were chosen on these same recordings. False
   alarms are checked by running each normal print against the other two (leave one out).
5. The same drop rule over a grid of settings (smoothing, factor, run length): detection delay on the
   pattern print against false alarms on the normal prints.
6. Dominant frequency in each defect interval, defect print vs the normal prints.

    python evaluate.py [--data-dir data/sample]
"""
import argparse
from pathlib import Path

import numpy as np

from common import (DEFAULT_DATA_DIR, DEFECT_INTERVALS, PRINT_START, band_power_series, first_alarm, load,
                    peak_frequency_series, sustained_regions)
from speed_peak_frequency import SUSTAIN, detect

BANDS = [("low 3-15 Hz", 3, 15), ("mid 15-50 Hz", 15, 50), ("high 50-130 Hz", 50, 130)]
REFERENCE = (420.0, 510.0)   # steady printing in every file, before the earliest defect (520 s)
NORMALS = ["normal1", "normal2", "normal3"]
MID = [("mid", 15, 50)]
DROP_FACTOR = 0.8            # flag when mid-band power < 0.8 x the lowest normal print
DROP_SUSTAIN = 30            # consecutive 1 s steps (~30 s)
BAND_WIN_SEC = 2.0           # band-power window length
PEAK_WIN_SEC = 6.0           # peak-frequency window length


def ratio(times, power, interval):
    ref = (times >= REFERENCE[0]) & (times < REFERENCE[1])
    m = (times >= interval[0]) & (times < interval[1])
    return np.nanmedian(power[m]) / np.nanmedian(power[ref])


def normalised_mid(df, center, smooth_k=40):
    t, p = band_power_series(df, MID, center=center, smooth_k=smooth_k)
    p = p["mid"]
    ref = (t >= REFERENCE[0]) & (t < REFERENCE[1])
    return t, p / np.nanmedian(p[ref])


def fmt(regions):
    return [(round(a), round(b)) for a, b in regions] or "none"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR, type=Path)
    args = parser.parse_args()
    data = {name: load(name, args.data_dir) for name in NORMALS + list(DEFECT_INTERVALS)}

    series = {name: band_power_series(df, BANDS) for name, df in data.items()}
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
    for name in ["normal2", "normal3", "hole", "pattern", "speed"]:
        regions = detect(data[name], data["normal1"])[-1]
        print(f"| {name} | {fmt(regions)} |")

    onset = DEFECT_INTERVALS["speed"][0][1]
    print(f"\n## Speed detector timing (speed-up onset {onset} s)\n")
    print("| Smoothing | Flagged region [s] | Run of 10 complete at [s] | After onset |")
    print("|---|---|---|---|")
    for center, label in [(True, "centred (README figure)"), (False, "past only (online)")]:
        t, _, _, diff, regions = detect(data["speed"], data["normal1"], center=center)
        alarm = first_alarm(diff > 4.0, t, SUSTAIN, PEAK_WIN_SEC)
        print(f"| {label} | {fmt(regions)} | {alarm:.1f} | {alarm - onset:+.1f} s |")

    print(f"\n## Mid-band drop rule (< {DROP_FACTOR} x lowest normal for >= {DROP_SUSTAIN} windows), exploratory\n")
    print(f"Pattern defect onset {DEFECT_INTERVALS['pattern'][0][1]} s, end {DEFECT_INTERVALS['pattern'][0][2]} s. "
          f"Print start (layer 1): {PRINT_START}\n")
    print("| Test recording | Reference normals | Flagged regions, centred [s] | Flagged regions, past only [s] "
          "| First online alarm [s] |")
    print("|---|---|---|---|---|")
    mids = {center: {name: normalised_mid(df, center) for name, df in data.items()} for center in (True, False)}
    cases = [("pattern", NORMALS)] + [(n, [m for m in NORMALS if m != n]) for n in NORMALS] + \
            [("hole", NORMALS), ("speed", NORMALS)]
    for test, refs in cases:
        cells, alarm = [], None
        for center in (True, False):
            t, r = mids[center][test]
            lowest = np.nanmin([np.interp(t, *mids[center][n]) for n in refs], axis=0)
            flag = r < DROP_FACTOR * lowest
            cells.append(fmt(sustained_regions(flag, t, DROP_SUSTAIN)))
            if not center:
                alarm = first_alarm(flag, t, DROP_SUSTAIN, BAND_WIN_SEC)
        print(f"| {test} | {', '.join(refs)} | {cells[0]} | {cells[1]} | {'none' if alarm is None else f'{alarm:.1f}'} |")

    onset = DEFECT_INTERVALS["pattern"][0][1]
    print("\n## Drop-rule settings, past-only smoothing (all chosen on these recordings)\n")
    print("Normal false alarms: each normal print against the other two; runs over the whole recording / "
          "runs ending at or after 420 s (during printing). Hole: flagged runs on the hole print.\n")
    print("| Smoothing (windows) | Factor | Run (windows) | Pattern alarm [s] | Delay after onset "
          "| Normal false alarms (all / after 420 s) | Hole flags |")
    print("|---|---|---|---|---|---|---|")
    for smooth_k in (10, 20, 40):
        m = {name: normalised_mid(df, False, smooth_k) for name, df in data.items()}
        for factor in (0.7, 0.8, 0.9):
            for run in (10, 20, 30):
                def flagged(test, refs):
                    t, r = m[test]
                    lowest = np.nanmin([np.interp(t, *m[n]) for n in refs], axis=0)
                    return t, r < factor * lowest
                t, flag = flagged("pattern", NORMALS)
                alarm = first_alarm(flag, t, run, BAND_WIN_SEC)
                false = []
                for n in NORMALS:
                    tn, fn = flagged(n, [x for x in NORMALS if x != n])
                    false += sustained_regions(fn, tn, run)
                th, fh = flagged("hole", NORMALS)
                delay = "none" if alarm is None else f"{alarm - onset:+.1f} s"
                print(f"| {smooth_k} | {factor} | {run} | {'none' if alarm is None else f'{alarm:.1f}'} | {delay} | "
                      f"{len(false)} / {sum(b >= 420 for _, b in false)} | {len(sustained_regions(fh, th, run))} |")

    print("\n## Dominant frequency per interval: median [10th-90th percentile] (3-130 Hz, 6 s windows)\n")
    print("| Interval | Defect file | Normal 1 | Normal 2 | Normal 3 |")
    print("|---|---|---|---|---|")
    peaks = {name: peak_frequency_series(df) for name, df in data.items()}

    def summary(name, start, end):
        t, p = peaks[name]
        m = (t >= start) & (t < end)
        return f"{np.nanmedian(p[m]):.1f} Hz [{np.nanpercentile(p[m], 10):.1f}-{np.nanpercentile(p[m], 90):.1f}]"
    rows = [("reference", "pattern", *REFERENCE)] + [(f"{d}: {label}", d, s, e)
                                                     for d, intervals in DEFECT_INTERVALS.items()
                                                     for label, s, e in intervals]
    for label, defect, start, end in rows:
        print(f"| {label} ({start:.0f}-{end:.0f} s) | {summary(defect, start, end)} | "
              + " | ".join(summary(n, start, end) for n in NORMALS) + " |")


if __name__ == "__main__":
    main()
