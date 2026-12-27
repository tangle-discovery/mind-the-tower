# The back of the plate

Open `dist/index.html`. Build: `python3 tools/pagedata.py && node page/back/build.mjs` from the top of the repository. `python page/back/shot.py OUTDIR phone|large [turn]` makes the pictures again (needs playwright and a Chromium).
The app uses the default export of `src/back.js`: `createBack(root, data, api)`. `data` is `page/assets-src/record.json`. `api.snap()`, when given, draws the front once more so that its picture can be copied onto the back.

## What it is

The emulsion side of the same black glass, scratched in white. Pull the yellow thumb spot across and the plate turns; the exposure shows through from behind, mirrored, and moves up with the sheet. Black, silver and white come from `page/plate/src/tone.js`. Red is for what missed or is struck. Yellow is for the one thing the hand holds.

## Where each figure comes from

`tools/pagedata.py` reads the repository's files and writes `record.json`: value, unit, file, source with its page, and one of four kinds. The line under a number says which: double, printed by others; single, computed; with end ticks, measured; dotted, assumed. A touch opens the file and the page. A file that is not there leaves its place empty and is named when the script runs.

Sentences are written by hand in `src/sheet.js`. Heavier is not the same as too light: that word waits for a person who has read the strength runs, and no file can switch it on.

The bedplate carries a range, 250 to 500 MPa, read from row F35 of `faults.md`: our first model left out a flange that the report lists, so 428 MPa stands under "Struck out". The strength factors of that model and the drawing of its oval mouth are off the sheet; the drawing comes back by itself once `analysis/nacelle/bedplate_mass.md` is redone with the flange. The hub has its own sentence, `HUB`, and stays open until its file is there.

The section on the hunting controller is there only while its three runs stand at 300 s with the verdicts the sentence speaks of. If one of them changes, the section leaves the sheet and the script says why.

## Where the drawing departs from plain scale

- Power, thrust and pitch: the differences from the published table are drawn five times too large, and so is the promised band. The figure says so, and a touch takes it away.
- Against OpenFAST with twisting blades: per cent, cut at 12. What is further off leaves as a red arrow with its wind speed. Red means more than five per cent off, a limit chosen here.
- The gap: tower and tip share one scale of metres in both drawings.
- Old numbers stay on the glass, struck, beside the new one.

## What was looked at

No picture was copied into the repository.

| Looked at | Link | Taken from it |
|---|---|---|
| National Archives, *Cracking the Code of Glass Negatives* | https://unwritten-record.blogs.archives.gov/2021/07/27/visual-cues-and-clues-cracking-the-code-of-glass-negatives | Captions and struck numbers in the clear margin, a name written in reverse, scratches in the emulsion |
| Harvard's plates, marked in India ink on the glass side | https://arxiv.org/abs/astro-ph/0610351 | Read about only: working marks stay on the plate |

The silver sheen at the edges and the round thumb spot of lantern slides are drawn from general knowledge. No source for either was found.

## Known weak points

- Tried in Chromium with a phone's size and real touch events, not on a phone in a hand.
- Long: about thirty phone screens. The first three carry the whole: the promise and how it fell, twelve numbers, where we miss. A touch on a line goes to its place, the arrow at the foot goes back up.
- The colours were run through a palette check in an earlier version only. Every line is named where it stands, so none is told apart by colour alone.
