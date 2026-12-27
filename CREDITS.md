# What is not ours

Everything else in this repository is free under MIT or Apache-2.0.

## Inside the files

| What | Whose | Licence | Where |
|---|---|---|---|
| The IEA 15 megawatt offshore reference turbine: shape of the blades, weights, stiffness, controller, tower, generator sizes. Gaertner and others, *Definition of the IEA 15-Megawatt Offshore Reference Wind Turbine*, NREL/TP-5000-75698, 2020 | [IEAWindSystems/IEA-15-240-RWT](https://github.com/IEAWindSystems/IEA-15-240-RWT), read at commit `28ae083` | Apache-2.0, `reference/iea15/LICENSE` | seven unchanged files in `reference/iea15/`; our extract in `reference/iea15.json`; through it in every page |
| three.js 0.182 | three.js authors | MIT, `licences/MIT-three.js-and-meshoptimizer.txt` | packed into `page/index.html`, `page/plate/dist/index.html` and `page/ride/dist/index.html` |
| The simplifier of meshoptimizer 0.25 | Arseny Kapoulkine | MIT, the same file | `page/machine/simplify.js`, packed into `page/index.html` |
| Old Standard, two subsets | The Old Standard Project Authors | SIL Open Font License 1.1, `page/plate/fonts/OFL.txt` | `page/plate/`, packed into the plate and its back |
| DINish, a subset | The DINish Project Authors | SIL Open Font License 1.1, `page/teach/type/OFL.txt` | `page/teach/type/`, packed into `page/index.html` |
| Stardos Stencil, a subset. Its name is reserved for the whole font, so inside the file our subset is called Turbine Stencil | Vernon Adams | SIL Open Font License 1.1, `page/ride/font/OFL-StardosStencil.txt` | `page/ride/font/`, packed into the ride and `page/index.html` |
| Covered By Your Grace, a subset | Kimberly Geswein | SIL Open Font License 1.1, `page/ride/font/OFL-CoveredByYourGrace.txt` | `page/ride/font/`, packed into the ride |
| Measured rotor: Unsteady Aerodynamics Experiment, Phase VI. Hand and others, NREL/TP-500-29955, 2001, and the marks in figures 6.2 and 6.3 of Lindenburg, ECN-C--03-025, 2003 | NREL and ECN | figures and table values read out of public reports, no file copied | `validation/phase6/` |
| Hourly rain and wind at Nantucket, 8.9 years | airport weather station ACK | sums made from public weather reports; the reports are not here | `analysis/life/erosion/rain_nantucket.json` |

The fonts stay under their own licence, also when you take them out of a page.

## Words we quote

`knowledge/` and `frontier.jsonl` quote about 120 short passages from reports, papers, accident inquiries and interviews, in English, Danish, Swedish, German, Japanese and Chinese. The rows quote at most a sentence or two; the notebooks in `knowledge/sources/` up to a short paragraph. Each stands with its author, its page and a link. The words belong to their authors. They are here so that you can check a claim, and are not covered by our licence.

`LOOK.md` lists the photographs somebody looked at to learn how real turbines look. None of them is here.

## Programs used beside this repository

OpenFAST 3.5.3 with ROSCO 2.10.6 (Apache-2.0) and CCBlade (Apache-2.0) made the numbers we compare with; their inputs and results are in `validation/`, the programs are not. The solids were made with build123d, the dense model with manifold3d, the pictures with Blender, the finite element studies with CalculiX, NGSolve and Gmsh.

## Made at the same time

[ride-the-tip](https://github.com/tangle-discovery/ride-the-tip) and [fly-around-a-running-wind-turbine](https://github.com/tangle-discovery/fly-around-a-running-wind-turbine) start from the same reference turbine. Nothing was taken from them.
