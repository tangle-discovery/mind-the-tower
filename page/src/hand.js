// One hand for every scene. y runs in heights of the screen from where the finger went down: held still, the blades bite; a tenth down, they stand still; two tenths down, they feather. The drives give 2 degrees a second and no more.
export const bite = i => ({ pitchRate: 2 * Math.max(-1, Math.min(1, (i.y - i.y0) / .10 - 1)) });
