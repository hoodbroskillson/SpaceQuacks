# Fly a Microduck

[Back to SpaceQuacks](../../README.md) · [Download the game](https://github.com/hoodbroskillson/SpaceQuacks/releases/download/v1.0.0/SpaceQuacks-Play-v1.zip) · [Build and verify](../DATA.md)

Extract the Play archive before opening a page. Use Chrome or Edge with WebGL 2 and hardware acceleration. The game runs locally. Keep the extracted folders together so the movie files and replays stay connected.

## Change just the wind

1. Open `Storm.html` and choose **Flight log → Test Reflex → Film #02017**. If you already see **Film #02017**, click it directly.
2. Press **A** to jump to the approach. Use **K** to pause. Hold **Shift** and tap **←** or **→** to move one 20 ms control step. **Pilot cam** cycles through the cockpit views.
3. Watch the pin heights as the booster descends. **Early trim** and **Reflex** start on the same course. The steady push flips at 5 m. Both pilots keep steering. Reflex can add a maneuver called Pulse.
4. Select **Back to flight log → Normal → Fly this pair**. On the same start, the pilots now take the same path. Both hold.

![Storm Lab flight log with start 02017 highlighted. Reflex holds while Early trim misses because the two pins arrive unevenly.](flight-log.jpg)

Each square represents a paired start. Choose **Back to flight log → Wind reversal**, then **Early trim only** in the legend to find the six reversals where the other duck won. **Save flight log** exports the comparison. Record the weather and pilot names along with the number because each experiment has its own numbering.

### Three clocks in one replay

| Clock | What to look for |
| --- | --- |
| Flight time | The first reading below 5 m comes at 11.92 s in this example. The pilot gets six completed 20 ms steps before it can choose Pulse. At 12.04 s the decision is ready. |
| Rail time | The rail test starts at 4 cm clearance under the lower pin. Both rails have 0.75 s to take load. The second rail loads after 1.44 s for Early trim and 0.40 s for Reflex. |
| Film time | The 24-second edit in `Play.html` slows down the readings and lines up the two handoffs. Use the flight log for measurements. |

Reflex estimates the new push from changes in motion. It compares the average of six changes against [two limits](../../research/reflex.hpp). The total change must be large enough to matter and the component across the rails must be small enough to allow the move. The pilot has no access to the future wind.

Open `Flight-school/index.html` and choose **Six readings → Rail model → Double stiffness**. Both pilots miss on this start. In `Rail-check/Rails.html`, *Five Settings* shows a different handpicked start, **#07423**, where Reflex alone holds under all five settings. Each replay answers what happened on one course. The [study](../../Evidence/Storm/REPORT.md) counts the misses too.

## Go back to the rookies

Open `SpaceQuacks.html` and choose **Training → Explore 3D**. Drag to orbit the first flights, scroll to zoom and pick a dot. **Fly pilot** replays a rookie. **Fly champion** puts the selected controller from generation 58 on that same course.

![First flights of 10,000 untrained controllers. A selected rookie path in yellow and the champion path in green stand out from the other trajectories.](first-flights.jpg)

The original game grades the approach as the booster crosses a height threshold. Storm Lab can also check that the body clears the arms and both rails support it. A high arrival score alone tells you little about the bounce afterward.

| Action | Original simulator | Storm Lab |
| --- | --- | --- |
| Pause or resume | **Space** | **K** |
| Replay | **R** | **R** |
| Change the challenge | **X** reverses the current mapping | Choose a different pairing in **Flight log** |
| Inspect the cockpit | **C** | **Pilot cam** |
| Sound or fullscreen | **M** or **F** | **M** or **F** |

For manual flight, choose **New flight → Fly it myself → Start flight** in the original simulator. Move the head with **W A S D**. Change throttle with **↑** and **↓**. The first input starts the clock.

## Train a pilot locally

**Original simulator.** Go to **Training → Train pilots**. Choose **Quick** for 384 founders and 24 generations or **Full** for 10,000 founders and 161 generations. Pick a seed and select **Start training**. Save the pilot before closing the tab. **Results → Run a fresh test** compares the pilot with and without its steering memory.

**Storm Lab.** Go to **Training → Train my pilot**. Pick **Early trim**, **Two rails** or **Wind preview**, set the seed and select **Start training**. The practice class flies 256 training approaches, then compares the trained pilot and a reference pilot on 24 new starts. Choose **Save pilot file** to keep the result.

These practice runs use their own evaluation sets. A browser seed and a native trainer seed can produce different classes because the trainers draw candidates and validate them differently.

## Read the counts

The original [Reflex test](../../Evidence/Storm/Cradle/Reflex/contrasts.csv) gained 1,013 catches and lost six on 8,192 wind reversals. The net change was (1,013 − 6) / 8,192, or **+12.29 percentage points**. The normal-wind comparison failed to rule out a loss larger than the allowed half point. The [larger follow-up](../../Evidence/Storm/Cradle/Reflex/Replication/result.json) used new starts and kept the same rule. The files use `Level` for Early trim.

To check the follow-up arithmetic directly, run this in Python from the source root. It only reads the small summary file in Git.

```python
import json
from pathlib import Path

report = Path("Evidence/Storm/Cradle/Reflex/Replication/result.json")
groups = json.loads(report.read_bytes())["groups"]
for weather, result in groups.items():
    pilots = result["pilots"]
    pair = result["pairs"]["Reflex-Level"]
    gain = pair["gain"] - pair["loss"]
    assert gain == pilots["Reflex"]["held"] - pilots["Level"]["held"]
    print(weather, gain, f"{100 * gain / pair['n']:+.3f} percentage points")
```

Expected output

```text
normal -45 -0.069 percentage points
reversal 7727 +11.790 percentage points
```

To check the individual records or rerun the physics, use the [data archive and verification commands](../DATA.md). In the offline game, **Evidence → Verification → Check replay files** compares the embedded flight data with the recorded digests.
