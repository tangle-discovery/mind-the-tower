# The page: how it is put together

`node page/build.mjs` makes `page/index.html`: one file, no network. `--out f` puts it elsewhere, `--dev` reads the raw machine from its file, `--box` leaves the machine out and shows a stand-in, `--engine f` takes another engine.

## Who does what

- `page/src/app.js` joins everything: model, weather, machine, words, sound. One loop, one frame in flight, quality earned frame by frame.
- `page/src/eye.js` the eye. One way from 900 m off to 22 cm from a bolt. Coming closer runs towards what is under the finger. From 60 m on it is carried along by the part it looks at, from 14 m wholly.
- `page/src/touch.js` one thumb: move = walk round, two fingers or wheel = closer, short touch = ask and fly there, resting finger = hand on the machine.
- A resting finger brakes time and leaves it as slow as it is when it goes; held again when time stands, it starts it. Begun beside the machine and moved, it saws (`saw.js`); begun on the machine and moved outward, it pulls it apart. Right button or shift does the same at once.
- `page/src/operator.js` the three places where a hand can do something: wind at the instruments on the roof, heading at the yaw drives, pitch at the pitch drives. Near (under 30 m) a resting finger there takes hold.
- `page/ride/src/ride.js` the ride: seat, hold, pass, number, the blade that lets go. `frames.js` asks the model where the blades are; a picture is a blend of two steps. The ride is worked out in the frame of the nacelle and turned by the yaw at the end.
- `page/ride/src/weather.js` sky, sea (`sea.js`), rain and wind (`air.js`), the way from light to picture (`post.js`, `glsl.js`). `wet.js` and `lamps.js` put the weather onto the machine's own material.
- `page/src/box.js` stands in while the engine is missing.

## What is true and what is chosen

- Sea: 14 waves are the model's own (built for 7 m, turned down by `sea.level` to what the wind has raised). The short chop on them, foam and streaks are drawn: 56 waves of a spectrum tail, repeated every 64 m and 21.7 m.
- The sea grows with the wind after Pierson and Moskowitz (0.0214 V squared, plus 0.5 m, cut at 7 m) at 0.12 m a second. A real sea needs hours.
- Yaw: 0.3 degrees a second, assumed, usual for this size. After 40 seconds alone the machine turns back into the wind.
- Light: a bar of open sky at 42 degrees left of downwind and a low sun at 104 degrees to the right. Chosen for the picture. In the ride the hole for the sun closes.
- Shadow of the blades: worked out from the rotor's place, straight blades of about the right chord, no bend.
- The width of the light in the ride is the number: 0.52 % of the picture's width for every metre, held by the place of the eye.

## Numbers

All times are from software rendering on a shared box and say nothing about a phone. No real phone and no graphics card was tried.

## Missing

- The real blade that lets go (a simple one flies), the dent and the fold in the tower.
- The ship: it should stand off in this sea and come alongside when the waves are below about 2.5 m.
- The 1980 echo sounder lamp of the tip, from `knowledge`.
