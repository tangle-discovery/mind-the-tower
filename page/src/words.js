// Words on the page: one line for the whole picture, low down, and one that hangs on a part, beside it and never over it.
export function makeWords() {
  const w = document.getElementById('w'), t = document.getElementById('t'); let sec = 7, lvl = 0, hang = null;
  const say = (s, o = {}) => { const p = o.over || 0; if (s && p < 1 && api.hush()) return; if (sec > 0 && p < lvl) return; w.classList.remove('first'); if (!s) { sec = 0; lvl = 0; w.classList.remove('on'); return; } w.innerHTML = s; w.classList.add('on'); w.onclick = o.act || null; w.classList.toggle('act', !!o.act); sec = o.sec || 3; lvl = p; };
  const short = s => { s = (s || '').split(/(?<=[.;])\s/)[0]; return s.length > 130 ? s.slice(0, s.lastIndexOf(' ', 126)) + ' ...' : s; };
  const api = { hush: () => false, get busy() { return sec > 0 || t.classList.contains('on'); }, say, clear() { say('', { over: 9 }); hang = null; t.classList.remove('on'); }, walked() { if (sec > 0 && lvl < 1) say(''); },
    part(h) { const p = h.part, s = short(p.why); hang = s ? { h, p: h.point.clone(), s } : null; if (!hang) { t.classList.remove('on'); return; } say(''); t.textContent = s; t.classList.add('on'); },
    update(real) { if (sec > 0 && (sec -= real) <= 0) { w.classList.remove('on'); lvl = 0; } } };
  return api;
}
