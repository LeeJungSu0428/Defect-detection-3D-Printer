# 3D Printer Vibration: Frequency-Domain Defect Analysis

Two accelerometers on a 3D printer record vibration while it prints a cube. Some prints contain a deliberate defect: a hollow region, a different infill pattern, or a changed print speed. This repository is my part of a course team project: the **frequency-domain (FFT) analysis**. Band power from Welch spectra separates all three defect types from normal prints. A peak-frequency rule finds the speed-up defect about 10 s after it starts.

![Band power](assets/band_power.png)

*Band power of the vibration magnitude in three frequency bands. Grey: the defect layers, read from the printer's layer log. Speed defect: dark grey is the 166 % section, light grey the 124 % and 50 % sections.*

## Task

| | |
|---|---|
| Sensors | Two MPU6050 accelerometers, one on the print head and one on the bed. 6 axes, about 268 Hz |
| Print | A cube, 128 layers, about 20 minutes per recording including warm-up |
| Normal | 3 normal prints |
| Defects | One print each. **Hole**: hollow circular region inside the cube (layers 28–99). **Pattern**: Archimedean-chords infill instead of the normal infill (layers 41–90). **Speed**: print speed 166 % (layers 50–80), 124 % (80–100), 50 % (100–128) |
| Goal | Show whether frequency-domain features reveal each defect, and when |

The defect intervals in seconds come from the `layer_num` column of the printer log, not from estimates.

## Team Project Context

The course team (six students) compared anomaly detectors on **time-domain** window features (RMS, peak-to-peak, kurtosis, crest factor, percentiles) against raw input: One-Class SVM, Isolation Forest, LOF, Mahalanobis distance and an autoencoder. In that study, all models found the speed defect and none found the pattern defect reliably. The team named frequency-domain features as the next step. This repository is that step. The team's time-domain pipeline is not included here.

## Pipeline

```mermaid
flowchart LR
    A["6-axis acceleration<br/>head + bed"] --> B["Team preprocessing<br/>uniform 0.003723 s grid, g units,<br/>gravity offset removed"]
    B --> C["total_mag<br/>magnitude over all 6 axes"]
    C --> D["Sliding windows<br/>Welch PSD"]
    D --> E["Band power<br/>3-15 / 15-50 / 50-130 Hz<br/>2 s windows"]
    D --> F["Peak frequency<br/>strongest line in 3-130 Hz<br/>6 s windows"]
    E --> G["Compare with normal prints<br/>over the same interval"]
    F --> H["Speed rule<br/>peak > normal + 4 Hz<br/>for ≥ 10 windows (~30 s)"]
```

## How It Works

| Step | What happens | Key settings |
|---|---|---|
| 1. Signal | `total_mag` = magnitude of all six axes. One channel that reacts to both the head and the bed | Sampling rate 268 Hz, so frequencies up to 134 Hz |
| 2. Band power | Slide a 2 s window (50 % overlap). Welch PSD of each window, integrated over three bands. Rolling median over 40 windows (~40 s) | `nperseg`=128 (2.1 Hz resolution, 7 averaged segments) |
| 3. Peak frequency | Slide a 6 s window (3 s step). Frequency of the strongest PSD line between 3 and 130 Hz. Rolling median over 7 windows. Below 3 Hz is the slow back-and-forth of the head and is excluded | `nperseg`=1024 (0.26 Hz resolution) |
| 4. Speed rule | Compare the test print's peak frequency with a normal print at the same time stamp. Flag windows more than 4 Hz higher. Report runs of at least 10 windows | Reference: normal print 1 |

## Results

### Band power separates all three defects

Median band power inside the defect interval, divided by the same file's median during steady printing before any defect (420–510 s). The three normal prints over the same interval show how much a normal run varies. Full table: `python evaluate.py`.

| Defect interval | low 3–15 Hz | mid 15–50 Hz | high 50–130 Hz | Normal prints, same interval |
|---|---|---|---|---|
| Hole (521–972 s) | 1.09x | **1.56x** | 1.17x | 0.97x – 1.01x |
| Pattern (599–858 s) | 0.72x | **0.54x** | 0.89x | 0.97x – 1.01x |
| Speed 166 % (657–765 s) | **2.95x** | **3.13x** | 1.86x | 0.96x – 1.01x |
| Speed 124 % (765–848 s) | 2.09x | **2.34x** | 1.46x | 0.99x – 1.03x |
| Speed 50 % (848–1145 s) | 0.11x | **0.07x** | 0.19x | 0.88x – 1.01x |

