# What the ducks learned

**Starting the extra wind correction at 91 m beat starting it at 5 m in the original hard weather.** The early pilot held 7,927 of 8,192 simulated catches. The late pilot held 5,840. When the push abruptly changed direction near the tower, starting early became a liability. We then taught a duck to decide when to add a second correction. It recovered 1,013 catches and gave up six during immediate reversals. It narrowly missed the separate requirement in normal wind. We left the pilot unchanged and ran one larger test. In that test it cleared both requirements. It still missed nearly two thirds of the reversed approaches.

Every scored flight began from reset. The films use selected replays. Open `Storm.html` and choose **Flight log → Film #00142** for the first example. Click either a win or a loss on the grid to see a different pair. The story numbers refer to different panels, so include the panel name when citing a flight.

## 1. Start the correction at 91 metres or 5?

Both pilots descend with local feedback the entire way. Each started with the same seated Microduck, learned steering adaptation, cockpit model and local rail controller. The experiment added 14 trainable coefficients per pilot. Both used 60 generations, 16 candidates, 40 training courses per generation, the same loss, random seed and 11 checkpoints scored on 512 validation courses. The lowest validation loss selected generation 48 for Early trim and 60 for Late trim. Neither pilot reads a forecast.

Early trim can add a correction below 91 m. It has eight height coefficients before the 5 m trigger and six time coefficients afterward. Late trim spends all 14 after 5 m. Their different schedules and interpolation bases are part of the comparison. The test cannot assign all of the effect to the start height alone.

| Outcome on the same hard start | Flights |
|---|---:|
| Both held | 5,788 |
| Early only | 2,139 |
| Late only | 52 |
| Neither held | 213 |
| Total | 8,192 |

Early trim held **96.77%** and Late trim held **71.29%**. The paired difference was **+25.48 percentage points**, with a simultaneous 95% interval of +23.43 to +27.46 points. There was one new interference and no new missing handoff. The upper bounds were 0.132% and 0.102%. The primary comparison cleared all three thresholds.

The hardware in this game has two pins. Their median vertical separation at handoff fell from 24.49 cm to 7.49 cm. The number reaching or exceeding 42 cm dropped from 1,633 to 150. Another 490 late runs would have scored as holds if the path through the closing arms had been ignored. All early holds cleared that check.

**Film #00142.** The late pilot arrived with a vertical separation of 60.84 cm. Both rails took load at first, but the second dropped below the required load before the test ended. The early pilot arrived at 16.98 cm and kept both rails loaded for the final 1.54 seconds. That win and loss held across all five settings. We chose the example after inspecting the first 512 flights for visible failures and stable outcomes. The results above include the other 8,191.

### What could explain the difference?

| Check | Late trim | Early trim | Scope |
|---|---:|---:|---|
| Hard weather | 5,840 | 7,927 | 8,192 new paired starts |
| Fixed environmental clock | 5,840 | 7,935 | Same 8,192 starts |
| Ordinary weather | 2,039 | 2,047 | 2,048 new starts |
| Steady push only | 822 | 1,023 | First 1,024 hard starts |
| Push reverses at 5 m | 474 | 260 | Same 1,024 starts |
| Separate 2D fluid model | 270 | 361 | 1,024 new starts |

The default game starts the changing field at each pilot’s own 5 m crossing. Fixing the release to the parent controller’s clock changed ten early verdicts and no late verdicts. The local wake still depends on each trajectory. Removing the changing wind left six records entirely unchanged because those histories were already calm and the removed packet values added nothing. These sensitivity tests reuse starts and never enter a pooled sample.

Turning off the late part of Early trim without retraining left 7,820 holds. Turning off its early part left 4,023. The original Rail local parent had 4,366. Adding the previous rail forecast check to Early trim produced 7,955. These are distinct comparisons with their own uncertainty. The extra 28 by itself does not establish an actionable forecast advantage.

On the first 512 hard starts, Early trim held 497 with nominal settings, 497 with half steps, 497 with quarter steps, 497 with low friction and 472 with stiff springs. The corresponding late counts were 378, 378, 378, 356 and 304. The 2D fluid test produced 13 new interferences for Early trim and failed the risk rule. On the reversal test the early pilot crossed the 42 cm limit 630 times.

