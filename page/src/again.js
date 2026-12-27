// A model that can begin again. The model has no way back once a blade has let go, so a new one is built, and everybody who holds the old one (the air, the ride, the sound, the words, the machine) goes on holding the same handle.
export function makeAgain(make) {
  let cur = make(); const own = Object.keys(cur), state = {}, sim = {};
  const hang = (to, get, key) => { if (key in to) return; Object.defineProperty(to, key, { enumerable: true, configurable: true, get: () => get()[key], set: v => { get()[key] = v; } }); };
  const names = () => { for (const k of Object.keys(cur.s)) hang(state, () => cur.s, k); };
  for (const k of own) { if (k === 's') continue; if (typeof cur[k] === 'function') sim[k] = (...a) => cur[k](...a); else hang(sim, () => cur, k); }
  names(); hang(state, () => cur.s, 'trip'); sim.s = state; // trip: the one name the model adds only when it happens
  sim.again = () => { cur = make(); names(); return sim; };
  return sim;
}
