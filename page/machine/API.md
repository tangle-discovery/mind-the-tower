# The dense machine in a browser: what can be asked of it

`page/machine/machine.js` draws the solids of `machine/parts` from one packed file. It works and was tried part by part, but the whole machine was never packed small enough for one page (below, Budgets): `page/index.html` therefore shows a stand-in body of boxes.

## The engine's contract (three.js, metres, z up, origin on the tower axis at still water: layout.py's WORLD divided by 1000)

```js
import { createMachine } from '../machine/machine.js';
const m = await createMachine({ renderer, pack, low });   // pack: bytes from page/machine/pack.py
m.root                       // THREE.Object3D, add it to your scene; m.root.children move by themselves
m.parts                      // [{ id, sub, name, group, mat, count, why, how, mass, box, step }]  one entry a kind of part
m.move({ azimuth, pitch: [a, b, c], yaw, bend, liftHeight })     // from the sim, radians and metres
m.update(camera, dt)         // level of detail, small things left out, a budget of triangles kept
m.pick(x, y, camera)         // { part, instance, point, normal, frame } or null; bolts can be hit
m.cut(plane | null, { keep: ['bolts', ...] })                    // sawn, with faces closed in the part's own material
m.open(t)                    // 0 whole .. 1 all apart, along build order; m.steps = [{ t0, t1, name, parts, tonnes, way: [x, y, z] }]
m.clear(point, camera)       // opens what stands between the eye and the point (cover, floor), closes it again after
m.light(ids | (part) => 0..1, strength)                         // makes parts answer; the others step back
m.at(id, instance)           // Matrix4 now, moving frames counted, to hang words and arrows on
m.path(name)                 // 'force' | 'heat' | 'current' | 'fluid': points through real parts, metres, each with the part it runs in
```

Budgets: `page/index.html` is one file under 7 MB and asks the network for nothing. Of that, geometry about 4.3 MB packed, three.js and code 0.5, the first picture 0.25, model tables and air 0.8, sound made in the browser. About 3,300 kinds of part and 100,000 instances, 8 million unique triangles before thinning: thin to about 1.7 million by the error you would see, never by a flat ratio, and keep silhouettes. On an ordinary phone at most 0.8 million triangles and 150 draw calls a picture, first live picture within 3 seconds; a desk computer may take 4 million.

Every size comes from `machine/layout.py` through the npz files, so `./another.sh rotor_diameter_m=120` gives another machine in the page too.

## Notes on parts (`page/teach/notes/<subsystem>.json`)

```json
{"match": "pitch_bearing_outer_ring|pitch_ball", "head": "It hardly ever turns, and that is what kills it", "lines": ["one or two short lines, everyday words, the surprise first"], "more": "what they saw, how they found out, what is done now", "kind": "craft|settled|disputed|lost|open|calculated|assumed", "sound": "optional name of a computed sound", "source": {"who": "", "title": "", "year": 0, "page": "", "words": "at most 25 words quoted", "url": ""}, "frontier": "id of the row in frontier.jsonl, if there is one"}
```

`match` is a pattern on part names (check it against `build/machine/report.json`, `names`). A part without a note answers with the builder's `why` and `how`.