The [comparison table](Cradle/Level/contrasts.csv) includes all 35 contrasts. The [integer bounds](Cradle/Level/exact.json) store the outward brackets. [Fixed-clock results](Cradle/Level/absolute.json) and [film measurements](Cradle/Level/story.json) are separate.
## 2. What if the wind actually turns?

**Mixed made more catches after a reversal, but it failed the interference rule.** The new test changes the push on the vehicle. Wind Check, the second film, changes what the sensor tells the pilot. Those are separate experiments.

We trained Standard and Mixed from the same Early trim checkpoint. Each could change the same twelve local weights. Standard trained in hard weather. On half the training flights for Mixed, a new push appeared when the booster crossed 5 m. The incoming steady component switched direction before the path-dependent wake was applied. The pilots shared all course parameters except for this intervention, and neither received a forecast. Each search used 72 generations of 16 candidates on 40 courses. A common mixture of 512 validation starts selected one of 13 checkpoints.

With a reversal on 4,096 fresh hard starts, Mixed made 2,136 catches against 1,279 for Standard. It gained 859 and lost two, a net **+20.92 percentage points** [18.38, 23.36]. It also introduced 220 new interferences. The simultaneous upper limit on their rate was **6.77%**. We had required at most **0.50%**. A new interference means a path overlap, an unresolved path or a forbidden loaded contact that the comparison pilot avoided. Missing handoffs have their own limit.

With normal wind on the same starts, Mixed made 4,005 catches against 3,974 for the original Early trim. The lower gain bound of −0.34 points cleared the allowed loss of half a point. The 69 new interferences failed the second condition. The upper limit was 2.54%. We kept Early trim as the baseline for the next experiment.

| Weather | Starts | Late trim | Early trim | Standard | Mixed | Snapshot | Tracking |
|---|---:|---:|---:|---:|---:|---:|---:|
| Normal hard | 4,096 | 2,929 | 3,974 | 4,018 | 4,005 | 3,980 | 3,970 |
| Reversal at 5 m | 4,096 | 1,882 | 1,027 | 1,279 | 2,136 | 1,546 | 1,446 |
| Reversal 0.2 to 1.2 s later | 2,048 | 1,296 | 1,216 | 1,354 | 1,603 | 1,229 | 1,267 |
| Turn 90° | 2,048 | 1,121 | 931 | 1,111 | 1,545 | 1,240 | 1,183 |
| Ordinary | 2,048 | 2,041 | 2,048 | 2,048 | 2,048 | 2,048 | 2,048 |
| Separate 2D fluid model | 1,024 | 244 | 315 | 357 | 406 | 263 | 321 |

Rows three through six use separate starts. In the first 256 reversal tests, Mixed held 143 with the nominal step, 143 after halving the step, 143 after quartering it, 141 on low friction and 97 on stiff rails. Standard held 92, 92, 92, 92 and 63 respectively. A successful drop is sensitive to the rail model.

### Keep updating the estimate or stop?

Snapshot and Tracking learned ten extra weights on the same mixture as Mixed. Each watches the first six completed 20 ms steps after 5 m, comparing the new motion with the preceding estimate. Snapshot holds this estimate for the rest of the flight. Tracking updates it with a gain of 1/6 at every succeeding step. The first new action uses 120 ms of measured motion.

In the immediate reversal panel Tracking gained 40 holds and lost 140 compared with Snapshot. This was −2.44 points [−4.06, −0.81]. We then swapped the update rule while keeping each pilot’s own weights. Continuing to update Snapshot’s estimate cost 140 net holds [−5.47, −1.35 points]. With Tracking’s weights, updating cost 18 net holds [−1.94, +1.06 points]. The effect depends on the learned response. The later reversal and fluid results also caution against a general recommendation to freeze a sensor estimate.

Open **Flight log → Wind reversal test** for ten pairings, each with normal or reversed wind on the same 4,096 starts. The [60 comparisons](Cradle/Gust/contrasts.csv), [independent recount](Cradle/Gust/audit.json), [causality checks](Cradle/Gust/causality.json) and [360 integer bounds](Cradle/Gust/exact.json) include all six weather panels.

### When the duck sits out a correction