- The **mid band (15–50 Hz)** moves for every defect, in a different direction for each: up for the hole, down for the pattern, up or down with the speed.
- The **pattern defect**, which the team's time-domain detectors missed, lowers mid-band power by almost half, while the normal prints stay within 3 %.
- These are interval medians from one recording per defect. They show the features carry the information. They are not a tested window-by-window detector for hole and pattern (see [Limitations](#limitations)).

### Peak frequency finds the speed-up

![Peak frequency](assets/speed_peak_frequency.png)

During normal printing the dominant line sits at 3.7 Hz. In the 166 % section of the speed print it moves to 8.4 Hz.

| Test recording vs normal print 1 | Detected regions | Assessment |
|---|---|---|
| Speed | 667–760 s | Speed-up at 657 s (layer 50), detected 10 s later. Ends with the 166 % section (765 s) |
| Speed, 124 % section | none | Difference about +2 Hz, below the 4 Hz threshold |
| Speed, 50 % section | none | The rule only looks for an increase |
| Normal 2, normal 3, hole, pattern | only in 18–183 s | False alarms during warm-up and homing, before printing starts. **None during printing** |

The peak moves by a factor of 2.3 for a 1.66x speed-up. So the dominant line switches to a different spectral component instead of scaling with speed. Following one harmonic over time would be a more direct speed measure.

## My Contribution

This README covers my part of the team project.

My work:
- Built the frequency-domain analysis: Welch PSD on sliding windows, band power in three bands, dominant-frequency tracking
- Built the peak-frequency rule for the speed defect
- Produced the band-power comparison and the speed-detection figures used in the team's final presentation

For this repository, the two analysis scripts were cleaned up and given a shared module. Their algorithms and settings are unchanged, and they reproduce the presentation results (detected region 667–760 s). The defect intervals from the printer log and `evaluate.py` were added for this write-up.

**AI assistance.** I developed this project with an AI coding assistant (Claude Code). It helped write code and run analyses. The direction of the work and the decisions taken from the results were mine.

## Limitations

- **One recording per defect.** Each defect type was printed once, on one printer, with one part. The band-power changes have not been shown to repeat on other prints.
- **Interval medians, not a detector.** The band-power results compare medians over the known defect interval. A window-by-window rule with a threshold, its delay and its false-alarm rate was only built for the speed defect.
- **Speed rule covers speed-ups only.** It misses the 124 % section and the 50 % slow-down. It also fires during warm-up, so it must only run after printing starts.
- **No time alignment.** The speed rule compares the two prints at the same clock time. Their printing starts differ by 17 s, which works here because the normal dominant frequency is steady.
- **Low sampling rate.** At 268 Hz the spectrum ends at 134 Hz. Stepper-motor vibration above that is lost or folded into lower frequencies.
- **Fixed settings.** Bands, window lengths, the 4 Hz margin and the 10-window rule were chosen by looking at these same recordings. There is no held-out data.

## How to Run

```bash
pip install -r requirements.txt          # numpy >= 2.0 (np.trapezoid), scipy, pandas, matplotlib
python band_power.py                     # -> assets/band_power.png
python speed_peak_frequency.py           # -> assets/speed_peak_frequency.png, prints detected regions
python evaluate.py                       # tables in this README
```

All scripts read `data/sample/` by default. Use `--data-dir` to point them at the full preprocessed CSVs. `speed_peak_frequency.py --test hole` runs the speed rule on another recording.

## Data

`data/sample/` holds the six recordings used here (3 normal, 3 defect), reduced to the two columns the scripts read: `time_s` and `total_mag`. They are rounded to 6 significant digits and gzip-compressed, about 2 MB each. The scripts give the same results on the sample and on the full files.

The full preprocessed files (about 65 MB each, all six axes) and the raw sensor logs are not included. `tools/make_sample.py` rebuilds the sample from the full files.
