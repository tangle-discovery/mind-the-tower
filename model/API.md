# The running machine: what the page and the checks can ask of it

Plain ES modules, no dependencies, same file in the browser and in node. World frame origin on the tower axis at still water: metres, x downwind, z up, y left looking downwind, origin on the tower axis at mean sea level.

```js
import { createSim } from './sim.js';
const sim = createSim(machine /* build/derived.json */, { site: { V: 14, TI: 0.14, shear: 0.11, Hs: 3, Tp: 9, seed: 1, yawErrorDeg: 0 }, dt: 0.02 });
sim.advance(1 / 60);            // runs whole fixed steps, keeps the remainder
sim.set({ V: 28, TI: 0.16 });   // the weather changes over a few seconds, never jumps
sim.gust({ type: 'EOG', amplitude: 12, duration: 10.5 }); // arrives from upwind, so you can see it coming
sim.hand({ pitchRate: +2 });    // the visitor holds the pitch: deg/s, limited by the real drives; + feathers, - bites
sim.hand(null);                 // the controller takes it back
sim.feather(); sim.start(); sim.gridLoss();
```

A page that must move at once: `createSim(machine, { site, turbulence: 'later' })` takes about 0.1 s cold, then call `sim.growTurbulence(4)` once per picture (4 = milliseconds to spend). It returns true when the wind box is ready, after some 40 pictures; the turbulence then fades in over 5 s. `sim.makeTurbulence()` does the same in one go and blocks for a third of a second or more. `turbulence: false` stays smooth for ever.
The quick start uses running states stored in `build/derived.json` (`precomputed.trim`), stamped with the whole machine: change anything in the machine by hand and the model finds its own start again, in about half a second. `node model/derive.mjs` makes them new.

## Changed on 24 December 2026, after 03:00Z

- `createSim(d, { support })`: **new**. `'published'` (default: reference tower clamped at the seabed, 948 t on top), `'as_drawn'` (the same walls standing in sand, our own 1,246 t on top), `'corrected'` (our own walls, with the damper hung inside). The last two hold for the machine in machine.json only; at another size they throw a sentence. `s.tower.damperFA`, `damperSS`: how far the pendulum hangs off the tower's middle, metres; `damperHits`: times it touched its buffers.
- `createSim(d, { masses: 'as_built' })`: **new**. Our own tower top on the published tower. `'reference'` is the default. A tower of our own always brings our own tower top.
- `createSim(d, { bearings: 'drawn' | 'reference' })`: **new**. Which pair of main bearing rows `loads.mainBearingRadial1` and `2` are worked out for. Default: the pair in our drawings.
- `createSim(d, { pitch_drive: 'lag' | 'instant' | rad/s })`: **new**. `'lag'` is the default: second order, 3.14 rad/s, damping 0.707. Assumed: the number stands in the published controller file, but that file has the drive switched off. `'instant'` is how the published runs and OpenFAST have it; every comparison with them uses it. Both keep the 2 deg/s limit.
- Wind on the tower itself: **new**, 05:00Z. Drag coefficient 0.5 as in the published AeroDyn deck; `createSim(d, { towerDrag: 0 })` switches it off. The gap moves by 2 mm in the closest run on file; the tower base moment goes up by 3 MN m at 12 m/s and 13 at 25. The nacelle's own drag is still left out.
- `createSim(d, { standstill: true })`: **new**. Rotor stopped, blades feathered, no wind history. `sim.start()` then runs it up; `s.starting` is true until the controller takes over. About 78 s to rated speed in 11 m/s at 242 m, 38 s at 20 m.
- `scaled(published, base, { rotor_diameter_m, ... })` in `model/scaled.js`: **new**, and the only way to another size: 20 to 340 m, below 100 m on land. `card(d)` gives its numbers for a label. See below.
- `s.blade[b].tip`: **new**, every step: `{ x, y, z }` the point of the blade tip nearest the tower wall, `{ wx, wy, wz }` that point of the wall, `gap` metres between them, `{ endX, endY, endZ }` the end of the blade's axis.
- `s.clearance.now`: **changed**. The true distance at every angle of the rotor; it was 99 away from the tower before. It can be larger than 99.
- `d.bearings`: **changed**. `{ use, reference, drawn, rollers }`; `rollers` has count, pitch_diameter_m, roller_diameter_m, roller_length_m, contact_angle_deg.
- `s.loads.towerTopFA`, `towerTopSS`: **new**.
- The step `sim.dt`: **changed**. It shrinks with the machine and with a faster tip: 0.02 s at 242 m, 0.0017 s at 20 m. Count seconds, not steps.
- `site.Hs`: 0 is allowed (flat sea). Waves higher than 0.55 times the water depth break and are cut to that. On land there is no sea.
- Ten blade shapes instead of eight (`modes`). Eight shook by themselves at 25 m/s. A step costs about 40 % more than with eight.

