# SpaceQuacks credits and licenses

The [MIT License](LICENSE) covers the original SpaceQuacks software and its accompanying documentation. Upstream components keep their own terms. The [credits directory](Notices/README.md) contains the license texts distributed with this project.

SpaceQuacks is an independent simulation with no affiliation with SpaceX or Pollen Robotics. The credits below acknowledge the creators of the software and data without implying endorsement.

## Microduck

Copyright 2026 Pollen Robotics. The robot description comes from [pollen-robotics/microduck_rl at revision 5cb94acc](https://github.com/pollen-robotics/microduck_rl/tree/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf). Pollen licenses the MJCF XML under [Apache 2.0](Notices/Pollen-LICENSE.txt).

The source tree stores the original XML in `sim/robot/robot_groundcontact.xml`. The build script `sim/rig.py` adapts the body hierarchy and inertias for a seated pilot. It fixes the pose, removes the free body, mesh references and contact geometry, limits the moving joints, and adds gravity compensation, simulated motors, a sprung stick, a pedal and the beak and foot attachments. The generated cockpit and joint coordinates incorporate these changes by the SpaceQuacks contributors.

Pollen's [separate license for STL assets](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/LICENSE-MODELS.md) covers its original meshes. They are absent from this distribution. The file names in the upstream XML are references only. SpaceQuacks draws its own pilot, booster, cockpit and tower.

## Runtime software and typefaces

| Component | Use | License files |
| --- | --- | --- |
| [MuJoCo 3.10.0](https://github.com/google-deepmind/mujoco), Google DeepMind | Physics and browser WebAssembly bindings | [Apache 2.0](Notices/MuJoCo-LICENSE.txt) and [MuJoCo third-party notices](Notices/MuJoCo-third-party.md) |
| [Three.js r180](https://github.com/mrdoob/three.js/tree/r180), copyright 2010–2025 three.js authors | Browser rendering and geometry utilities | [MIT](Notices/Three-LICENSE.txt) |
| [Barlow](https://fontsource.org/fonts/barlow) and [Barlow Condensed](https://fontsource.org/fonts/barlow-condensed), Fontsource 5.2.6 | Latin web fonts | SIL Open Font License 1.1 for [Barlow](Notices/Barlow-LICENSE.txt) and [Barlow Condensed](Notices/Barlow-Condensed-LICENSE.txt) |
| [IBM Plex Mono](https://fontsource.org/fonts/ibm-plex-mono), Fontsource 5.2.7, copyright 2017 IBM Corp. | Latin web font | [SIL Open Font License 1.1](Notices/Plex-Mono-LICENSE.txt) |

The offline browser builds embed software and fonts. Keep their notices with redistributed builds. The source tree lists separately installed developer tools and libraries in `package-lock.json`, `requirements.txt` and `lean-toolchain`. These include esbuild, Playwright Core, NumPy, SciPy, h5py, Zig and Lean. Film production also uses FFmpeg. Each tool has its own license.

## Wind tunnel and OpenFAST data

The optional G1 study compares wind turbine measurements and simulation outputs from the following datasets. Both sets of data carry the [Creative Commons Attribution 4.0 International license](https://creativecommons.org/licenses/by/4.0/).

- F. Campagnolo, H. D. Aktan, D. Bortolin, S. Tamaro, F. V. Mühle and C. L. Bottasso (2026), [Wind Tunnel Benchmark Dataset for Wind Farm Control Strategies on a Three-Turbine Farm](https://doi.org/10.5281/zenodo.18723855), Zenodo.
- F. Campagnolo, H. D. Aktan and C. L. Bottasso (2026), [OpenFAST G1 Model and Validation Simulations for the Wind Tunnel Benchmark Dataset for Wind Farm Control Strategies](https://doi.org/10.5281/zenodo.18772302), Zenodo. The [dataset license](https://zenodo.org/records/18772302/files/LICENSE.txt?download=1) distinguishes simulation outputs from the model software.

SpaceQuacks matched 69 tests by ID, averaged the signals over time windows, calculated and rounded load metrics, compared the measurements with model predictions, and evaluated forecasts. The repository and reports include derived tables and summaries. Raw measurement files, raw OpenFAST outputs, turbine models and third-party executables from those datasets are excluded. The [research article](https://doi.org/10.5194/wes-11-4005-2026) describes the experiment.

## Films and sound

The project screenshots and replay films show the simulated game. The original short films use a score, mechanical effects and a duck call made with Sound. The browser simulator synthesizes its own effects locally. The MIT software grant does not extend to separately distributed movie or audio files.
