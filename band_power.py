"""Band power over time for the normal print and the three defects (low / mid / high band).

    python band_power.py [--data-dir data/sample] [--out assets/band_power.png]
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from common import DEFAULT_DATA_DIR, DEFECT_INTERVALS, band_power_series, load  # noqa: E402

BANDS = [("low 3-15 Hz", 3, 15), ("mid 15-50 Hz", 15, 50), ("high 50-130 Hz", 50, 130)]
COLORS = ["#2C7BB6", "#33A02C", "#D62728"]
ORDER = [("normal1", "Normal"), ("hole", "Hole defect"), ("pattern", "Pattern defect"), ("speed", "Speed defect")]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR, type=Path)
    parser.add_argument("--out", default=Path("assets/band_power.png"), type=Path)
    args = parser.parse_args()

    fig, axes = plt.subplots(4, 1, figsize=(12, 10), sharex=True)
    for ax, (name, title) in zip(axes, ORDER):
        times, power = band_power_series(load(name, args.data_dir), BANDS)
        for (band, _, _), color in zip(BANDS, COLORS):
            ax.plot(times, power[band], color=color, lw=1.3, label=band)
        for label, start, end in DEFECT_INTERVALS.get(name, []):
            ax.axvspan(start, end, color="#999999", alpha=0.12 if "124" in label or "50 %" in label else 0.25)
        ax.set_yscale("log")
        ax.set_ylabel("band power [g²]")
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
        ax.grid(True, ls=":", alpha=0.5)
    axes[0].legend(loc="upper right", ncol=3, fontsize=9)
    axes[-1].set_xlabel("time [s]")
    fig.suptitle("Band power of total_mag (Welch, 2 s windows). Grey: defect layers from the printer log",
                 fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.97])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(args.out, dpi=150)
    print("saved", args.out)


if __name__ == "__main__":
    main()
