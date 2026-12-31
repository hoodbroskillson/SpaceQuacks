# Rendering SpaceQuacks

These scripts document the studio rendering pipeline. The public source includes the
camera and edit code, captions, and measured film records. The Play release includes
the four finished short films. The standalone WAV mixes, studio audio, full-size
masters and render caches are outside these releases. To encode a new film supply
your own audio in the paths expected by the encoder. Still frames need no mix.

## Storm Lab

The finished cuts are **Early Trim** (paired approach 142), **Wind Check** (paired approach 1962) and **Six Readings** (Reflex approach 2017). They share the original 24-second stereo mix in `film/final/storm.wav`. The nominal contact replay uses the corrected arm approach. Overlays read the recorded trajectories and the entire hard-weather outcome table. The edits change speed, align handoffs, switch cameras and pause to make the rail loads readable.

Setup Storm.cmd records the selected trajectories, including `.staging/trim-film.json`, `.staging/late-film.json` and `.staging/reflex-film.json`. Use Chrome with WebGL 2 hardware acceleration, FFmpeg and ffprobe. Run the following commands from the source root **in a working copy**. Encoding creates or replaces the output MP4s and reference file manifests in that copy. The renderer writes 1,440 frames per film. Keep several GB free.

```powershell
$env:CUT='trim'
$env:FPS='60'
node film/storm-render.mjs movie 1728 0 1440
.venv\Scripts\python.exe film/stormencode.py --trim
.venv\Scripts\python.exe tests/film_check.py --trim --record

$env:CUT='late'
node film/storm-render.mjs movie 1728 0 1440
.venv\Scripts\python.exe film/stormencode.py --late
.venv\Scripts\python.exe tests/film_check.py --record

$env:CUT='reflex'
node film/storm-render.mjs movie 1728 0 1440
.venv\Scripts\python.exe film/stormencode.py --reflex
.venv\Scripts\python.exe tests/film_check.py --reflex --record
```

A partial render accepts an inclusive start and exclusive end frame. For a preview try `node film/storm-render.mjs stills 1080 0.1 8.7 15.6 17.2 22` after choosing CUT. Use the archived media for a byte-exact file check. Drivers, antialiasing and encoders can all change a new render. Never overwrite the archived hash records to make a failed comparison pass.

The three 30 fps social files are 1080 × 1350. The 60 fps masters are 1728 × 2160. The encoder uses H.264 with 4:2:0 sampling, stereo AAC and a fast-start MP4 container. `tests/film_check.py` checks the recorded hashes and decodes both versions. The sidecar captions are in `Watch`. `research/showcase.py` embeds the cues in Play.html and checks that their last timestamp is 24 seconds. The player uses the original MP4s and cover JPEGs in the same directory tree.

## Original simulator films


The renderer samples archived 50 Hz flights and interpolates continuous values for a 60 fps edit. Discrete steering, contacts and verdicts change at simulation steps. The main short compresses time and cuts between cameras. The paired film and the flight portion of the 40-change short preserve simulation time.

The cover is a two-camera composite of the same 3D models. The star field and colors in the swarm are graphic elements. Its paths come from the first attempt of every founder. The opening grid uses 10,000 individual poses at 0.22 s. Pilot 95 is placed in the center by swapping two grid positions.

## Rebuild

Run Setup.cmd first on a new source copy. Install Chrome with hardware acceleration, plus FFmpeg and ffprobe on PATH. Allow several GB of working room for the image sequences. Run the render commands one at a time from the SpaceQuacks root. They use the same temporary stage.

```powershell
.venv\Scripts\python.exe film\record.py --grid
node film/render.mjs album
node film/render.mjs movie 1728
node film/render.mjs proof 1920
node film/render.mjs remix 1728
.venv\Scripts\python.exe film\encode.py x proof remix master
$env:HQ='1'
node film/render.mjs stills 2160 cover clean
Copy-Item -LiteralPath .staging/stills/cover.jpg -Destination Watch/Cover.jpg
Copy-Item -LiteralPath .staging/stills/clean.jpg -Destination Watch/Cover-Clean.jpg
```

Render selected frames with `node film/render.mjs stills 720 0.4 5.5 25.7 r9.3`. An r prefix selects the 40-change short. Use `proof-stills` instead of `stills` for the paired landscape film. To rerender part of the master use `node film/render.mjs movie 1728 120 240` for frames 120 through 239.

The original studio used three finished 48 kHz stereo mixes in film/final. The encoder automatically uses them if present and the raw studio WAVs are absent. The sound design source in mix.py documents the original studio edit and expects the original Sound renders. Those raw inputs are kept in the local studio. The finished mixes are sufficient for every film.

The X and 40-switch cuts are 1080 × 1350 at 30 fps. The comparison is 1920 × 1080 at 30 fps. The edit master is 1728 × 2160 at 60 fps. Each encode includes stream checks and a full decode pass.
