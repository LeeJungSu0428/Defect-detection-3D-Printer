"""Build the small sample in data/sample/ from the full preprocessed CSVs.

The full files (about 65 MB each, 10 columns) are not in this repository. The sample keeps
only the two columns the analysis scripts read (time_s and total_mag), rounded to 6
significant digits and gzip-compressed.

    python tools/make_sample.py --src /path/to/full/preprocessed_csvs
"""
import argparse
from pathlib import Path

import pandas as pd

FILES = [
    "preprocessed_normal1_normal.csv",
    "preprocessed_normal2_normal.csv",
    "preprocessed_normal3_normal.csv",
    "preprocessed_hole_defect_hole.csv",
    "preprocessed_pattern_defect_pattern.csv",
    "preprocessed_speed_defect_speed.csv",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--src", required=True, type=Path, help="folder with the full preprocessed CSVs")
    parser.add_argument("--dst", default=Path(__file__).resolve().parents[1] / "data" / "sample", type=Path)
    args = parser.parse_args()
    args.dst.mkdir(parents=True, exist_ok=True)

    for name in FILES:
        df = pd.read_csv(args.src / name, usecols=["time_s", "total_mag"])
        out = args.dst / (name + ".gz")
        df.to_csv(out, index=False, float_format="%.6g", compression="gzip")
        print(f"{out.name}: {len(df)} rows, {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
