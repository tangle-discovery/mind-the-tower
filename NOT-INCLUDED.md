# What is not in this repository

## Never made

- A turbine, or any part of one. No casting, no weld, no bolt was pulled.
- A way to lift the finished head: lugs, frame, a sum for them.
- A page that shows the dense model. `page/index.html` shows a stand-in made of boxes.
- A ply plan for the blade along its length, weld plans, wiring that somebody could follow, a control cabinet.
- A site: soil, waves and tides of a real place.

## Left out

- **The finished solids of the dense model**, 126,349 pieces. The team kept only the programs that make them, in `machine/`. They need Python with numpy, scipy and manifold3d. `python3 machine/assemble.py` builds them; nobody has run it since that night.
- **The pictures in full size.** The two finished ones were kept 900 pixels wide. The four from the workshop hall in `pictures/` are small tries, no more was made.
- The workbook of the reference turbine. `reference/README.md` says how to fetch it.
- Papers, reports, data sheets, photographs. They are linked.
- The agents' conversations, their working instructions, the list of their decisions, their diary, the reviews they wrote for each other, and the history of their own repository. A few files still say "commit" and give a number, or a time of day on 24 December; those point into that history.

## Changed

Against the team's own last files. No size, no sum and no result was touched, and nothing under `cad/`, `drawings/` and `tolerances/` but the comments and notes named below.

- New: `README.md`, `SIZES.csv`, `STEP-FILES.csv`, `CREDITS.md`, this file, `reference/README.md`, `page/machine/API.md` (cut out of a longer working note), `pictures/`.
- Two pages under `page/`, the plate and its back, have the bytes the team saved. `page/back/dist/index.html` therefore names files under `making/`, which are not here.
- The other two, `page/index.html` and `page/ride/dist/index.html`, carry the same programs, but one lettering in them has another name inside (see `CREDITS.md`), and `page/index.html` is packed as gzip instead of raw deflate. To match, `page/build.mjs`, `page/src/index.html`, `page/machine/decode.js` and `page/machine/pack.py` were changed.
- Notes on top of three documents say that they are out of date or were corrected later: `cad/support/NOTES.md`, `page/SCENES.md`, `analysis/nacelle/bedplate_mass.md` (and `bedplate/table.py`, which writes it).
- The programs that found the faults moved from `making/faults/scripts/` to `faults/scripts/`. Where files name them, the path was changed: `faults.md`, `validation/hunting/three_models.md`, `tolerances/rotor/stacks.py`, `analysis/nacelle/joints.py`, `analysis/nacelle/bedplate/elbow.py`, `page/assets-src/record.json`, `page/teach/notes/services.json` and the programs themselves.
- Where a file named a working note that is not here, it now says so: `model/API.md`, `validation/openfast/hunting.md`, `analysis/life/main_bearing.json`, `analysis/frontier/touch.py` and its result, `frontier.jsonl`, `page/back/src/back.js`, `page/assets-src/record.json`, `analysis/support/flange.py`.
- `tools/pagedata.py` stops early and keeps the stored figures for the back of the plate, because some of them were read from those notes. `tools/check.py` no longer looks for the list of decisions. `rebuild.sh` uses the stored figures of the reference turbine when its workbook is missing.
- Out came a few folder names and the processor of the computer it was made on, the mail addresses in the licence texts of the fonts (the names stayed), and remarks about who handed out which work. They stood in comments and notes of about 25 files. Commands that named a folder of that computer were changed to ones that work here: `cad/rotor/NOTES.md`, `machine/look/shoot.py`, `analysis/nacelle/bedplate/sweep.sh`. No sum changed with it.
- `page/teach/notes/vessel.json` says "a service ship" where the source names it. The link leads there.
