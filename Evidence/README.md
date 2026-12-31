# Flight records

## Storm Lab

Start with [the study](Storm/REPORT.md). The generated HTML edition in the [Play release](../docs/DATA.md) is built by Setup. The films show deliberately selected cases. Each table uses the full panel described in its heading. All scores refer to the simulated game.

| Folder under Storm | What to check |
|---|---|
| [Training](Storm/Training) | The twelve first wind searches, training statistics and checkpoints |
| `Storm/Flights` in the [data release](../docs/DATA.md) | Matched starts, scores and digests for the arrival, warning, timing and sensor tests |
| [Cradle](Storm/Cradle) | Spring-rail integration, handoff, support, five contact settings and model-specific training |
| [Cradle/Control](Storm/Cradle/Control) | Separately controlled clock, forecast and last-decision comparisons |
| [Cradle/Approach](Storm/Cradle/Approach) | Continuous closing-arm interference check on the previous trajectories |
| [Cradle/Level](Storm/Cradle/Level) | Early vs late trim, absolute gust timing, full matched panel, counts and film #00142 |
| [Cradle/Gust](Storm/Cradle/Gust) | Six weather changes, training mix, motion estimates and swapped update rules |
| [Cradle/Reflex](Storm/Cradle/Reflex) | The two later searches, threshold choice, full paired test, costs and input fingerprints |
| [Cradle/Reflex/Replication](Storm/Cradle/Reflex/Replication) | A separate fixed-size follow-up with the same rule and 101 hypothetical wind mixtures |
| [Lean](Storm/Lean) | Integer projections, source hashes, theorem and rejection checks |
| [G1](Storm/G1) | Independent wind-turbine comparison, source identifiers, CRCs, numeric bounds and prediction scores |

The two newest control studies distinguish an interrupted approach, an unacceptable entry, and a failed drop. The column names travel with the data. For a case in the flight log, the **number minus one** indexes its first dimension. After setup, run this example in Python from the project root. It reads both pilots from the Early Trim film.

```python
import numpy as np

with np.load("Evidence/Storm/Cradle/Level/hard.npz", allow_pickle=False) as panel:
    i = 142 - 1
    for label in ("LateTrim", "Level"):
        j = panel["arms"].tolist().index(label)
        c = dict(zip(panel["fields"].tolist(), panel["contact"][i, j]))
        clear = panel["sweep"][i, j, 0] == 0
        print(label, c["split"], c["dwell"], bool(clear and c["held"]))
```

A `sweep` status of 0 means cleared, 1 means overlap, 2 means unresolved at the depth limit, and 3 means no handoff. A full-path hold requires status 0 and the contact score. The contact summaries include simulated times, pin position and velocity, entry angle and spin, first engagements, peak loads, final support and exclusions. A missing sample can have zero-filled values. Use the `reached` and `simulated` flags before interpreting zeros.

The first two panels of each wind-change study reuse starts. A reversal modifies the push applied before the spatial wake. The sensor-flip test leaves the wind alone. Identifiers do not transfer between studies. Check numerator, cohort, comparison and clock before comparing rates.

The source package excludes the cached turbine archives, build products and virtual environment. The public viewing package contains selected CSVs, summary JSONs and the reading copy. Offline replays reconstruct complete stored starts from a lossless representation. Compressed records carry exact corrections to their predicted wind samples. The original bit patterns are checked in Node and at **Evidence → Verification**.

## Original simulator


All distances are simulated. The model uses metres, seconds and radians unless the column says otherwise. The rows come from the numerical simulation. Camera animation, rendering and editing happen afterward.

## What to open

- [Test-results.csv](Test-results.csv) covers all 15,360 scored evaluation flights. The last two columns apply to the adaptive multi-switch runs. A blank means that measurement does not apply. Trial numbers are one-based, just like the Results tab.
- [Training.csv](Training.csv) covers 161 generations, numbered 0–160. The 212,032 training flights exclude validation and final tests. The 10,000 founders flew the same four courses. [First-flights.csv](First-flights.csv) shows one attempt per founder on their first course.
- [Flight-0906.csv](Flight-0906.csv) and [Flight-0906-fixed.csv](Flight-0906-fixed.csv) are the two lanes in the uncut film. Both are identical through the state at 2.72 s. The first steering change applies to the following 20 ms step. The first aligned estimate is at 2.76 s.
- [Trial-0046-switches.csv](Trial-0046-switches.csv) lists the 40 steering changes in the second short. [Trial-0046.csv](Trial-0046.csv) and [Trial-0046-fixed.csv](Trial-0046-fixed.csv) contain the full trajectories.
- [Stress-0821.csv](Stress-0821.csv) is the near miss. The booster exceeded the tilt limit of 0.070 rad, about 4.01°.
- [report.json](report.json) gives single-switch and stress results and the hashes of the training code, cockpit and selected weights. [gauntlet.json](gauntlet.json) records the multi-switch evaluation with the same pilot.
- Browser-forty.csv, Browser-reverse.csv and Browser-wind.csv were exported from the fresh test panel. These additional 384 flights are separate from the 15,360 benchmark flights. Run `python tests/pairs.py Evidence/Browser-forty.csv` from the source directory to check the file against native MuJoCo.

## How to read the records

The first five conditions are normal, rewired, frozen, disconnected and stress. The first four share the same 2,048 starts. The latter three of those four use one hidden change. Frozen means the memory update is disabled from the start. Disconnected means the two physical links are open. The stress group is 1,024 new starts with a 1.7 multiplier on initial lateral displacement, horizontal velocity, tilt and gust magnitude, plus one change.

The remaining six groups pair the same 1,024 new starts with 3, 8 or 40 changes and with correction on or off. For a given pair, both lanes get the same events. A matched interval contains at least one post-step steering estimate that agrees with the active map before the next change. A pilot can catch without doing so every time. Over all 40-change tests the winner matched 29,927 of 40,960 intervals. Trial 46 was selected to illustrate an especially good flight.

## Sample columns

Each trajectory starts at reset and advances by 0.02 s. The state in a row describes the end of the previous step. The switch file uses the beginning of the affected step.

| Columns | Meaning |
|---|---|
| t, x, y, h | Time, horizontal position of the booster center, vertical distance above the catch plane |
| vx, vy, vz | Velocity, with positive vz pointing up |
| pitch, bank, dp, db | Two tilt coordinates and their rates |
| engine | Normalized thrust command after the engine response delay |
| stickX, stickY, pedal | Measured physical control positions after calibration |
| steerX, steerY | Actual steering after the hidden rotation |
| neck, yaw, foot | Three policy outputs before conversion to four motor targets |
| estimate, hiddenMap | Pilot memory and actual steering layout, in quarter turns from 0 to 3 |
| swapped, reason | Whether a change has occurred, and the termination code |
| pinX, pinY | Catch-pin midpoint relative to the target |
| used, votes, error | Integrated engine setting, number of memory changes and maximum beak socket residual so far |
| qneck, qpitch, qyaw, qfoot | Four simulated joint angles |
| slideX, slideY, slideZ, pedalAngle | Stick travel and pedal angle |
| tauN, tauP, tauY, tauF | Four motor forces in joint coordinates |

Termination codes are 0 flying, 1 caught, 2 off target, 3 hard landing, 4 unstable, 5 tower strike, 6 lost control and 7 timed out.

The reported offset is the length of the pin offset vector on the terminal step. For a crash far from the catch plane this is the offset at failure. It does not extrapolate to a hypothetical touchdown.
