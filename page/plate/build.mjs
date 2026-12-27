// Reads the one source of numbers, bakes the blade sections, inlines everything into one file.
import { build } from 'esbuild'; import { sections } from './src/sections.js'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, '../..'), rd = f => fs.readFileSync(path.join(root, f), 'utf8');
const m = JSON.parse(rd('build/derived.json')), ref = JSON.parse(rd('reference/iea15.json'));
const machine = structuredClone(m); delete machine.blade.layers; delete machine.blade.anchors;
const full = JSON.stringify(m.blade.layers).length + JSON.stringify(m.blade.anchors).length;
const useModel = fs.existsSync(path.join(root, 'model/sim.js')) && !process.argv.includes('--standin');
const simPath = useModel ? path.join(root, 'model/sim.js') : path.join(here, 'standin.js');
const assets = process.argv.includes('--no-cad') ? [] : ['nacelle', 'rotor', 'support'].filter(a => fs.existsSync(path.join(root, `page/assets/${a}.glb`))); // written by page/pack/pack.mjs, the same files the whole page carries
const shared = { name: 'assets', setup(b) { b.onResolve({ filter: /^#assets$/ }, a => ({ path: a.path, namespace: 'v' })); b.onLoad({ filter: /.*/, namespace: 'v' }, () => ({ contents: `export const files=${JSON.stringify(Object.fromEntries(assets.map(a => [a, fs.readFileSync(path.join(root, `page/assets/${a}.glb`)).toString('base64')])))}`, loader: 'js' })); } };
const r = await build({ plugins: [shared], nodePaths: [path.join(root, 'page/node_modules')], entryPoints: [path.join(here, 'src/dev.js')], bundle: true, minify: true, format: 'iife', target: 'es2020', write: false, define: { __MACHINE__: JSON.stringify(useModel ? m : machine), __SECTIONS__: JSON.stringify(sections(m, ref)) }, alias: { 'the-sim': simPath }, logLevel: 'warning' });
const b64 = f => fs.readFileSync(path.join(here, f)).toString('base64'), poster = f => fs.existsSync(path.join(here, f)) ? `data:image/webp;base64,${b64(f)}` : '';
let html = fs.readFileSync(path.join(here, 'src/index.html'), 'utf8').replace('/*ROMAN*/', b64('fonts/plate-roman.woff2')).replace('/*ITALIC*/', b64('fonts/plate-italic.woff2')).replace('/*TALL*/', poster('src/still-tall.webp')).replace('/*WIDE*/', poster('src/still-wide.webp')).replace('/*JS*/', () => r.outputFiles[0].text.replace(/<\/script/g, '<\\/script'));
fs.mkdirSync(path.join(here, 'dist'), { recursive: true }); fs.writeFileSync(path.join(here, 'dist/index.html'), html);
console.log('model:', path.relative(root, simPath), 'page', (html.length / 1024).toFixed(0), 'kB', full ? '' : '');