We tried to keep some of the gain without introducing so many new obstructions. **Reflex** starts as Early trim. At 5 m it takes six readings, one after each 20 ms of completed motion. It subtracts the estimate at the crossing and averages the changes. After 120 ms the duck can add a response called Pulse. It does so only if the measured change is at least 0.300 in magnitude and at most 0.625 in absolute value across the rails. Both numbers are in game metres per second squared. Otherwise it stays on Early trim, with local feedback and steering adaptation still running. It never reads a forecast.

Pulse and Careful each continued training from Snapshot for 96 generations. Each updated ten weights. Careful paid an extra cost for possible interference, poor centring and sideways speed. We used 1,024 validation courses to choose between 17 checkpoints for each pilot. Both selected generation 60. We then compared the unrestricted responses from Snapshot, Pulse and Careful on 4,096 separate starts, each flown twice. We scored 5,767 possible decisions including declining on every flight. Of these, 2,607 met the development limits. We selected the rule with the largest net gain after a reversal, with tiebreakers defined before the test. The [selected rule](Cradle/Reflex/choice.json) and the pilot weights stayed fixed afterward.

**A reversal.** In 8,192 fresh starts with the steady push reversed at 5 m, Reflex added the response 3,124 times. It held 3,030 approaches against 2,023 for Early trim. It gained 1,013 and lost six. The net improvement was **+12.29 percentage points** [10.88, 13.67]. Three new interferences put the upper limit at 0.182%. This comparison met the benefit and risk requirements.

**Normal hard wind.** On the same 8,192 starts without the reversal, Reflex acted 1,819 times. It gained 13 holds, lost 24 and added two interferences. Its estimated effect was −0.134 points [−0.517, +0.250]. The lower bound needed to be above −0.500. **The two-part test failed.** The point estimate alone fits inside the allowance, but this sample did not establish that the loss was small enough.

**What did the decision cost?** Always allowing Pulse after a reversal gave 4,224 holds and 788 total interferences. Reflex gave up 1,194 net holds relative to Pulse and reduced the interference count to 20. They used the same weights. The reported three new interferences above are cases that Early trim avoided. Total interferences also count those shared by both pilots.

| Weather | Starts | Early trim | Mixed | Snapshot | Pulse | Careful | Reflex |
|---|---:|---:|---:|---:|---:|---:|---:|
| Normal hard | 8,192 | 7,973 | 7,982 | 7,970 | 7,947 | 7,969 | 7,962 |
| Reversal at 5 m | 8,192 | 2,023 | 4,237 | 3,042 | 4,224 | 2,870 | 3,030 |
| Reversal 0.2 to 1.2 s later | 2,048 | 1,208 | 1,616 | 1,211 | 1,205 | 1,210 | 1,203 |
| Turn 90° | 2,048 | 904 | 1,515 | 1,227 | 1,514 | 1,188 | 1,239 |
| Ordinary | 2,048 | 2,048 | 2,048 | 2,047 | 2,047 | 2,048 | 2,047 |
| Separate 2D fluid model | 1,024 | 347 | 405 | 276 | 241 | 314 | 359 |

Reversals after the decision cost five net holds across 2,048 trials. With a 90° turn Reflex gained 335 net holds, but even one new interference put the upper bound at 0.528%, above the limit. The fluid test added six. No comparison with Early trim added a missing handoff. In the first 256 immediate reversals Reflex held 84 times at the nominal, half and quarter steps and with low friction. It held 68 times on stiff rails. Early trim held 60 in each of the first four settings and 46 in the last.

**Film #02017.** The same two pilots fly the same course twice. Both hold in normal wind. After the reversal, Early trim engages the second rail at 1.44 seconds. Reflex engages it at 0.40 seconds and maintains both loads for the last 1.40 seconds. The limit was 0.75 seconds. Both miss on stiffer springs. We picked this [illustration](Cradle/Reflex/story.json) from seven candidates where Early trim sustained both loads for under half a second at the end after the reversal and no extra correction in normal wind. It had the longest final support for Reflex in that group.

