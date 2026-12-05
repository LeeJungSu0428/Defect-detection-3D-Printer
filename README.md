# 3D Printer Vibration: Frequency-Domain Defect Analysis

Two accelerometers on a 3D printer record vibration while it prints a cube. Some prints contain a deliberate defect: a hollow region, a different infill pattern, or a changed print speed. This repository is my part of a course team project: the **frequency-domain (FFT) analysis**. Band power from Welch spectra changes during all three defect types, beyond the spread of the normal prints. A peak-frequency rule flags the speed-up defect; run online (past data only), it raises its alarm 52 s after the speed-up starts.

![Band power](assets/band_power.png)

*Band power of the vibration magnitude in three frequency bands. Grey: the defect layers, read from the printer's layer log. Speed defect: dark grey is the 166 % section, light grey the 124 % and 50 % sections.*

## Task

| | |
|---|---|
| Sensors | Two MPU6050 IMUs, one on the print head and one on the bed. 3-axis acceleration from each (6 axes in total); the gyroscopes are not used. About 268 Hz |
| Print | A cube, 128 layers, about 20 minutes per recording including warm-up |
| Normal | 3 normal prints |
| Defects | One print each. **Hole**: hollow circular region inside the cube (layers 28–99). **Pattern**: Archimedean-chords infill instead of the normal infill (layers 41–90). **Speed**: print speed 166 % (layers 50–80), 124 % (80–100), 50 % (100–128) |
| Goal | Show whether frequency-domain features reveal each defect, and when |

The defect intervals in seconds come from the `layer_num` column of the printer log, not from estimates.

## Team Project Context

The course team (six students) compared anomaly detectors on **time-domain** window features (RMS, peak-to-peak, kurtosis, crest factor, percentiles) against raw input. On these cube prints, the team's models (One-Class SVM, autoencoder) detected all three defects with both input types. The team then printed a gear with harder defects (pattern change, 3 mm and 1 mm holes, speed change) and compared One-Class SVM, Isolation Forest, LOF, Mahalanobis distance and an autoencoder. In the team's final presentation, all five models detected the gear's speed defect. The gear's pattern defect was detected only very late by every model, and One-Class SVM effectively missed it. The team named frequency-domain features as the next step.

This repository analyses the **cube** recordings in the frequency domain, so its results are not a comparison with the team's gear results. The gear recordings and the team's time-domain pipeline are not included here. A first check of the same band-power analysis on the gear prints found no clear difference from the normal gear prints.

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
    E --> I["Pattern drop rule (exploratory)<br/>mid band < 0.8 × lowest normal<br/>for ≥ 30 windows (~30 s)"]
