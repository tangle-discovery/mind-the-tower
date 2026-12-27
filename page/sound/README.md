# The sound of the machine

Every sound is worked out while the page runs, from the state of the running model. There are no recordings. Nobody has recorded this machine, because it was never built; and nobody has listened to these sounds with calibrated ears. What was compared with published numbers, and how far off it is, stands below.

```js
import { createSound } from './sound/sound.js';
const audio = createSound(machine);                       // build/derived.json
audio.update(sim, { place: 'tip', slow: 0.05 }, dt);      // once a picture; slow = machine seconds per second of listening
audio.fault({ part: 'mainbearing', kind: 'outer_ring_spall', severity: 0.05 });   // 0 switches it off, fault(null) all of them
audio.mute(true); audio.volume(0.5); audio.lamp({ gap: 14 }); audio.weather({ rain: 6 });
audio.dBA                                                 // what a level meter would read there, at normal speed
```

Sound begins at the first touch. No request goes over the network. `sound.js` turns the model into levels in pascals, `core.js` turns levels into sound inside an AudioWorklet; where a browser refuses that, an older way takes over. Together 55 kB as written, about 32 kB when made small.

**Slow time.** One number says how many machine seconds pass per second of listening. Every note, ring, knock, drop and echo runs by it, like a tape turned slowly. `analysis/sound/check_core.json` holds the test: a note of 299.85 Hz comes out at 59.97 at speed 0.2, a knock every 0.29 s comes every 1.17 s at 0.25, an echo of 59 ms takes 0.59 s at 0.1. Two things do not follow the tape: how loud each place is played, and the lift for small loudspeakers, which is taken away in slow time so that nothing fills the hole.

## The sounds