Choose **Flight log → Test Reflex** to try six comparisons and switch the wind without changing starts. The [full comparison table](Cradle/Reflex/contrasts.csv), [independent recount](Cradle/Reflex/audit.json), [causality test](Cradle/Reflex/prefixes.json) and [integer bounds](Cradle/Reflex/exact.json) include all six panels.

### One larger test with the same duck

We saw the original result before planning this follow-up. We fixed the sample size at 65,536 fresh starts and kept the pilots, decision threshold, weather settings, scoring rules and per-tail error probability unchanged. Each start was flown six times from reset. The first test keeps its original verdict. We report the new sample separately.

| Weather | Early trim holds | Pulse holds | Reflex holds | Reflex acted | Gains over Early trim | Losses to Early trim |
|---|---:|---:|---:|---:|---:|---:|
| Normal hard | 63,671 | 63,589 | 63,626 | 14,522 | 90 | 135 |
| Reversal at 5 m | 16,457 | 33,128 | 24,184 | 24,949 | 7,773 | 46 |

**The larger test passed both requirements.** After a reversal, Reflex gained 7,727 holds on balance, or +11.79 percentage points [11.31, 12.27]. The lower bound cleared +0.50. In normal hard wind Reflex gave up 45 holds on balance, or −0.069 points [−0.183, +0.046]. The lower bound cleared −0.50. This permits a small loss in normal wind. The data leave the sign of that effect uncertain.

Compared with Early trim, Reflex introduced four new arm interferences in normal wind and 29 after a reversal. The respective upper bounds were 0.0255% and 0.0809%. Neither comparison introduced a missing handoff. Both missing-event upper bounds were below 0.0128%. All four bounds cleared the 0.50% limit. Pulse held 8,944 more than Reflex after a reversal. Pulse also produced 6,534 total interferences against 141 for Reflex. The choice to hold back sometimes cost the duck a catch.

**How often would the wind have to flip?** Consider a hypothetical mix of just these two weather settings. With a 5% share of reversals, the lower bound on the improvement is +0.391 points. At 6% it reaches +0.506, the first whole percentage that clears the +0.50 target and both risk limits. At 10% the estimated improvement is +1.117 points [0.966, 1.268]. The simulator has a slider under **Evidence → How often does the wind flip?** The mix is an assumption you choose. We have no estimate of how often such a reversal happens.

The [larger test](Cradle/Reflex/Replication/result.json) includes the comparison against Pulse. The [independent calculation](Cradle/Reflex/Replication/verification.json) brackets all 24 one-sided endpoints using integers. At 1/4,320 per tail the union bound gives at least 99.44% simultaneous coverage under the generator assumptions. Combining the two sets of bounds gives every mixture without fitting a new pilot or a new interval at each slider position. [Lean checks](Lean/mixture-check.json) cover the arithmetic and the threshold decision.


## 3. When a forecast helps

### Diagnose the old miss

The founding pilot learned to infer a changing joystick map and control a booster with a beak and pedal. Its standard stress sample left room for only one additional catch. Archived stress #00821 arrived just 3.92 cm off centre but tilted 4.1615°, over the 0.070 rad limit (about 4.0107°). On that start a locally estimated wind correction brought tilt to 1.8048° and passed the arrival test. We used these cases to pose questions. Every scored follow-up used separate weather.

We kept steering adaptation active. In the new courses the stick changes direction eight times on an absolute schedule. A local observer estimates acceleration from completed motion, an estimated steering map and the handle reading. It forms a slow steady estimate and a faster change estimate. Pilots receive no future forecast error, course ID, final crossing time or true wind as a control input. E is the explicitly privileged diagnostic exception.

| Arrival controller | What it can see | Hard arrivals / 12,288 |
|---|---|---:|
| Legacy | Original generation 58 | 7,480 |
| A | Local observer and feedback | 11,134 |
| B | Same local calculation on the comparison clock | 11,134 |
| C | Local feedback plus learned causal upstream forecast | 11,771 |
| D | Same correction using simple transport from the probes | 11,681 |
| E | Reference field from the simulator, including future samples | 12,058 |
| F | C when initial health and age permit, otherwise A | 11,597 |