```

## How It Works

| Step | What happens | Key settings |
|---|---|---|
| 1. Signal | `total_mag` = magnitude of all six axes. One channel that reacts to both the head and the bed | Sampling rate 268 Hz, so frequencies up to 134 Hz |
| 2. Band power | Slide a 2 s window (50 % overlap). Welch PSD of each window, integrated over three bands. Rolling median over 40 windows (~40 s) | `nperseg`=128 (2.1 Hz resolution, 7 averaged segments) |
| 3. Peak frequency | Slide a 6 s window (3 s step). Frequency of the strongest PSD line between 3 and 130 Hz. Rolling median over 7 windows. Below 3 Hz is the slow back-and-forth of the head and is excluded | `nperseg`=1024 (0.26 Hz resolution) |
| 4. Speed rule | Compare the test print's peak frequency with a normal print at the same time stamp. Flag windows more than 4 Hz higher. Report runs of at least 10 windows | Reference: normal print 1 |
| 5. Pattern drop rule (exploratory) | Normalise mid-band power to the same file's 420–510 s. Flag windows below 0.8 × the lowest normal print at the same time stamp. Report runs of at least 30 windows | References: the normal prints. Factor and run length chosen on these recordings |

The smoothing in steps 2 and 3 is a centred rolling median, which looks ahead ~20 s (band power) and ~15 s (peak frequency). The figures and flagged regions use it. Online timing is measured separately with past-only smoothing (`evaluate.py`).

## Results

### Band power changes during all three defects

Median band power inside the defect interval, divided by the same file's median during steady printing before any defect (420–510 s). The three normal prints over the same interval show how much a normal run varies. Full table: `python evaluate.py`.

| Defect interval | low 3–15 Hz | mid 15–50 Hz | high 50–130 Hz | Normal prints, same interval |
|---|---|---|---|---|
| Hole (521–972 s) | 1.09x | **1.56x** | 1.17x | 0.97x – 1.01x |
| Pattern (599–858 s) | 0.72x | **0.54x** | 0.89x | 0.97x – 1.01x |
| Speed 166 % (657–765 s) | **2.95x** | **3.13x** | 1.86x | 0.96x – 1.01x |
| Speed 124 % (765–848 s) | 2.09x | **2.34x** | 1.46x | 0.99x – 1.03x |
| Speed 50 % (848–1145 s) | 0.11x | **0.07x** | 0.19x | 0.88x – 1.01x |

- The **mid band (15–50 Hz)** moves for every defect, in a different direction for each: up for the hole, down for the pattern, up or down with the speed.
- The **pattern defect** lowers mid-band power by almost half, while the normal prints stay within 3 %. The team's detectors missed the pattern defect on the gear prints, not on these cube prints.
- These are interval medians from one recording per defect. They show the features carry the information. They are not a tested window-by-window detector for hole and pattern (see [Limitations](#limitations)).

### Peak frequency finds the speed-up

![Peak frequency](assets/speed_peak_frequency.png)

During normal printing the dominant line sits at 3.7 Hz. In the 166 % section of the speed print it moves to 8.4 Hz.

| Test recording vs normal print 1 | Detected regions | Assessment |
|---|---|---|
| Speed | 667–760 s | The flagged region starts 10 s after the speed-up at 657 s (layer 50) and ends with the 166 % section (765 s). The alarm itself comes later (see below) |
| Speed, 124 % section | none | Difference about +2 Hz, below the 4 Hz threshold |
| Speed, 50 % section | none | The rule only looks for an increase |
| Normal 2, normal 3, hole, pattern | only in 18–183 s | False alarms during warm-up and homing, before printing starts. **None during printing** |

The peak moves by a factor of 2.3 for a 1.66x speed-up. So the dominant line switches to a different spectral component instead of scaling with speed. Following one harmonic over time would be a more direct speed measure.

**When would an alarm fire?** A region only counts once 10 flagged windows are complete, and the centred smoothing uses future windows. So the start of the flagged region is not the detection delay. Measured on the speed recording (onset 657.3 s):

| Smoothing | Flagged region | Run of 10 windows complete at | Delay after onset |
|---|---|---|---|
| Centred (figure above) | 667–760 s | 700.4 s | 43 s (uses ~15 s of future data) |
| **Past only (online)** | 676–769 s | **709.4 s** | **52 s** |

### Dominant frequency moves with a speed-up, not with the pattern change

Median dominant frequency in each defect interval (10th–90th percentile in brackets), same settings as the peak-frequency rule:

| Interval | Defect print | Normal prints, same interval |
|---|---|---|
| Reference, 420–510 s | 3.7 Hz [3.1–3.7] | 3.7 Hz in all three |
| **Pattern** (599–858 s) | **3.7 Hz** [3.7–3.7] | 3.7 Hz |
| **Speed 166 %** (657–765 s) | **8.4 Hz** [7.9–8.4] | 3.7 Hz |
| **Speed 124 %** (765–848 s) | **5.5 Hz** [5.0–5.8] | 3.7 Hz |
| Speed 50 % (848–1145 s) | 3.7 Hz [3.1–5.0] | 3.7 Hz [3.7–6.0 to 6.3] |
| Hole (521–972 s) | 3.9 Hz [3.7–8.6] | 3.7 Hz |

- The pattern defect changes the **energy** in the mid band (0.54x) but not the dominant frequency. A speed-up **moves** the dominant frequency (3.7 → 5.5 → 8.4 Hz). So whether the dominant frequency moved separates a speed-up from the pattern change in these recordings. Amplitude statistics such as RMS or kurtosis do not carry this information directly.
- **The 50 % slow-down does not move it.** The dominant frequency stays at 3.7 Hz. A slower line may lie below the 3 Hz lower limit of the analysis, but this was not checked. In band power, the slow-down looks like the pattern defect (all bands lower) and differs only in size (mid band 0.07x vs 0.54x).
- This is a signal that could separate defect types, not a tested classifier. Each defect type was printed once.

### Mid-band drop tracks the pattern defect (exploratory)

The pattern defect lowers mid-band power by about half (table above). A simple rule tests whether this works window by window: flag windows where mid-band power, normalised to 420–510 s, is below 0.8 × the lowest normal print at the same time stamp, for at least 30 windows. To check false alarms, each normal print is tested against the other two.

| Test recording | References | Flagged regions (centred) | Flagged regions (past only) | First online alarm |
|---|---|---|---|---|
| **Pattern** (defect 598.6–858.3 s) | normal 1, 2, 3 | 606–849 s | 625–868 s | **655.5 s, 57 s after onset** |
| Normal 1 | normal 2, 3 | 90–119, 171–215, 332–398 s | 109–138, 190–233, 351–417 s | 139.7 s (**false alarm**) |
| Normal 2 | normal 1, 3 | none | none | none |
| Normal 3 | normal 1, 2 | none | none | none |
| Hole | normal 1, 2, 3 | none | none | none (the hole raises mid-band power) |
| Speed | normal 1, 2, 3 | 851–1115 s | 870–1134, 1160–1201 s | 901.0 s (the 50 % slow-down from 848.2 s, a real defect) |

- On the pattern print, the flagged region covers nearly all of the defect interval (606–849 s vs 598.6–858.3 s) and ends with it. No other window of that recording is flagged, warm-up included.
- **Normal 1 produces false alarms.** All of them end before 420 s. Most fall in warm-up. The last one overlaps the start of normal 1's printing (367.7 s) by 30 s (centred) or 49 s (past only). The rule compares prints at the same clock time, and their start times differ. This is the likely cause, but it is not verified. Ignoring windows before 420 s would remove these alarms in these recordings, but that gate would be chosen after seeing the result.
- The 0.8 factor and the 30-window run were chosen on these recordings, with one pattern print. This shows the signal is usable, not that the rule generalises.

**How fast, and at what cost?** The detection delay depends on the settings. `evaluate.py` sweeps smoothing (10/20/40 windows), factor (0.7/0.8/0.9) and run length (10/20/30 windows), all with past-only smoothing. Selected rows:

| Smoothing | Factor | Run | Pattern alarm after onset | Normal false alarms (all / during printing, after 420 s) | Hole print flags |
|---|---|---|---|---|---|
| 40 | 0.8 | 30 | 57 s (settings above) | 3 / 0 | 0 |
| 10 | 0.8 | 30 | 35 s | 0 / 0 | 0 |
| 10 | 0.9 | 30 | 32 s | 0 / 0 | 0 |
| 10 | 0.8 | 20 | 25 s | 6 / 1 | 0 |
| 10 | 0.9 | 10 | 12 s | 15 / 4 | 4 |

- Every setting with no normal-print false alarm during printing detects the pattern defect **32–61 s** after onset.
- Faster detection (12–26 s) is possible only with false alarms on normal prints during printing. Two settings raise their first alarm on the pattern print before the defect starts.
- All rows are tuned and tested on the same single pattern print, so picking the best row would overstate performance. The honest summary: on this print, the rule detects the defect within about 30–60 s without false alarms on the three normal prints during printing.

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
- **Interval medians, not a detector.** The band-power results compare medians over the known defect interval. Window-by-window rules exist for two defects: the speed rule, and an exploratory drop rule for the pattern defect. Their false alarms were checked only on the recordings here. There is no window-by-window rule for the hole defect.
- **Detection delay.** Online alarms come about 50 s after onset (speed 52 s, pattern 57 s). Most of this is the confirmation run and the smoothing, which trade speed for fewer false alarms.
- **Speed rule covers speed-ups only.** It misses the 124 % section and the 50 % slow-down. It also fires during warm-up, so it must only run after printing starts.
- **No time alignment.** Both rules compare prints at the same clock time. For the speed rule, the printing starts differ by 17 s, which works here because the normal dominant frequency is steady. For the drop rule, the different start times are the likely cause of normal 1's false alarms before 420 s.
- **Low sampling rate.** At 268 Hz the spectrum ends at 134 Hz. Stepper-motor vibration above that is lost or folded into lower frequencies.
- **Fixed settings.** Bands, window lengths, the 4 Hz margin, the 10-window rule, the 0.8 factor and the 30-window rule were all chosen by looking at these same recordings. There is no held-out data.

## How to Run

```bash
pip install -r requirements.txt          # numpy >= 2.0 (np.trapezoid), scipy, pandas, matplotlib
python band_power.py                     # -> assets/band_power.png
python speed_peak_frequency.py           # -> assets/speed_peak_frequency.png, prints detected regions
python evaluate.py                       # all tables in this README, including timing and the drop rule
```

All scripts read `data/sample/` by default. Use `--data-dir` to point them at the full preprocessed CSVs. `speed_peak_frequency.py --test hole` runs the speed rule on another recording.

## Data

`data/sample/` holds the six recordings used here (3 normal, 3 defect), reduced to the two columns the scripts read: `time_s` and `total_mag`. They are rounded to 6 significant digits and gzip-compressed, about 2 MB each. The scripts give the same results on the sample and on the full files.

The full preprocessed files (about 65 MB each, all six axes) and the raw sensor logs are not included. `tools/make_sample.py` rebuilds the sample from the full files.
