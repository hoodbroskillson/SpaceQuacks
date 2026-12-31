# The larger Reflex test under five rail settings

This folder extends the frozen 65,536-start replication. The separate analysis is retrospective. We had seen the replication under standard rails and the earlier five-setting results before we fixed [this design](design.json). The earlier studies keep their own samples, thresholds and verdicts. These calculations cover a simulated game.

Read [settings.csv](settings.csv) for all 28 rows. The [measured counts and interval endpoints](results.json) also include both risk bounds. The copy checker embeds the same table and a weather slider. All comparisons keep failed approaches.

## What changed

Each of the 65,536 starts appears twice, in normal hard wind and with a wind reversal at the 5 m trigger. Early trim (Level in the files), Pulse and Reflex all fly from reset in each weather. This gives 393,216 approaches. After the handoff we evaluate five alternatives on the same approach. There are 1,966,080 outcome records including missing handoffs. A missing handoff is a miss. Some arrivals fall outside the contact model’s working range.

- **Standard** uses the 400 Hz model. **Half** and **quarter step** use 800 Hz and 1,600 Hz. **Low friction** changes sliding friction from 0.62 to 0.23. **Stiff** doubles the stiffness of both rail springs. Each fixed row applies one setting to the entire panel.
- **Shared** lets each matched pair face its own least favourable setting. The two pilots on the same start share it. Count a gain only when it occurs on every setting. Count a loss when any setting allows it.
- **Separate** independently takes the worst setting for Reflex and the best for its comparator. This can assign different conditions to two identical approaches. It is a deliberately extreme stress test.
- Additional contacts and missing handoffs use the setting that maximises each risk separately. The rows limit individual quantities. Their worst outcomes need not occur on a single assignment of settings.

The pilots and the wind histories stay fixed. We compare every original 64-start block digest against the nominal slice, including the approach data, contact summaries, sensor values and handoff states. We also compare the trigger time, verify the selected branch for every Reflex approach, and check each decision predicate from measured values. The five alternatives change contact after the action. They do not change what the duck sensed or chose.

## How to read the intervals

Net change means gains minus losses on paired starts divided by 65,536. The CSV shows intervals in percentage points and upper bounds on additional risks in percent. A positive change favours Reflex. The primary comparison is Reflex versus Early trim. Reflex versus Pulse is diagnostic.

The joint rule needs a lower change bound above −0.50 points in normal hard wind and above +0.50 points on reversal. Each of the two additional risk upper bounds must be at most 0.50% in each weather. The original thresholds apply before display rounding.

The calculation reuses the original binomial tail probability 1/4,320. For each row there are two tails for gains, two for losses and one upper tail per risk. With two weather cases, two comparisons and seven choices this totals 168 one-sided limits. Their error budgets add to 3.89%. A union bound does not require independence across rows. The binomial model assumes independent draws within each population. The retrospective choice of this analysis limits inference. The data say nothing about untested settings, actual rockets or physical robots.

The mixture calculation linearly combines the two sets of bounds at an assumed share of reversals. It requires a lower change bound above +0.50 points and both risks at or below 0.50%. Its target differs from the normal-wind allowance. The CSV gives the first whole percentage of reversals to clear this target. An empty entry means none of the 101 proportions did. No actual frequency is measured.

## Repeat it

Follow the [data and verification guide](../docs/DATA.md) to restore the frozen inputs and run `Setup Storm.cmd`. Use the existing command prompt or PowerShell in the repository root.

```powershell
.venv\Scripts\python.exe Repeat-rails\readout.py
.venv\Scripts\python.exe Repeat-rails\replicate.py --smoke
.venv\Scripts\python.exe Repeat-rails\replicate.py
```

The first command checks the stored outcomes, counts, all integer brackets and mixture decisions. The second replays the first, middle and last blocks. The third computes all starts, compares every field in this archive and can take over an hour. Set `STORM_WORKERS` to change worker count. We used 8 for the first expanded run. Omit `--record` to keep the reference unchanged.

## Data format

`outcomes.npz` contains two little-endian unsigned 32-bit arrays, `normal` and `reversal`, each shaped [65,536, 3, 5]. The orders are in `design.json`. Multiply a zero-based block by 64 and add a slot from 0 to 63 to index a start. The fourth field of the original `normal_reading` and `reversal_reading` records tells whether Reflex chose Pulse. `raw` holds 1,024 SHA-256 digests over the complete input IDs and numerical summaries of all five settings. The source ZIP holds the original nominal digests in `Evidence/Storm/Cradle/Reflex/Replication`.

The low three bits match the original game record. Bit 0 is a hold, bit 1 an interfering contact and bit 2 a missing handoff. The remaining bits encode failures of individual tests.

| Bits | Measurement |
|---|---|
| 3 | Closing arm interference |
| 4 through 9 | Entry offset, speed, vertical speed, pin gap, tilt and angular speed |
| 10 through 13 | No solver run, missing rail load, late load and excessive time between loads |
| 14 through 16 | Insufficient final support, forbidden loaded contact and escape |
| 17 through 22 | Excess port force, starboard force, travel, penetration, rebound and swing |

A bit can describe an unused zero measurement when there is no handoff. Check bit 2 first. `summary.simulated` counts records that actually used the contact solver. The code rejects every solver warning.

The reader verifies adjacent integer brackets at resolution 1/100,000,000 using the independent recurrence in `tests/replication_audit.py`, then compares the result with beta quantiles. In `results.json`, divide the `net`, `risk` and `limits` arrays by `probabilityDenominator` to get proportions. The `counts` order is gains, losses, extra contacts and extra missing handoffs. The six entries in `limits` are the lower and upper limits of gain, then loss, then both risk upper limits. The `tests` section records the two endpoint decisions, their conjunction and the first whole mixture percentage.