The predictor fit 800 development histories. C uses a finite set of delayed probe readings and predicts seven changing-wind vectors up to 1.2 s ahead. C and D see the same delivered probe clock. E sees reference wind, while a position-dependent local wake can change the actual force. A 0.5 s timing shift reduced C to 11,268 and shuffling reduced it to 10,889. The C versus D difference was +0.73 points with a simultaneous interval of +0.05 to +1.41, leaving the preselected 0.5-point improvement threshold unresolved. Separately tuning D yielded 11,772. Useful upstream data does not imply the fitted predictor beats a tuned transport rule.

F rescued 475 and spoiled 12 relative to A. That is +3.77 points on the hard sample, with a simultaneous 95% interval of +3.04 to +4.48. F had 20 total aborts and zero recorded tower strikes in this panel. None of the aborts was new relative to A. On the independent ordinary panel, A, C and F all made 12,288 arrivals. The designated equal mixture of those two populations gave F a net +1.88 points. The equal weights are a game assumption. The result describes these populations only.

### Warning lead and timing

The [timing map](timing.csv) changes warning lead, timing error, gust phase and severity. The six effective lead settings were −100, 0, 100, 240, 500 and 1,000 ms. The requested 250 ms is rounded to a 20 ms tick. Each of the six phase and severity combinations used 4,096 matched histories across its 42 cells. The test includes 1,056,768 simulated approaches with six baseline blocks. Repeated settings on the same histories are correlated.

Of the 252 cells, 92 demonstrated greater benefit than 0.5 points, 25 demonstrated harm beyond 0.5 points, 22 lay within the equivalence range and 113 remained unresolved. The interval rule allows a result to be inconclusive. The map provides an illustration per cell and a CSV of all aggregate results.

On this machine a separate worker measured 123,682 eligible updates per C and D on 512 hard starts. No recorded update missed the 20 ms budget. Maximum observed round trips were under 1 ms for this run. It begins with the probe averages available and excludes acquisition, physics, rendering and startup. Discarding every fifth scheduled update, including the first, reduced F from 475 to the local result of 450. See the [recorded clock run](clock.json). Machine load can change new timings.

### Trusting the sensor

A separate 8,192-history calibration panel and a 24,576-history assessment set the metadata gate. Only the best initial group qualified. It requires a fresh, healthy dual-probe packet no more than 120 ms old. Its calibration radius was 3.457 in the forecast residual metric. The simultaneous lower gain calculation after charging failures outside that range was 2.4797 points. A second radius, 4.716, failed the limit. No usable evidence was available for the third group. During an admitted flight the stricter policy discards packets more than 240 ms old. This rule depends on the simulated population and error model.

In the main hard panel F enabled preview on 6,378 courses. Of those, 6,014 had error inside the calibration radius. In the two main panels together the count was 12,466 of 12,831. A fresh-looking but reversed packet can defeat this rule. A second pilot, Watch, waits 20 ticks and compares predicted change against estimated motion. It requires at least 14 matched readings with cosine agreement of at least 0.5.

| New matched test | A | C | F | Watch |
|---|---:|---:|---:|---:|
| Normal readings | 7,502 | 7,863 | 7,771 | 7,750 |
| Reversed readings | 7,502 | 6,713 | 6,884 | 7,502 |

Each row contains 8,192 starts. With reversed readings Watch rescued 625 and spoiled seven compared with F, a net 618. With normal readings it lost 21 on balance. One reversed case, #05701, slipped through the check. Inspect the exceptions in **Evidence**. These results use the arrival rule alone.

### A stricter test changed the conclusion

The original arrival score can award a catch before a physical contact test. In a common set of 2,048 hard starts, F improved that game score over A by 4.00 points. Requiring sustained two-rail support changed the difference to **−2.10 points** (52 gains and 95 losses, interval −4.97 to +0.79). The easier score overstated this particular advantage by 6.10 points. That estimate is specific to this pair of pilots and game models.

| Rail hold in 2,048 hard cases | Local A | Forecast C | F | Watch | Rail local | Rail forecast | Rail check |
|---|---:|---:|---:|---:|---:|---:|---:|
| Normal readings | 609 | 551 | 566 | 566 | 1,089 | 1,100 | 1,094 |
| Reversed readings | 609 | 473 | 500 | 609 | 1,089 | 1,078 | 1,089 |

