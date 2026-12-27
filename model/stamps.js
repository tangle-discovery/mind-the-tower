// Stamps: short sums over the numbers a stored result depends on, so that it is never used for another machine.
// A stamp of everything the table depends on, so that a stored table is never used for another blade
export function aeroStamp(d) { let h = 0; const add = a => { for (const v of a) h = (h * 31 + v * 1000) % 1e9; }; const b = d.blade; for (const k of ['chord_m', 'twist_deg', 'rthick', 'prebend_m']) add(b[k]); for (const a of d.airfoils) { add(a.cl); add(a.cd); } add([d.geometry.blade_length_m, d.geometry.hub_radius_m, d.geometry.cone_deg]); return Math.round(h * 1e4) / 1e4; }
// stamp of the whole machine, for the stored running states
export function machineStamp(d) { const { precomputed, as_built, supports, ...m } = d, s = JSON.stringify(m); let h = 5381; for (let i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0; return h; }
