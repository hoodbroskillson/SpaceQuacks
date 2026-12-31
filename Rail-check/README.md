# Five ways to catch a rocket

**Open `Rail-check/Rails.html` from the [Play release](../docs/DATA.md)** in Chrome or Edge. A flight number identifies a pair within the selected panel. The number alone can point to other flights in other panels.

We asked whether a simulated pilot would still win if the same rail contact were calculated another way. Each drop starts from the saved state as the lower pin reaches 4 cm of clearance. Both simulated arms have already closed. The booster falls under gravity. The pilot, engines and applied wind stop at the handoff. Changing the contact model leaves the approach unchanged.

## Start with Five Settings in the [Play release](../docs/DATA.md)

The viewer opens on **#07423** with stiff springs. Press **Watch Five Settings**, then **See data** to return to the two contact timelines. Press **CC** in the player for English captions. The adjacent [subtitle file](Watch/Five-Settings.srt) works with other players.

We selected this example after the study. Across 8,192 reversal pairs, 709 saw Reflex hold all five settings while Early trim missed all five. After requiring both to hold every setting in normal wind, Reflex to act only on reversal, clear closing arms and no forbidden loaded contacts, 587 remained. Just one also showed both rails eventually taking load for Early trim in every case, with the second rail consistently too late. [The selection and the measurements](flight-7423.json) are recorded for that flight.

With the rail springs twice as stiff, the second rail took load at 1.6575 seconds for Early trim and 0.445 seconds for Reflex. Early trim also missed the 42 cm entry limit with a 51.4 cm pin gap. The two outcomes in this flight illustrate that difference. The five settings repeat the same handoff, so 5/5 here is a count of settings on one flight.

## Compare the other three film flights

- **Early Trim #00142.** The extra correction can start at 91 m instead of 5 m. Try the other settings. The result holds for all five.
- **Wind Check #01962.** The sensor reverses its sign. Both rails must engage by 0.75 s. The forecast pilot takes 1.4225 s to reach the second rail. The pilot with a check takes 0.3025 s. Change to **Honest sensor** and both hold.
- **Six Readings #02017.** Here the wind itself reverses. Try **Stiff springs**. The catch that looked decisive on standard rails becomes a miss. Switch to **Reflex · normal wind** to see the same start without the reversal.

**Next change** moves to an example where changing a setting changes at least one verdict. **Next gain** and **Next loss** move within the current setting. **Next 5/5 gain** finds another pair where only the second pilot held in every setting. The button to fly a pair uses the adjacent `Storm.html` where a direct link is available. The timelines in this viewer use the original contact times. In a film, playback can be slowed down and paired by time since each handoff.

## Results on the recorded starts

The table gives the second pilot’s extra holds over the first. Positive values favour the second pilot. Each column counts the same courses as its neighbours. The final two columns let the settings change between pairs or between pilots.

| Panel | Pairs | Standard | Half step | Quarter step | Low friction | Stiff | Per pair | Per pilot |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Early vs late trim | 8,192 | +2,087 | +2,086 | +2,086 | +2,313 | +2,547 | +1,798 | +1,611 |
| Mixed · normal wind | 4,096 | +31 | +31 | +31 | −15 | +127 | −56 | −128 |
| Mixed · reversal | 4,096 | +1,109 | +1,108 | +1,108 | +1,075 | +777 | +567 | +529 |
| Reflex · normal wind | 8,192 | −11 | −11 | −12 | −13 | −11 | −53 | −503 |
| Reflex · reversal | 8,192 | +1,007 | +1,007 | +1,007 | +1,010 | +899 | +692 | +434 |
| Honest sensor | 2,048 | −6 | −6 | −6 | −6 | −9 | −31 | −123 |
| Reversed sensor | 2,048 | +11 | +11 | +11 | +11 | +16 | −10 | −111 |
| Forecast vs local | 2,048 | −56 | −56 | −56 | −62 | −54 | −69 | −100 |

- **One setting for all** takes the smallest of the first five results for a row. A single model choice applies to every start.
- **Per pair** takes the worst result independently for each start. Both pilots on that start get the same setting. A gain contributes +1 only if it survives every setting. A loss contributes −1 if any setting permits it.
- **Per pilot** lets each pilot face a different setting on each start. This deliberately pessimistic comparison charges every possible lost hold by the second pilot and every possible rescued miss by the first. The standard setting is one of the choices. This is why subtracting the two charges from the standard lead gives the exact minimum.

**Early Trim** gained 2,087 holds with standard contact. Of its 7,927 holds, 471 could be lost in another setting. Five of Late Trim’s misses could turn into holds. Deducting both costs leaves 1,611. Requiring both pilots to face the same setting within each pair raises the floor to 1,798. The least favourable fixed setting still gives a lead of 2,086.

**The sensor comparison** can point in different directions. Rail Check led Rail Forecast with the reversed sensor under each of the five fixed settings. If settings can change with each pair, a net loss of 10 is possible. The film shows one rescue. It cannot establish which pilot to choose under arbitrary changes.

**The normal-wind Mixed comparison** changed sign when sliding friction fell from 0.62 to 0.23. The fixed-setting result went from 31 extra holds to 15 fewer. With the push reversed at 5 m, Mixed gained at least 777 holds under every fixed setting. It also introduced new interference. The [full table](conditions.csv) includes those costs. A count advantage alone does not pass a risk test.