Options: `site`, `dt`, `turbulence`, `box` (mannBox options), `settle` (seconds of quiet running before the clock starts), `trim: false` (ignore the stored states), `aero` (e.g. `{ dynStall: false }`), `foundation`, `elements`, `modes`, `bladeDamping`, `towerDamping`.

`sim.s` is the live state, mutated in place, never reallocated:

| field | meaning |
|---|---|
| `t, azimuth, omega, rpm` | seconds, radians (0 = blade 1 up), rad/s, rpm |
| `pitch[3], pitchDemand, handOnPitch` | degrees |
| `torqueGen, power, powerAero, thrust, torqueAero` | N m, W electric, W, N, N m |
| `windHub, windRotor` | m/s at the hub, rotor average |
| `blade[b].oop, .ip, .tw` | Float32Array at `machine.blade.span`: deflection out of plane (+ downwind, towards the tower), in plane, twist in degrees, prebend and cone not included |
| `blade[b].fn, .ft, .alpha, .a, .rootFlap, .rootEdge` | N/m, N/m, deg, axial induction, N m, N m |
| `tower.fa, tower.ss` | Float32Array of displacement at 24 even heights from mudline to tower top; `tower.topFA, topSS, topPitch` |
| `clearance.now, .lastPass, .minEver, .passes` | metres between the nearest tip (outer 5 % of the blade, chord and thickness counted) and the tower wall, at every angle of the rotor; `passes` is a ring buffer of {t, blade, gap, z, gapAnywhere, zAnywhere} |
| `clearance.anywhere, .lastAnywhere, .minAnywhere` | the same for any part of the outer 40 % of the blade, which is often closer than the tip when the blade is little bent |
| `loads` | hub thrust and moments, main bearing radial and axial, yaw moment, tower base and mudline moments |
| `wear` | running counters: pitch travel in degrees, damage per component this run, rain impacts at the tip |
| `mode` | 'run', 'feather', 'parked', 'broken' |
| `broken` | null or {what, why, blade, span, t}: the first thing that broke. what = 'blade', 'tower strike' (also speed, z), 'overspeed', 'tower' |
| `breaks` | every blade break in order |
| `blade[b].utilisation, .worstSpan, .brokenAt` | largest laminate strain over its strength, where (span fraction), and the span at which the blade now ends (1 = whole) |
| `tower.utilisation, .worstZ, .yielded` | bending and weight over the steel's yield, at which height, and null or {t, z, why}. After yield the model is no longer to be believed: it stays elastic |

Geometry helpers: `sim.bladeFrame(b, span, out)` fills position, tangent (towards the tip), chordwise and normal unit vectors of the bent, pitched, rotating blade in the world; `sim.towerPoint(z, out)`.

The wind itself: `sim.wind(x, y, z, out)` gives the velocity the blades feel at that point now: shear, turbulence, the gust on its way, tower dam, rotor induction, wake with swirl. Tip vortices are not in it: the page draws them. For drawing on a graphics card: `sim.turbulence` = {nx, ny, nz, dx, dy, dz, data: Float32Array(3 n), offsetX}.
The sea: `sim.sea.components` = [{a, kx, ky, w, ph}], `sim.sea.eta(x, y, t)`. The drawn sea and the wave load use the same components.

## Another size

```js
import { scaled, card, SIZES } from './scaled.js';
const d = scaled(published /* reference/iea15.json */, machine /* build/derived.json */, { rotor_diameter_m: 80, wind_mean: 7, wind_k: 2 });
const label = card(d); const sim = createSim(d, { turbulence: 'later' });
```

Everything but `rotor_diameter_m` may be left out: `rated_power_MW` (same power per area), `tip_speed_m_s` (95), `hub_height_m` (the tip passes 29 m up), `water_depth_m` (30 m from a 100 m rotor up, 0 below: on land), `wind_mean`, `wind_k`, `site`. `SIZES` is [20, 340]; outside it, and for a tip in the water or a tip speed no blade data cover, it throws one sentence that can be shown as it is.

`card(d)`: `rotor_diameter_m, hub_height_m, stands ('on land' or 'in 30 m of water'), rated_power_MW, rated_rpm, blade_mass_t, tower_top_mass_t, blade_flap_Hz, tower_Hz, tower_swings_per_turn, thinnest_skin_mm, gap_at_rest_m`, and for true copies of the reference
`rough: { weather, smallest_gap_m, gap_use, blade_use, tower_use, between_sizes_m }` and `first_limit: { what, share }`: what rough weather brings closest to its limit, as a share of that limit, no safety factors. For a machine with its own power, tip speed or hub height the two are null, because that weather was not run for it.