| sound | formula | inputs from the model | source | assumed |
|---|---|---|---|---|
| Trailing edge hiss (tip, plate, inside the blade) | boundary layer noise and stall noise, third octaves, blade cut into 8 pieces, one ear position each | speed, chord, angle of attack, blade position | Brooks, Pope and Marcolini, [NASA RP-1218](https://ntrs.nasa.gov/api/citations/19890016302/downloads/19890016302.pdf), 1989 | surface between smooth and tripped (0.6 of the tripped layer) |
| Gust rumble at the leading edge | Amiet, in the form of Lowson, with a loss for thickness | wind, turbulence, chord | the formulas of Amiet, Lowson and Moriarty as written out in the [OpenFAST manual](https://raw.githubusercontent.com/OpenFAST/openfast/main/docs/source/user/aerodyn-aeroacoustics/02-noise-models.rst) | one length of 146 m for the eddies; leading edge thickness 0.17. OpenFAST adds 10 dB after a wind tunnel comparison, we do not |
| Swish | nothing added: it comes from the same two, because a blade radiates forward of its edge and moves | blade position each picture | the same report, directivity | |
| Loss on the way | absorption in air | distance | ISO 9613-1, formula written from memory, standard not opened | 10 C, 80 % humidity |
| Wind in the ear | L = 40 lg V - 23 lg(fD/V) + 15 dB per third octave | wind, own speed | Strasberg 1988, as given in [this chapter](https://s3.amazonaws.com/windaction23/attachments/463/Chapter_Eight.pdf) | a hood that takes 25 dB at the tip |
| Rain on the shell | momentum of each drop over the time it needs to go flat | rotor speed | drop sizes Marshall and Palmer 1948, as given in [this overview](https://en.wikipedia.org/wiki/Raindrop_size_distribution) | 6 mm/h unless told; notes and damping of the skin. The law gives more very small drops than are found in real rain, so the hiss is on the strong side |
| Tower pressure and echo | flow round a cylinder; the blade's own noise back from the wall | gap, wind, speed | textbook potential flow, from memory | strength of the echo |
| Creak of the blade | each slip rings the panel | how fast the root moments change | that glass laminate cracks at 60 to 140 kHz, heard only in slow time: [2023 study](https://pmc.ncbi.nlm.nih.gov/articles/PMC10383916/) | about a micron per slip, level and rate; that a healthy blade does it at all |
| Generator hum | torque ripple turned into pull on the stator ring, 6 and 12 times the electrical frequency: 75 and 150 Hz at 7.5 rpm | speed, torque | field solution in `analysis/nacelle/generator`; the same law in a Siemens patent, [US 10,100,811](https://patents.google.com/patent/US10100811B2/en) | damping 6 % |
| Transformer and converter | twice the grid frequency and its multiples | | | everything: 66 dB, valves near 2 kHz |
| Main bearing | rolling roughness through the ring notes of the shaft | speed, load, and the rollers: count, circle, diameter, length, angle | `bearings.rollers` in `build/derived.json`, or the bearing that is on the picture (`sim.inside.rollers`). No size is written down in the sound; without either there is no knock | level (44 dB), damping |
| Pitch drives | tooth meeting of 240 teeth and 17 | pitch rate; silent when the blade does not turn | `cad/rotor` | gearbox 180 to 1 and its teeth, levels |
| Yaw ring groan | stick and slip | yaw moment | | levels, rates |
| Tower | ring notes of the wall, ladder and wire set off by the sway, wind through the steel by the mass law | tower movement, wind | | levels, notes of ladder and wire, damping |
| Sea at the foot | breaking waves, bubbles | the model's waves and wind | [Bolin and Abom 2010](https://doi.org/10.1121/1.3327815): 60 dB at 0.4 m to 78 dB at 2 m; bubbles after Minnaert, from memory | their surf is on a shore; carried to open sea by wave power, our own step |
| Under water | 109 dB re 1 uPa at 100 m, 13.6 dB a decade of size, 18.5 of wind, 23.7 of distance | wind, torque | [Tougaard and others 2020](https://tethys.pnnl.gov/sites/default/files/publications/Tougaard_et_al._2020.pdf); sea noise [Hildebrand 2009](https://cetus.ucsd.edu/docs/publications/HildebrandMEPS2009.pdf) | how the level is split between the notes |
| Rooms | reverberation after Sabine | | textbook, from memory | sizes roughly, absorption |
| The break | everything rings at once, splinters for 6 s | `sim.s.broken` | | all of it. No recording was found |

## Faults: what gives it away first

| place | call | what you hear | where that comes from |
|---|---|---|---|
| tip | `tip`, `whistle` | a thin whistle near 2000 Hz, one blade only, sliding as it comes and goes | listeners in northern Germany, partly blocked drain holes, [Wind Energy Science 2026](https://wes.copernicus.org/articles/11/1771/2026/) |
| tip | `tip`, `erosion` | a rougher hiss | the heavy trip in NASA RP-1218; that worn blades behave like it is assumed |
| blade | `blade`, `crumbs` | a dry rattle twice a turn when she turns slowly; silent beyond 15.9 m from the axis at 7.5 rpm | a turbine owner at Toyohashi, Japan (`knowledge/rows/craft.jsonl`, glue-rattle-weekly). The two rattles are our sum |
| root | `root`, `pop` | a pop, sometimes several | Sandia, SAND2019-9175R (proof-pull-then-pop) |
| pitch | `pitch`, `brake` | a rattle | a pitch motor recovered at Kasatori, Japan, still ran, with a rattle: the report writes katakata (brake-dust-three-blades). That worn brakes sound so is our step |
| hub | `hub`, `creak` | a creak once a turn | Putnam 1948, page 129 (creak-in-the-hub) |
| main bearing | `mainbearing`, `outer_ring_spall` | knocks 3.7 a second for some 3 s in every turn: the turning ring | rhythm from the geometry (61 rollers now, 7.5 turns a minute); that ears beat meters: Ogata and others 2015 (ear-beat-the-meter) |
| main bearing | `mainbearing`, `inner_ring_spall` | knocks 3.9 a second without a pause: the still ring | as above |
| air gap | `airgap`, `magnet` | a scrape once a turn | no source on file: a guess at what it must do |
| yaw | `yaw`, `squeal` | a squeal while the nacelle turns | Nordex patent EP 2722550 (file-my-own-pads). The model does not turn the nacelle, so it comes for 5.5 s in every 9 |
| tower, flange | `flange`, `bolts` | a high metal clang, then another by chance | a farmer at Lemnhult, Sweden, in the accident report RO 2017:01 (wet-nut-lemnhult) |

The strength of every fault is our estimate. The sources tell what was heard, not how loud.

## What it was compared with, and how far off it is

All of it can be run again from `analysis/sound`.

| what | against | result | file |
|---|---|---|---|
| Trailing edge noise code | wind tunnel measurements behind NASA RP-1218 ([data](https://archive.ics.uci.edu/dataset/291/airfoil+self+noise)), 1503 bands | all: 2.1 dB too quiet on average, scatter 5.3 dB rms. The two largest chords, 454 bands: 1.2 dB too quiet, 2.9 dB rms. Small wings whistle in a way we do not compute | `bpm_against_nasa.json` |
| Sound power of the whole rotor, 11 m/s | the V236-15 MW: third octaves from a [noise report](https://nsip-documents.planninginspectorate.gov.uk/published-documents/EN010117-000239-6.4.21.3%20Rampion%202%20ES%20Volume%204%20Appendix%2021.3%20Preliminary%20operational%20noise%20predictions.pdf), set to the maker's maximum of [118 dB(A)](https://www.vestas.de/content/dam/vestas-com/de/v236150MWBrochureOffshore.pdf.coredownload.inline.pdf) | ours 113.6 dB(A): 4.4 dB too quiet. Bands 4.9 dB too quiet on average, worst 8.4 dB, at 50 to 80 Hz. The shape alone is off by 1.8 dB rms. With the 10 dB that OpenFAST adds to the gust rumble the worst band would be 4.7 dB off; we saw that after the fact and did not change ours | `power.json`, `fig_power.svg` |
| the same | mean of large turbines at 10 MW, [Moller and Pedersen 2011](https://vbn.aau.dk/ws/files/53111081/Low_frequency_noise_from_large_wind_turbines.pdf), 112.1 dB(A) | shape off by 6.4 dB rms: ours has less below 100 Hz and more above 4000 Hz | `power.json` |
| Knock rhythm | cage and roller speed in `analysis/nacelle/bearings/results.json`, then counted in the finished sound | same cage and spin to the digits given; heard within 0.2 % of what was told | `check_bearing.json` |
| The synthesis | the levels and times it was told | bands within 1.6 dB, notes and knock times exact to the digits shown | `check_core.json` |
| Good bearing against damaged | the story of the ears that beat the meter, 61 rollers | turning ring: a pit of 11 mm lifts the level by 0.9 dB(A), one of 12.5 mm by 1.4, and the beat stands 26 to 28 dB over its neighbours. So a rise below 1 dB, as the story suggests, holds only for the smallest pit we can set. Still ring: 3.7 dB(A) or more. From about 20 mm in the turning ring, and for every pit in the still ring, the limiter holds the sound down, so the rise is understated. All of it hangs on our estimate of how hard a roller strikes | `ear_beat_the_meter.json`, `fig_meter.svg`, `fig_bearing.png` |

The hum, the bearing, the tower, the rooms, the sea at the foot and all faults have no published level to stand beside. Their notes and rhythms come mostly from geometry; their loudness is an estimate. Pictures of all places are in `fig_places.png`, of the glue in `fig_crumbs.png`, of the slowed pass in `fig_pass.png`.

**The pass.** At a twentieth of the speed the middle of the roar, near 1000 Hz, sinks to 50 Hz and leaves a hiss of rain with three to five drops a second standing 6 dB over it and about one 10 dB over it (`pass_events.json`). It is not silent between the drops: some 190 000 of them a second strike the outer blade, and a twentieth of that is still a hiss. The tower's pressure pushes on the ear with some 30 Pa one way and the other within about a second and a half (smooth wind of 11 m/s, gap 21 m). That is about one hertz at full speed, already below hearing, and far slower when time is slowed. It is sent out as a faint slow push that only large headphones can move. A thump you can hear would be invented, so there is none.

## Cost

In the dearest place the worklet takes about 3 % of one core of the computer it was made on (a server processor of 2016, 3 GHz), and the brain up to 0.7 ms for each picture (`cost.json`). A phone four times slower would need about 13 % of one core, which is below 2 % of a processor with eight. That is arithmetic. No phone was measured.

## Not known

How it sounds. It was made without ears: by numbers, spectra and curves. Whether the creak reads as a creak, whether the crumbs are glue or gravel, whether the places are equally loud to a person, and what a phone's own loudspeaker makes of it all, somebody has to hear.
