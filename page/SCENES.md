# One page, one machine, three ways to stand in it

This was the plan. It was not finished: the plate and the ride became pages of their own, "Inside" has its programs in `page/inside/` but no finished page, and `page/index.html` shows the turbine at sea with a stand-in made of boxes. The contract below is still the one between the plate, the ride and their programs.

1. **The ride** (`page/ride`). The page opens here: you stand on the blade tip. This is the peak.
2. **The plate** (`page/plate`). Let go and step back: your last turn hangs there as one exposure. The plate is also the map. It shows the whole machine from the tip to the pile toe under the seabed, and touching a place on it takes you there. There is no other menu.
3. **Inside** (`page/inside`). The load goes home: tip, blade between the webs, root studs, pitch bearing, hub, main bearing, air gap, bedplate, yaw, tower, flange, waterline, seabed. Real CAD, real materials, work lamps, the storm outside. Each place moves with the same running model.

One `sim` lives in the app and never restarts when you change place. A gust that hit the tip arrives at the root, the bearing and the seabed.

## Contract

Each scene is a module with a default export:

```js
export default async function create(ctx) {
  return {
    enter(place, from) {},   // place: 'tip' | 'plate' | 'blade' | 'root' | 'pitch' | 'hub' | 'mainbearing' | 'airgap' | 'bedplate' | 'yaw' | 'tower' | 'flange' | 'waterline' | 'seabed'
    leave() {},
    update(dt) {},           // seconds of screen time; the app has already advanced ctx.sim
    render() {},
    resize(w, h, dpr) {},
  };
}
```

`ctx = { sim, machine, ref, canvas, renderer /* three WebGLRenderer or null */, words(text, opts), go(place), input /* {down, x, y, dx, dy, held seconds} in 0..1 screen units */, low /* true on a weak phone */, audio /* see page/sound */, rows /* knowledge by place */ }`.
A scene keeps a dev entry (`dev.html` through its own build) so it can be opened alone with its own ctx. Ride and inside share one three renderer and one canvas; the plate has its own canvas and stops drawing when it is not seen.

The app (`page/src/app.js`, `page/build.mjs` writing `page/index.html`) is kept by the ride artist.

## The hand

Press and hold anywhere: the blades are in your hand and they bite. The pitch goes flatter at up to 2 degrees a second, which is what the drives can do, and the controller is out. The gap closes pass by pass. Slide down while you hold and you feather; hold still halfway and the pitch stays. Let go: the controller takes it back. (Until 04:45 on 24 December holding froze the pitch. Holding was meant to close the gap where you can see it, and a frozen pitch is a danger nobody can see until a gust comes.) The same hand works in the ride, on the plate and inside.

## Weather, told truthfully

The closest pass comes near rated wind with a gust, about 10 to 12 m/s. In the storm the controller has feathered and the gap is wide. The page opens near rated wind with a gust on its way. The storm comes later, the bell gets thinner, and the visitor who takes the pitch then finds out what the controller was doing.
