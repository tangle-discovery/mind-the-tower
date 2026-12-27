// The service ship. In this sea nobody lies alongside: it stands off with its bow to the weather and waits, lit. When the waves fall below 2.5 metres (assumed, a usual limit for a gangway) it comes to the gate.
// It lies on the same waves that are drawn: the water under fifteen points of its hull, averaged, lifts it, and the slope along and across tips it. No mass, no damping: long waves carry it, short ones pass under.
import { Matrix4, Euler } from 'three';
const D2R = Math.PI / 180, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), soft = x => x * x * (3 - 2 * x), NEAR = { x: 9, y: -16.5, h: 8 }, OFF = { x: 10, y: -48, h: 186 }; // place of the middle of the ship, and where its bow points; NEAR is machine/layout.py
export function makeShip({ m, sim, say }) {
  const rest = new Matrix4().makeRotationZ(NEAR.h * D2R).setPosition(NEAR.x, NEAR.y, 0).invert(), now = new Matrix4(), out = new Matrix4(), turn = new Euler(), s = { off: 1, heave: 0, pitch: 0, roll: 0, x: OFF.x, y: OFF.y }; let coming = false;
  s.reset = () => { s.off = 1; coming = false; };
  s.update = (dt, t, Hs, yawed) => { if (!m.show) return; const go = Hs < (coming ? 2.9 : 2.5) && !yawed && !sim.s.broken; if (go !== coming) { coming = go; if (s.said !== go) { s.said = go; if (go) say('The waves are low enough.<br>The ship comes to me.', { sec: 4.5 }); } } s.off = clamp(s.off + (coming ? -dt : dt) / 150);
    // it leaves sideways, turns only 70 metres off where its bow cannot reach the tower, and comes back to its waiting place
    const w = (a, b) => soft(clamp((s.off - a) / (b - a))), h = (NEAR.h + (OFF.h - NEAR.h) * w(.45, .82)) * D2R, c = Math.cos(h), n = Math.sin(h); s.x = NEAR.x + (OFF.x - NEAR.x) * s.off; s.y = NEAR.y + (-72 - NEAR.y) * w(0, .45) + (OFF.y + 72) * w(.82, 1);
    let up = 0, al = 0, ac = 0; for (let i = -2; i <= 2; i++) for (let j = -1; j <= 1; j++) { const u = i * 17, v = j * 7, z = sim.sea.eta(s.x + c * u - n * v, s.y + n * u + c * v, t); up += z / 15; al += z * u / (15 * 578); ac += z * v / (15 * 32.7); }
    s.heave = up; s.pitch = -Math.atan(al); s.roll = clamp(Math.atan(ac), -.14, .14); now.makeRotationFromEuler(turn.set(s.roll, s.pitch, h, 'ZYX')).setPosition(s.x, s.y, up); m.show({ vessel: out.copy(now).multiply(rest) }); };
  return s;
}
