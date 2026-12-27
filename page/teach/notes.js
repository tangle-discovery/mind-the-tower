// The writers' notes, one file a subsystem; a file that is not there yet is no fault. esbuild takes every notes/*.json into the page.
const SUBS = ['hub', 'blade', 'main_bearing', 'gen_rotor', 'stator', 'bedplate', 'electrical', 'cooling', 'services', 'access', 'cover', 'tower', 'foundation', 'vessel'], all = {};
for (const s of SUBS) { try { all[s] = require(`./notes/${s}.json`); } catch { all[s] = []; } }
export default all;
