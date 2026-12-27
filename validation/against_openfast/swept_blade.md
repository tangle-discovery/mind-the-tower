# A bent and pitched blade is swept, and AeroDyn 3.5.3 leaves the sweep out

A note for people who know the program. We compared our model with OpenFAST 3.5.3 (BeamDyn blades, AeroDyn, IEA 15 MW) with rotor speed and pitch held. At 8, 10 and 12 m/s power agrees within 1.5 %. At 18 and 25 m/s, with the pitch a blade without twist would need, it does not. Most of that gap comes from one step in how the air speed is turned into an angle of attack.

## What we think happens, as we read the source

A blade that bends out of its own face while it is pitched by, say, 22.7 deg does not only bend out of the rotor plane. Part of the bend lies in the plane: the blade is swept.

`modules/aerodyn/src/AeroDyn.f90`, tag v3.5.3, `Calculate_MeshOrientation_NoSweepPitchTwist`, lines 3004 to 3057:

- lines 3045 to 3048: the turning of the section against the unpitched blade is split into three Euler angles. The third becomes the pitch and twist of the section (`thetaBladeNds = -theta(3)`), the first is the sweep;
- lines 3051 to 3053: the first and third are set to zero and the frame for the air speed is built from the second alone;
- lines 2786 to 2789: the normal and tangential air speed are taken in that frame. Lines 2756 and 2757 set the sweep ("toe") angle handed on to zero.

The splitting depends on all three angles together, so the third angle belongs to a section that is swept, while the air speed belongs to one that is not. The difference grows with sweep times cone, that is with bend squared times the sine and cosine of the pitch. It is zero for a straight blade and at zero pitch.
`FAST_Subs.f90` line 506 sets this form (`APM_BEM_NoSweepPitchTwist`) for normal runs. A second form, `APM_BEM_Polar`, keeps the sweep in both.

We take the air speed square to the bent section, so there is nothing to leave out.

## Two pairs of numbers

`projection.mjs` puts the step above into a copy of our own blade code, written from the lines named, and changes nothing else. `projection.csv` has all values.

| Held at | Quantity | Ours | Ours with that step | BeamDyn with AeroDyn |
|---|---|---|---|---|
| 18 m/s, 15.55 deg | power, MW | 6.04 | 5.58 | 5.34 |
| | angle of attack at 82 % of the blade, deg | -3.93 | -4.07 | -4.06 |
| | at 90 % | -5.56 | -5.81 | -5.85 |
| 25 m/s, 22.70 deg | power, MW | 3.94 | 2.17 | 1.11 |
| | angle of attack at 82 %, deg | -5.90 | -6.30 | -6.42 |
| | at 90 % | -7.89 | -8.65 | -8.86 |

Two thirds of the gap closes, and the angles over the outer blade fall into line. One degree of pitch is worth 5.6 MW at 25 m/s, so the whole gap is half a degree and this step a third of a degree.

## What this does not show

- We have not run OpenFAST with the other projection, or with a changed source. That would settle it, and we have not done it.
- The last third of the gap is open. At 65 % of the blade our angle is still 0.3 deg (18 m/s) and 0.5 deg (25 m/s) above theirs.
- The case is not a working state: the pitch is held where a blade without twist needs it. With the controller on, the outer blade is loaded less negatively and the effect is smaller; we have not measured how much.
- We may have misread the source. The program's authors would know.
