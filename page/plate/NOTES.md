# The plate: one exposure of one whole turn

Open `dist/index.html`. Build: `npm ci && node build.mjs` in this folder (reads `build/derived.json`, `reference/iea15.json`, `model/`, `analysis/life/`, the packed CAD in `page/assets/` made by `page/pack/pack.mjs`, and `page/assets-src/knowledge.json`; nothing is copied by hand). `sh still.sh OUTDIR` makes the stills again.
The app uses the default export of `src/scene.js` (contract in `page/SCENES.md`). `record()` must be called every frame, also when the plate is not on stage: it keeps the last turn.

## What was looked at, and what each gave

No picture was copied into the repository.

| Looked at | Link | Taken from it |
|---|---|---|
| Harold Edgerton, *Golf Swing (Multiflash)*, 1938 | https://www.artic.edu/artworks/146007/golf-swing-multiflash | Black ground, one shaft per flash, fixed interval, uneven light from flash to flash. The shaft bends, and that is the picture. Museum records give 100 flashes a second for half a second: https://www.mkg-hamburg.de/en/sammlung/objekt/golf-drive-by-densmore-shute-dem-portfolio-seeing-the-unseen/P1979.3647.7/mkg |
| Etienne-Jules Marey, *Man Bicycling* | https://www.artic.edu/artworks/212158 | Warm black of the glass plate, figures that overlap without hiding each other |
| Marey, smoke threads round an obstacle, 1899 to 1901 | https://numerabilis.u-paris.fr/expositions/marey/?do=fic&p=381 and the machine at https://www.cinematheque.fr/fr/catalogues/appareils/collection/machine-a-fumee-soufflerie-aerodynamiqueap-18-3274.html | The wind drawn by a comb of fine smoke threads that start parallel and are wrung behind the body |
| Hong and others, *Natural snowfall reveals large-scale flow structures in the wake of a 2.5-MW wind turbine*, Nature Communications 5, 4216, 2014 | https://www.nature.com/articles/ncomms5216 | Tip vortices behind a real rotor cross a vertical sheet as a row of separate round holes at tip height |
| Offshore work by Lee Ramsden | https://leeramsden.com/blog | Read about, not studied closely: scale of yellow foundation against grey |

Not found yet: a real long exposure of an offshore rotor in a storm at night, and a photograph of a blade just after it struck its tower. The storm and the strike are therefore reasoned, not observed.

## What is computed and what is chosen

- Computed: every blade shape (111 per turn, one every 3.24 degrees, from `sim.s.blade`), pitch, tower sway, gap (`sim.s.blade[b].tip` at its nearest step of each pass: blade point, wall point and distance together; the number is `sim.s.clearance`), wind along each thread (`sim.wind`), rain (same wind, falling at 9 m/s), averaged sea (each wave keeps sinc(w T / 2) of its height over T = 8 s, exact for the model's own waves), metal along each ray through the designers' CAD.
- Computed here, simplified: slices of the tip vortices (circulation = largest normal load over density and speed, a 1.6 m core that grows; assumed), light between flashes (blade width over the area it swept).
- Chosen: the eye stands 52 m downwind of the rotor plane, because exactly in the plane the bell is a sliver. The film stays parallel to the shaft, so distances in the plane of the tower are true to scale. Skins of cover and spinner stop the ray nine times more than they would, boxes that CAD draws solid stop it less. Sky, foam and mist are drawn, not computed. Gust threads fade where the model's one-dimensional gust would crowd them.
- Fragments after a break: thrown with the speed the blade had, then gravity and drag. The number of splinters is drawn.

## The way in

A finger on a place lights the machine through its skin. Touch again and the ray gets harder and its slab gets thinner until only the metal in a slice round the shaft plane is left: a radiograph becomes a tomogram, by clamping depth, exactly.

The CAD is the one the whole page shares (`ctx.assets(name)`, a parsed scene nobody changes). `src/cad.js` welds the corners and makes the bodies in slices of a few milliseconds. Each body measures depth from its own middle: that cancels in the sum, keeps a half precision film exact enough for a ring of 200 magnets, and lets a body outside the slice add exactly nothing. A ray that meets an open seam is found by counting faces in and out, and its neighbours are believed instead.
In the air gap the light flashes once per magnet, so the rotor stands still. The 10 mm is measured from the drawing: flat of a magnet's cover to the end of a tooth.

## Dials

- Wind: pull the smoke, 3 to 50 m/s. The weather may change by a quarter of a metre a second, each second, or the machine trips; the plate runs time six times faster while it does.
- Size: pull the tip of the top blade, 20 to 340 m. `scaled()` in `model/scaled.js` makes the machine and `createSim` runs it, so the plate has no rule of its own; our bearing rows stay where our drawing has them. Below 100 m it stands on land, and the plate draws a field and no foundation. The last size stays as a cold ghost. If the model breaks or does not turn at once, the plate says so and does not draw it. Small sizes say what is wrong with them: Reynolds number (1.225 kg/m3, 1.81e-5 Pa s, chord and speed at three quarters of the blade), extra drag (`section_drag`), height of the mast over the width of its foot, and what is nearest to its limit over the last turn.
- Coast: mean wind and Weibull k, pulled or typed. Energy from `analysis/life/energy`, before losses. Paint: years to first damage at the tip for a polyurethane topcoat in Nantucket's measured rain, `analysis/life/erosion`.

- Tower: touch it and it writes six swings beside itself, one for each step of `cad/support/story.json`, as long as they last. The line under them is one turn of the rotor, 8 s. The published walls with our real weight on top and the sand washed away swing in 8.3 s and cross it. All six are computed by hand sums, not measured.

## When it breaks

The plate stops exposing at that step, so the last turn stays. Speed, bend, strain, thrust and moment are read from the model at that instant. The limits are the ones in `build/derived.json`: published laminate strengths, yield of the tower steel, and an assumed overspeed limit.

Tones: `src/tone.js`, shared with the ride, the inside and the record. The plate's shader reads its functions from there.

Type: Old Standard TT, SIL Open Font License (`fonts/OFL.txt`), two subsets of about 16 kB, made with
`pyftsubset fonts/OldStandard-Italic.ttf --unicodes="U+20-7E,U+B0,U+B7,U+D7,U+C4,U+D6,U+DC,U+DF,U+E0-FF,U+2013,U+2018,U+2019,U+201C,U+201D,U+2026,U+2212" --layout-features=kern,liga,lnum,tnum --flavor=woff2`.

## The endings (24 December, 05:07)

What broke, where, how fast and how long the blade still is come from the model (`s.broken`, `brokenAt`, `tower.yielded`). The dent, the fold and the fall are drawn, not computed (`src/wreck.js`, shared with the ride), and the plate says so when the reason is touched open. The hand is `page/src/hand.js`. Whoever holds the blades below 25 m/s meets one gust of 10 m/s, announced on the plate.

Seen in pictures: strike, tower, overspeed, the held plate. Not yet seen: the ending where a blade breaks by itself, the page with the reason, the two new lines at the sand, the hints after a first try, the whole path by touch.
