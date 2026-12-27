// cad/<area>/<area>.glb -> page/assets/<area>.glb, small enough to inline: shared meshes, quantised, meshopt compressed.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshGPUInstancing } from '@gltf-transform/extensions';
import { dedup, prune, weld, meshopt } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { mkdirSync, existsSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
const root = join(dirname(fileURLToPath(import.meta.url)), '../..'), out = join(root, 'page/assets'); mkdirSync(out, { recursive: true });
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
// Copies stay under the parent that turns them (rollers under their cage, magnets under the rotor) and keep the name and finish of the first one.
const copies = min => doc => {
  const root = doc.getRoot(), ext = doc.createExtension(EXTMeshGPUInstancing).setRequired(true), buf = root.listBuffers()[0], sets = new Map();
  for (const n of root.listNodes()) {
    const p = n.getParentNode(), me = n.getMesh(); if (!p || !me || n.listChildren().length) continue;
    if (!sets.has(p)) sets.set(p, new Map()); const g = sets.get(p); if (!g.has(me)) g.set(me, []); g.get(me).push(n);
  }
  for (const [p, g] of sets) for (const [me, list] of g) {
    if (list.length < min) continue;
    const acc = (type, w, f) => { const a = new Float32Array(list.length * w); list.forEach((n, i) => a.set(f(n), i * w)); return doc.createAccessor().setType(type).setArray(a).setBuffer(buf); };
    const b = ext.createInstancedMesh().setAttribute('TRANSLATION', acc('VEC3', 3, n => n.getTranslation())).setAttribute('ROTATION', acc('VEC4', 4, n => n.getRotation())).setAttribute('SCALE', acc('VEC3', 3, n => n.getScale()));
    p.addChild(doc.createNode(list[0].getName().replace(/[._]+\d+(_[NS])?$/, '')).setMesh(me).setExtras({ ...list[0].getExtras(), copies: list.length }).setExtension('EXT_mesh_gpu_instancing', b));
    for (const n of list) n.dispose();
  }
};
let total = 0;
for (const a of ['rotor', 'nacelle', 'support']) {
  const src = join(root, `cad/${a}/${a}.glb`); if (!existsSync(src)) { console.log(`${a}: no model yet`); continue; }
  const doc = await io.read(src); doc.getLogger().setVerbosity?.(3);
  await doc.transform(dedup(), weld(), copies(4), prune({ keepExtras: true, keepLeaves: true }), meshopt({ encoder: MeshoptEncoder, level: 'high' }));
  const dst = join(out, `${a}.glb`); await io.write(dst, doc);
  const n = statSync(dst).size; total += n; console.log(`${a}: ${(statSync(src).size / 1024).toFixed(0)} KB -> ${(n / 1024).toFixed(0)} KB, ${doc.getRoot().listNodes().length} nodes`);
}
console.log(`total ${(total / 1048576).toFixed(2)} MB before base64`);