**Reflex** on the reversed wind panel changed the lead from +1,007 with standard rails to +899 for the worst fixed setting. Its floor when both pilots share a setting on each start is +692. In normal hard wind, those three results are −11, −13 and −53.

The forecast comparison includes the closing-arm clearance check. The earlier report also gives a historical drop-only measurement. In a drop-only calculation an obstructed approach can receive credit for a good drop. Here it always fails.

## What these numbers cover

- The 38,912 paired comparisons cover the 20,480 weather starts in the interactive logs plus 2,048 original rail starts. The normal and reversed settings reuse starts. Three comparison rows share the original rail starts. There are 22,528 starting positions in these four sets, counting each set once. Do not treat 38,912 as the number of independent histories.
- All 77,824 pilot approaches stay in the counts. There are 60 missing handoffs across the comparisons. Our test evaluated 388,820 available states across the five settings. The raw records distinguish a missing handoff from a reached state too far outside the contact model’s working range. 388,820 drops ran through the solver.
- The original requirements for entry, forbidden contacts and load support stay fixed. Each rail must exceed 5% of vehicle weight by 0.75 seconds. Those first loads may differ by at most half a second. The final half second requires continuous support from both rails. The entry and retention checks use the unrounded data.
- Rows use the original 400 Hz solver, then 800 Hz, 1,600 Hz, lower friction at 400 Hz and twice the spring stiffness at 400 Hz. The friction and stiffness changes are independent. There is no combined change. No statement covers values between these settings.
- The comparison is retrospective and conditional on the saved handoffs. It makes no inference about untested real hardware. All settings use the same MuJoCo solver and the same model of a game. The separate 65,536-start test stays separate. No controller was retrained or reselected here.

## Verification

The check matches all standard drops to the original records and matches the extra settings wherever they were already available. It constructs the remaining drops from the archived handoffs. The score is reconstructed independently from measurements and approach clearance. The viewer verifies each packed panel’s SHA-256 value and recomputes all the summary counts on load.

The [Lean supplement](Envelope.lean) proves 15 statements about finite choices and checks all 38,912 pairs in an integer projection. Eleven deliberately changed ledgers must be rejected. A second calculation through the Python MuJoCo bindings independently constructs initial poses, measures contact forces and checks all 26 summary fields on 640 drops across 829,440 solver steps. The maximum absolute difference across those numeric fields was 7.50372e-10. The [unit tests](unit.py) also enumerate 1,024 possible paired success patterns and 625 contact and missing-handoff cases.

To repeat the calculation, follow the [data and build guide](../docs/DATA.md). With Lean and leanchecker installed on PATH, run the following in PowerShell from the source root.

```powershell
.venv\Scripts\python.exe Rail-check\recheck.py --workers 5
```

The replay retains the original result files and compares every recomputed array. The reading copy, summary tables and diagnostic receipts are regenerated from those files. Use the recorded compiler, Python, browser and Lean versions for exact reproduction. To exercise the player, copy the film and stills from the Play release into `Rail-check/Watch` and add `--browser`. The studio-only `--video` option also requires FFmpeg, ffprobe and the original mix, which is outside the public release.

To render a fresh copy, first complete the repeat above. This reconstructs #07423 from the frozen pilots and compares all 20 drop histories to the original data. Supply an original 24-second stereo mix at `film/final/storm.wav` and run the following from the source root.

```powershell
node Rail-check/render.mjs movie 1728 0 1440
.venv\Scripts\python.exe Rail-check\encode.py --fresh --record
```

The first command writes 1,440 JPEGs under `.staging/five-frames`. The second puts two videos and three stills under `.staging/five-fresh`. The encoder refuses to overwrite an existing video. The released MP4 checksums identify those exact files. GPU and encoder differences can change individual pixels and the checksum on a new render.

## Files

The data and films ship separately. See the [release map](../docs/DATA.md) for setup instructions.

- `Watch` holds the 24-second cut, three frames and captions. `film.json` records the social cut and 60 fps master. The large master is kept separately. `story.py`, `cut.js`, `render.mjs` and `encode.py` create the film using the original simulator project.
- `plan.json` names each panel, the two pilot indices by name, the sample size and the original comparison coverage. `results/lock.json` fingerprints the input files and replay.
- `results/*.npz` holds the 26 measurements, arm status, missing-handoff flags, pilot order, setting order and original course hashes. For a selected pair, index `contacts[flight_number-1, pilot, setting, :]`. The first pilot is index zero. The field order is `DETAILS` in `research/cradle_engine.py` in the main source ZIP.
- `summary.json` holds the three lower values, exposure counts and the maximum number of new interferences and missing handoffs over the matched pairs. Each risk is maximized separately. Red in the viewer marks an observed contact count over 0.5%. It is a display aid.
- `conditions.csv` reports all five conditions for each panel. The viewer also exports all individuals in a selected panel. Times in the individual CSV are seconds, gaps are millimetres rounded for display and an empty time means the corresponding event was absent.
- `independent.json`, `unit.json` and `lean.json` preserve checks and source fingerprints. See [credits](../Notices/README.md).
