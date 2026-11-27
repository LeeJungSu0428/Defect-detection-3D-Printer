"""Speed-defect detection from the dominant vibration frequency.

For each 6 s window, take the strongest frequency in 3-130 Hz. Compare the defect recording with a
normal recording at the same time stamp. Flag windows where the defect peak is more than MARGIN Hz
above the normal peak, and report runs of at least SUSTAIN windows (~30 s).

    python speed_peak_frequency.py [--data-dir data/sample] [--test speed] [--reference normal1]
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from common import DEFAULT_DATA_DIR, DEFECT_INTERVALS, load, peak_frequency_series, sustained_regions  # noqa: E402

MARGIN = 4.0    # Hz above the normal peak
SUSTAIN = 10    # consecutive windows (step 3 s -> ~30 s)


def detect(test_df, ref_df, center=True):
    """Return window times, test peaks, reference peaks (resampled to the test times) and regions.

    center=True smooths with a centred rolling median (figure and README regions); center=False uses
    past windows only, which is what an online alarm could use."""
    t_ref, p_ref = peak_frequency_series(ref_df, center=center)
    t_test, p_test = peak_frequency_series(test_df, center=center)
    p_ref_on_test = np.interp(t_test, t_ref, p_ref)
    diff = p_test - p_ref_on_test
    regions = sustained_regions(diff > MARGIN, t_test, SUSTAIN)
    return t_test, p_test, p_ref_on_test, diff, regions


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR, type=Path)
    parser.add_argument("--test", default="speed")
    parser.add_argument("--reference", default="normal1")
    parser.add_argument("--out", default=Path("assets/speed_peak_frequency.png"), type=Path)
    args = parser.parse_args()

    t, p_test, p_ref, diff, regions = detect(load(args.test, args.data_dir), load(args.reference, args.data_dir))
    print(f"{args.test} vs {args.reference}: detected regions {[(round(a), round(b)) for a, b in regions]}")
    for a, b in regions:
        m = (t >= a) & (t <= b)
        print(f"  {a:.0f}-{b:.0f} s | reference peak ~{np.median(p_ref[m]):.1f} Hz -> test peak ~{np.median(p_test[m]):.1f} Hz")

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    ax1.plot(t, p_ref, color="#2C7BB6", lw=1.5, label=f"{args.reference} peak frequency")
    ax1.plot(t, p_test, color="#D62728", lw=1.5, label=f"{args.test} peak frequency")
    ax2.plot(t, diff, color="#6A3D9A", lw=1.3, label=f"{args.test} - {args.reference}")
    ax2.axhline(MARGIN, color="#FF7F0E", ls="--", lw=1.4, label=f"threshold +{MARGIN:.0f} Hz")
    ax2.axhline(0, color="#999999", lw=0.8)
    for ax in (ax1, ax2):
        for label, start, end in DEFECT_INTERVALS.get(args.test, []):
            if "166" in label or args.test != "speed":
                ax.axvspan(start, end, color="#999999", alpha=0.2, label="defect layers (log)" if ax is ax1 else None)
        for a, b in regions:
            ax.axvspan(a, b, color="#D62728", alpha=0.15, label="detected" if ax is ax1 else None)
        ax.grid(True, ls=":", alpha=0.5)
    ax1.set_ylim(0, 25)
    ax1.set_ylabel("peak frequency [Hz]")
    ax1.set_title(f"Dominant vibration frequency: {args.test} vs {args.reference} (total_mag, 6 s Welch windows)",
                  fontsize=12, fontweight="bold")
    ax1.legend(loc="upper left", fontsize=9)
    ax2.set_ylim(-12, 14)
    ax2.set_ylabel("difference [Hz]")
    ax2.set_xlabel("time [s]")
    ax2.legend(loc="upper left", fontsize=9)
    plt.tight_layout()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(args.out, dpi=150)
    print("saved", args.out)


if __name__ == "__main__":
    main()
