"""Shared constants, data loading and frequency-domain features."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import signal

FS = 268.0                # Hz. The preprocessed files are on a uniform 0.003723 s grid (268.6 Hz)
CHANNEL = "total_mag"     # |a| over all 6 axes (head + bed), in g
DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data" / "sample"

FILES = {
    "normal1": "preprocessed_normal1_normal.csv",
    "normal2": "preprocessed_normal2_normal.csv",
    "normal3": "preprocessed_normal3_normal.csv",
    "hole": "preprocessed_hole_defect_hole.csv",
    "pattern": "preprocessed_pattern_defect_pattern.csv",
    "speed": "preprocessed_speed_defect_speed.csv",
}

# Defect intervals in each file's own time axis (seconds), read from the printer's layer_num
# column in the raw logs (first sample of the start layer -> first sample of the next layer).
DEFECT_INTERVALS = {
    "hole": [("hollow infill, layers 28-99", 520.7, 972.0)],
    "pattern": [("Archimedean infill, layers 41-90", 598.6, 858.3)],
    "speed": [("166 % speed, layers 50-80", 657.3, 764.8),
              ("124 % speed, layers 80-100", 764.8, 848.2),
              ("50 % speed, layers 100-128", 848.2, 1145.0)],
}
PRINT_START = {"normal1": 367.7, "hole": 316.6, "pattern": 339.3, "speed": 350.4}   # first sample of layer 1


def load(name, data_dir=DEFAULT_DATA_DIR):
    """Load time_s and total_mag of one recording. Accepts the full CSV or the .csv.gz sample."""
    data_dir = Path(data_dir)
    path = data_dir / FILES[name]
    if not path.exists():
        path = data_dir / (FILES[name] + ".gz")
    return pd.read_csv(path, usecols=["time_s", CHANNEL]).dropna()


def band_power_series(df, bands, win_sec=2.0, overlap=0.5, nperseg=128, smooth_k=40, center=True):
    """Welch PSD per sliding window, integrated over each band, then a rolling median.

    2 s windows (536 samples) and nperseg=128 give ~2.1 Hz resolution with 7 averaged segments.
    center=True (default, used for the figures) looks ~20 s ahead; center=False uses past windows
    only, as an online detector would.
    """
    x, t = df[CHANNEL].values, df["time_s"].values
    win = int(win_sec * FS)
    step = int(win * (1 - overlap))
    times, power = [], {name: [] for name, _, _ in bands}
    for i in range(0, len(x) - win, step):
        freqs, psd = signal.welch(x[i:i + win], fs=FS, nperseg=nperseg)
        for name, lo, hi in bands:
            m = (freqs >= lo) & (freqs < hi)
            power[name].append(np.trapezoid(psd[m], freqs[m]))
        times.append(t[i])
    for name in power:
        power[name] = (pd.Series(power[name])
                       .rolling(smooth_k, center=center, min_periods=smooth_k // 2).median().values)
    return np.array(times), power


def peak_frequency_series(df, win_sec=6.0, step_sec=3.0, nperseg=1024, f_lo=3.0, f_hi=130.0, smooth_k=7,
                          center=True):
    """Frequency of the largest Welch PSD peak in [f_lo, f_hi] per window, then a rolling median.

    6 s windows with nperseg=1024 give 0.26 Hz resolution. Below 3 Hz is the slow back-and-forth
    of the print head, which is excluded. center=False: past windows only (online).
    """
    x, t = df[CHANNEL].values, df["time_s"].values
    win, step = int(win_sec * FS), int(step_sec * FS)
    peaks, times = [], []
    for i in range(0, len(x) - win, step):
        freqs, psd = signal.welch(x[i:i + win], fs=FS, nperseg=nperseg)
        m = (freqs >= f_lo) & (freqs <= f_hi)
        peaks.append(float(freqs[m][np.argmax(psd[m])]))
        times.append(float(t[i]))
    peaks = pd.Series(peaks).rolling(smooth_k, center=center, min_periods=smooth_k // 2).median().values
    return np.array(times), peaks


def first_alarm(flag, times, min_len, win_sec):
    """Time at which a run of min_len flagged windows is first complete: the start of its last window
    plus the window length (the last sample the decision needs). None if no run is long enough."""
    count = 0
    for i, f in enumerate(flag):
        count = count + 1 if f else 0
        if count == min_len:
            return float(times[i]) + win_sec
    return None


def sustained_regions(flag, times, min_len):
    """(start, end) times of runs where flag is True for at least min_len consecutive windows."""
    regions, count, start = [], 0, None
    for i, f in enumerate(flag):
        if f:
            if count == 0:
                start = times[i]
            count += 1
        else:
            if count >= min_len:
                regions.append((start, times[i - 1]))
            count = 0
    if count >= min_len:
        regions.append((start, times[-1]))
    return regions
