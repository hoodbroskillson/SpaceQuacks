# Credits

SpaceQuacks is an independent game and simulation. The imagery is a custom model of a fictional booster, tower and seated robot pilot. The project has no affiliation with or endorsement from SpaceX or Pollen Robotics.

- [Pollen Robotics microduck_rl](https://github.com/pollen-robotics/microduck_rl/tree/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf), copyright 2026 Pollen Robotics. The upstream MJCF is in sim/robot in the source archive. The generated cockpit.xml uses the body hierarchy and inertias, fixes the pose to a seat, removes the mesh and contact assets, limits active joints, adds gravity compensation, and adds the sprung controls, attachments and simulated motors. See [the Apache 2.0 license](Pollen-LICENSE.txt). No upstream STL meshes are included.
- [MuJoCo](https://github.com/google-deepmind/mujoco), version 3.10.0, Google DeepMind. See [the license](MuJoCo-LICENSE.txt) and [third-party notices](MuJoCo-third-party.md).
- [Three.js](https://github.com/mrdoob/three.js), version 0.180.0, copyright 2010–2025 three.js authors. See [the MIT license](Three-LICENSE.txt).
- Barlow, Barlow Condensed and IBM Plex Mono, supplied through Fontsource. See [Barlow](Barlow-LICENSE.txt), [Barlow Condensed](Barlow-Condensed-LICENSE.txt) and [IBM Plex Mono](Plex-Mono-LICENSE.txt) for the SIL Open Font License texts.

The accompanying film edits use an original instrumental score, mechanical effects and duck call made with Sound. The interactive simulator synthesizes its own effects locally.

## Wind tunnel sources in Storm Lab

The G1 results are calculations on wind turbine records. SpaceQuacks pairs the physical and simulated tests by ID, computes new load metrics, rounds the results and evaluates a separate prediction experiment. Raw tunnel records, model archives and third-party executable code from these archives are excluded.

- F. Campagnolo, H. D. Aktan, D. Bortolin, S. Tamaro, F. V. Mühle and C. L. Bottasso (2026). [Wind Tunnel Benchmark Dataset for Wind Farm Control Strategies on a Three-Turbine Farm](https://doi.org/10.5281/zenodo.18723855).
- F. Campagnolo, H. D. Aktan and C. L. Bottasso (2026). [G1 OpenFAST model and validation runs](https://doi.org/10.5281/zenodo.18772302). The data carry a [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license.
- The [Wind Energy Science article and data availability statement](https://wes.copernicus.org/articles/11/4005/2026/) describe the experiment and link the source records.

The archive checks treat the supplied reference table as a numerical claim and compare it against the original measurements. The publisher and the creators have no involvement in SpaceQuacks.