These historical rail counts use the original handoff and drop rule. Updating the objective and planning clock added 528 net holds for Rail check over Watch. Twenty-three new forbidden contacts failed the additional risk test. Compared with Rail local under the same planning clock, Rail check gained seven and lost two. That left its advantage unresolved.

On 8,192 further hard starts the same local weights held 2,379 with the 3.50 s clock and 3,832 with 1.70 s. The retuned rail weights held 3,081 and 4,335 respectively. At a fixed 1.70 s clock the retuning added 503 net holds, +6.14 points [4.63, 7.64], without a new contact. The clock change alone also added new contacts.

**Wind Check #01962.** The video uses two separately trained rail pilots. Both held with normal readings. With the sign reversed, the check pilot rejected the input after 400 ms. The second rail started to take load after 0.3025 s for Rail check and 1.4225 s for Rail forecast. The deadline was 0.75 s. The latter also exceeded the gap limit and failed final support. All four trajectories cleared the corrected closing-arm geometry.

**Flight #03967** isolates the final acceptance decision while holding weights, observation time and other settings fixed. Across 8,192 starts the check added one normal hold and 19 net holds with the sensor reversed (27 gains, eight losses). The reversed interval crossed zero. The film demonstrates a real pair in the simulator. It cannot establish that a single check reliably improves two-rail performance.

## 4. What a hold means

