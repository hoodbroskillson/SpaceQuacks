# SpaceQuacks

A virtual Microduck steers a falling booster into two tower arms. Its beak moves the joystick. Its right foot works the throttle. Can it still make the catch if you reverse the wind five metres above the rails?

[**Download the offline game**](https://github.com/hoodbroskillson/SpaceQuacks/releases/download/v1.0.0/SpaceQuacks-Play-v1.zip) · [Flight guide](docs/public/FLY.md) · [Study and results](Evidence/Storm/REPORT.md) · [Build from source](#build-from-source)

![Three frames from Six Readings showing the duck gripping the stick, the booster descending beside the tower and a pin settling onto a rail](docs/public/six-readings.jpg)

## Fly it

Extract the entire Play ZIP. Open the HTML files in Chrome or Edge with WebGL 2 and hardware acceleration enabled. The simulators run offline.

| Start here | Try this |
| --- | --- |
| `Storm.html` | Choose **Flight log → Test Reflex → Film #02017**. Press **A** for final approach and watch the second rail. |
| `SpaceQuacks.html` | Press **X** to reverse the steering in midair, or choose **New flight → Fly it myself**. |
| `Play.html` | Watch the three short films and jump into their replays. |
| `Flight-school/index.html` | Step through the six readings, inspect the stick and change the stiffness of the rails. |
| `Rail-check/Rails.html` | Watch *Five Settings* and compare the same approach under five contact models. |

![Storm Lab showing two pilots on the same wind reversal, with the Reflex pilot and the two pin heights at right](docs/public/flight-deck.jpg)

## How the duck learned

**The first 40,000 training flights all failed.** Each of 10,000 randomly initialized controllers flew four courses. A near miss still scored better than a tumble. An [evolutionary search](sim/evolve.py) used those scores to find better combinations of 26 weights. The first training catches came in generation 4. The [generation 58 pilot](Pilots/Champion-058.json) earned the best validation score during a [212,032-flight training run](Evidence/Training.csv).

The pilot reads simulated instruments 50 times a second. MuJoCo advances the neck, head and ankle motors in four 5 ms steps between decisions. The [booster game](sim/core.cpp) responds to measured stick and pedal motion. Disconnect both mechanical links and the original champion goes from 2,048 successful arrivals to zero on the [single-switch test](Evidence/report.json).

Storm Lab asks a harder question. Can the booster clear the closing arms, reach both rails in time and stay supported? The **Reflex** pilot gets six completed motion readings over 120 ms to decide whether to add an extra steering correction.

## Does the extra move help?

The film shows a [selected win](Evidence/Storm/Cradle/Reflex/story.json). The first 8,192-pair test missed its combined target because the normal-wind result was too uncertain. We kept the pilot fixed and ran a [separate follow-up](Evidence/Storm/Cradle/Reflex/Replication/result.json) on 65,536 new starts per weather setting.

| Standard rails | Early trim holds | Reflex holds | Net change |
| --- | ---: | ---: | ---: |
| Normal hard wind | 63,671 | 63,626 | −0.069 percentage points |
| Steady push reverses at 5 m | 16,457 | 24,184 | +11.79 percentage points |

The follow-up met its [predefined criteria](research/replication-plan.json). Reflex still missed about 63% of the reversals. The more aggressive pilot, Pulse, held 33,128 after a reversal, but it also recorded 6,534 interference cases against 141 for Reflex. Interference includes getting in the way of the closing arms or loading a forbidden contact.

We programmed the wind flip in the film. A **separate** [2D Navier–Stokes test](research/fluid.py) supplied gusts to the trained pilots. Reflex held 359 of 1,024 approaches and Early trim held 347. [The difference was inconclusive](Evidence/Storm/Cradle/Reflex/contrasts.csv).

## Build from source

On Windows, use PowerShell in the repository root. The recorded build used uv, Python 3.12, Node.js 22 with npm and an LLVM-MinGW C++20 compiler available as `g++`. The first build needs network access to install the [Python dependencies](requirements.txt) and [JavaScript dependencies](package-lock.json).

To build the original game from a checkout, run `.\Setup.cmd` and open `SpaceQuacks.html`.

For Storm Lab, place the [data archive](https://github.com/hoodbroskillson/SpaceQuacks/releases/download/v1.0.0/SpaceQuacks-Data-v1.zip) in the repository root and leave it zipped. These commands restore the study records, build both simulators and run the standard checks.

```powershell
uv run --no-project --python 3.12 tools/restore.py SpaceQuacks-Data-v1.zip
& '.\Setup Storm.cmd'
& '.\Recheck Storm.cmd'
```

Open `Storm.html` after the build. See the [data and verification guide](docs/DATA.md) for the optional checks.

[Flight controls and experiments](docs/public/FLY.md) · [Browser code](web/) · [Physics](sim/) · [Studies](research/) · [Tests](tests/)

## Scope and license

SpaceQuacks is an independent game with a fictional booster, clean telemetry and a seated robot model. It has never controlled a physical Microduck or a real launch vehicle. Neither SpaceX nor Pollen Robotics is affiliated with or endorses this project.

The original software and documentation use the [MIT license](LICENSE). The separately distributed films and audio sit outside that grant. See [third-party notices](THIRD_PARTY_NOTICES.md) for the Pollen Robotics robot description, dependencies, fonts, data and media credits.
