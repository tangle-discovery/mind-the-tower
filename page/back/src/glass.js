// The emulsion side of the plate, made here and not photographed: matt black gelatine with a fine grain, a few pinholes the light comes through, and the scuffs of a hundred years of thumbs.
const rnd = s => () => (s = (s * 16807) % 2147483647) / 2147483647;
export function emulsion(w = 512, h = 640, seed = 7) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), R = rnd(seed), im = g.createImageData(w, h), d = im.data, wave = [...Array(5)].map(() => [1 + (R() * 3 | 0), (R() * 4 | 0), R() * 6.28, R()]);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let v = 0; for (const [a, b, p, q] of wave) v += q * Math.sin(6.2832 * (a * x / w + b * y / h) + p); v = v * .9 + (R() - .5) * 7; const i = 4 * (y * w + x); d[i] = 12 + v; d[i + 1] = 13 + v; d[i + 2] = 14 + v; d[i + 3] = 255; } g.putImageData(im, 0, 0);
  g.lineCap = 'round'; for (let i = 0; i < 26; i++) { const x = R() * w, y = R() * h, a = -1.2 + R() * .5 + (R() < .3 ? 1.3 : 0), l = 20 + R() * 90, k = (R() - .5) * 14; g.strokeStyle = `rgba(211,219,217,${.02 + R() * .045})`; g.lineWidth = .4 + R() * .5; for (const ox of [-w, 0, w]) for (const oy of [-h, 0, h]) { g.beginPath(); g.moveTo(x + ox, y + oy); g.quadraticCurveTo(x + ox + Math.cos(a) * l / 2 + k, y + oy + Math.sin(a) * l / 2 + k, x + ox + Math.cos(a) * l, y + oy + Math.sin(a) * l); g.stroke(); } }
  for (let i = 0; i < 9; i++) { g.fillStyle = `rgba(230,234,228,${.16 + R() * .3})`; g.beginPath(); g.arc(4 + R() * (w - 8), 4 + R() * (h - 8), .35 + R() * .5, 0, 7); g.fill(); } return c.toDataURL('image/png');
}
// Old gelatine turns to a mirror from its edges inwards: silver that has crept out, uneven, thickest at the rim
export function mirror(w = 46, h = 650, seed = 5) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'), R = rnd(seed), im = g.createImageData(w, h), d = im.data, K = [...Array(7)].map((_, i) => [1 + i * 2 + (R() * 2 | 0), R() * 6.28, 1 / (1 + i * .8)]);
  for (let y = 0; y < h; y++) { let e = 0; for (const [k, p, a] of K) e += a * Math.sin(6.2832 * k * y / h + p); const reach = 8 + 5 * e; for (let x = 0; x < w; x++) { const v = Math.max(0, 1 - x / Math.max(4, reach)), i = 4 * (y * w + x); d[i] = 196; d[i + 1] = 207; d[i + 2] = 208; d[i + 3] = 255 * Math.min(.3, (v * v * .24 + (x < 1 ? .12 : 0)) * (.86 + R() * .28)); } } g.putImageData(im, 0, 0); return c.toDataURL('image/png');
}