The pilots drive a simulated seated Microduck with a sprung joystick and throttle pedal. The body hierarchy and inertias come from [Pollen Robotics’ model](https://github.com/pollen-robotics/microduck_rl/tree/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf). The art, vehicle game, wind fields, arm motion and scoring rules are specific to SpaceQuacks. Steering, attitude and contact use simulated units. The game has no connection to a physical vehicle.

There are three scoring stages.

1. **Arrival** checks the centreline game state. It includes a simulated tower check. A diagnostic with two proposed attachment points reduced the original 463 net F gains to 213. That result motivated the contact study.
2. **Two rails** interpolates the final approach to the instant the lower pin is 4 cm above its rail. A separate unit-mass MuJoCo body then drops onto two spring-mounted rails. Gravity and contact act for 1.8 s. The pilot, thrust and applied wind are off during this phase.
3. **Full path** also checks for an intersection while the arms close. A blocked, absent or unresolved approach cannot earn a hold. The independent drop can still be displayed to explain a miss.

| Rail test | Required value |
|---|---|
| Entry position, horizontal speed, vertical speed | Each strictly below 1.30 m, 1.80 m/s and 3.20 m/s respectively |
| Vertical separation, tilt, angular speed | Each strictly below 0.42 m, 0.070 rad and 0.13 rad/s respectively |
| Load engagement | Each rail exceeds 5% of vehicle weight by 0.75 s. First loads occur within 0.50 s of each other. |
| Final support | Both upward loads stay above 5% continuously for the last 0.50 s. |
| Additional limits | Peak normal load at most 4 times weight per rail, travel at most 1.10 m, penetration at most 0.10 m, rebound at most 1.60 m/s and swing at most 1.85 m. |
| Exclusions | No forbidden loaded contact, escape or solver warning. All misses count. |

A period of support alone can coexist with a failed entry. This is why the replay shows **Support** and the verdict separately. The rail solver runs at 400 Hz nominally. The film samples poses at 100 Hz. The camera may slow, freeze or align a pair by elapsed time since its own handoff. The telemetry is taken from the underlying flight.

### A closing-arm issue we caught

The first visualization allowed an arm to cross the hull before support began on three of the four film trajectories. We changed the motion and rendered the film again. In Full path the hinge opens by 0.35 radians and closes smoothly as lower-pin clearance decreases from 5 m to 4 cm. The approach test measures capsule-to-box separation with an adaptive interval check on linearly interpolated centre and rotation-vector states. It uses a conservative travel bound, a small numerical guard and a finite depth limit. The approach is kinematic. A pre-handoff collision disqualifies the path without simulating its impact forces.

Rechecking 155,648 recorded approaches left no unresolved intervals. In the 2,048 hard, normal-sensor trials, 12 of A’s 609 rail holds failed clearance. All 1,094 Rail check holds survived. See **#00058** for one case. Independent geometry checks covered 20,000 segment distances, 88,278 MuJoCo poses and an intersection between ticks. The maximum distance discrepancy was 7.11 × 10⁻¹⁵ in model metres. Fourteen borderline intersections were confirmed. Rendering details such as bolts and grid fins are decorative. Clearance applies to the defined collision shapes.

### Weather and solver changes

We also drove the game with a separate periodic two-dimensional Navier–Stokes calculation. Taylor–Green errors decreased by about fourfold each time the time step was halved. We checked grids of 32, 48 and 64 points per side and monitored divergence and energy. On 1,024 arrival tests with this weather, A caught 238, F 305, C 340, D 359 and E 377. In another 1,024-case integration sensitivity test, refining the vehicle update changed 44 individual F decisions. Aggregate performance can conceal such changes. The fluid field omits three-dimensional tower flow, exhaust interaction and real sensor geometry.

## 5. What the wind tunnel can establish

The [G1 study](https://wes.copernicus.org/articles/11/4005/2026/) and its public [tunnel](https://doi.org/10.5281/zenodo.18723855) and [OpenFAST](https://doi.org/10.5281/zenodo.18772302) datasets provide a separate check on how much a model can overstate the benefit of a change. These are wind turbines. Their loads do not calibrate this game.

We recomputed all 69 matched records, including the 18 with the alternate gauge pair, using complete tunnel members verified against ZIP CRCs. We checked the OpenFAST ZIP against the publisher’s MD5. The full parent wind-tunnel archive was not downloaded or hashed. The largest difference from the rounded reference costs was 0.4992 nanonewton-metres. That comparison checks rounding. It tells us nothing about instrument accuracy.

For turbine 1 we used the interval from 30 seconds inclusive to 60 seconds exclusive. We averaged both axes in 300 successive 100 ms blocks, using 250 OpenFAST or 25 tunnel samples per block. The score is the square root of the mean squared distance from the two-axis mean, with divisor 300. For the alternate gauge we rotated the simulated signal by the negative yaw angle. We used the recorded raw and corrected gauge channels separately.

**Tests 138 → 140.** OpenFAST predicted a reduction of 0.15519 N·m. The measured raw cost increased by 0.03324 N·m. The corrected cost increased by 0.03062 N·m. The raw improvement was overstated by 0.18843 N·m. See the [69 individual checks](G1/verification.csv) and [pair table](G1/contrasts.csv).

Within the defined groups, 60 IDs supply 226 unordered comparisons. Across the allowed within-group changes, the largest outward upper bounds on overstating an improvement are 0.749771633 N·m for the raw gauge comparison and 0.537877537 N·m for the corrected gauge comparison. A single archive ceiling cannot license a new operating point. In particular, a smaller group bound inferred from a subset can fail on another pair. The agreement of the wind histories matters here. Of 2,346 pairwise correlations, 1,164 exceeded 0.99.

In a separate retrospective experiment, 37 complete records fit each tower-load predictor, 14 set an error band and 18 tested it. With a 20 ms input delay and a 500 ms lead, the mean per-record error on 100 ms two-axis averages was 0.6707 N·m locally, 0.6495 with fixed transport and 0.6453 with additional past wind readings. There were 5,180 usable targets and 40 dropped targets. The [forecast table](G1/prediction.csv) reports all leads. Treat the 18 records as the test units. A [numerical repeat](g1-repeat.json) reproduced all seven archived output files. Forcing the linear algebra library to one worker changed some prediction errors by at most 5.69 × 10⁻¹⁴ N·m and left the coverage counts unchanged.

A useful numerical contrast from the linked research is the zero-failure case. If 69 genuinely independent, exchangeable opportunities had no reversals, the one-sided 97.5% upper limit on reversal probability would still be about 5.206%. With an allowance of 3/1008, the same zero-event calculation first clears the stricter bound at 1,238. A policy proven identical outside a group comprising 2.5% of arrivals would change the calculation. Even charging two units per reversal within the group, 69 independent qualifying checks with zero reversals would give 2 × 0.025 × 0.0520581 = 0.002603, or 0.2603 percentage points. These are hypothetical sampling plans. The 69 turbine records do not compare catch pilots.

## 6. Verification and limits of the claim

For matched binary outcomes we count gains and losses separately. Both-success and both-failure cases stay in the denominator. The estimate is (gains − losses) divided by paired starts. Simultaneous intervals subtract opposing one-sided Clopper–Pearson limits with a prespecified allocation of the error budget. Shared starts across contrasts do not require independence between the contrasts. The statistical interpretation for new histories assumes sampling from the specified generator. We make no population claim across physical launch vehicles or across arbitrary training seeds.

The two trim schedules were chosen after earlier experiments. A local hash manifest records the code, plan and selected weights used to score each later panel. It establishes the inputs used by the replay. It supplies neither an external timestamp nor independent peer review. Diagnostic replays and selected films cannot substitute for a fresh test.

- **Training.** The 23 Storm searches used 1,496,064 candidate flight evaluations and 190,208 checkpoint evaluations. Selecting the Reflex thresholds cost 32,768 more. A [separate reconstruction](population-check.json) checked the training, checkpoint and threshold draws against the three latest studies. It matched all 14 initial values and eight steering changes for each of the 20,480 starts in the interactive log. The original generation-58 run, practice sessions and verification reruns are separate. Some policies share the same courses. These counts measure work performed.
- **Replay.** The original wind study reproduced 2,724,096 flight evaluations over 16 stages. Separate commands repeat the rail, timing-control, trim and wind-change experiments. The raw results in the source archive keep rejected cases as well as holds. The larger follow-up stores all outcome codes, signals, choices and starting identifiers. It also stores a digest for every 64-start block of raw results.
- **Independent arithmetic.** We reconstructed entry, support, interference and paired counts from raw summaries and solved binomial CDF equations independently of the scoring code. The trim, gust and Reflex studies also check all 786 one-sided endpoints by exact integer arithmetic at adjacent multiples of 10⁻⁸. This includes boundary cases with zero events. The initial 391 contrasts, 35 trim contrasts, 60 wind-change contrasts and 36 Reflex contrasts are distinct test families. They do not form a single 95% confidence band.
- **Causality.** In 2,800 perturbations to future wind, the earlier 1,613,315 simulated frame rows matched exactly. Replacing 108,000 forecast packets left the local reaction flights unchanged. For Reflex, altering 6,720 futures left 3,917,695 preceding rows unchanged. Changing 51,840 forecast packets had no effect. Separate checks cover packet timestamps, forecast causality and equality when forecast use is declined.
- **Contact replay.** A second integration through the Python MuJoCo bindings checked 64,800 solver steps over 50 runs for the three films, including all 1,800 nominal contact poses. It shares the solver with the game. The independent checks concern state construction, measurements and scoring.
- **Lean.** [Kernel replay](Lean/proof-check.json) checked 105 theorems across 10 modules. The input checks rejected 54 altered examples. It includes conditional fallback through termination, eligibility and timestamp logic, paired counts, interval inequalities, archive bounds, support criteria, integer projections of the 8,192 trim pairs, and [23,552 Reflex decisions](Lean/reflex-check.json). The native program, numerical integration, distribution assumptions, input provenance and video encoding require other tests.
- **Browser.** The same WebAssembly flight and MuJoCo contact code runs offline. We replayed 180,224 approaches in WebAssembly, producing 132,765,587 trajectory frames. We compared the outcomes and selected measurements of every approach against native results. The largest absolute difference in those measurements was below 2.62 × 10⁻¹⁰. For each Reflex decision we also compared the full WebAssembly trajectory to the selected branch. The log rechecks selected metrics whenever a pair is opened. Browser tests cover controls, data downloads, import validation, repeat training, held-out practice pairs, 16 viewports and network isolation.
- **Films.** FFmpeg inspects fast start, H.264 video, AAC audio, dimensions, loudness, frame rate and duration, then fully decodes the files. Every social frame is compared with the corresponding pair of master frames using downsampled luminance. See [Early Trim](early-trim-decode.json), [Wind Check](wind-check-decode.json) and [Six Readings](six-readings-decode.json).

The project includes no real booster telemetry, validated aerodynamic model, hardware test or connection to a robot. It demonstrates that a simulated Microduck can learn a difficult control task and that changing the scoring rule or weather can reverse an apparent advantage.
