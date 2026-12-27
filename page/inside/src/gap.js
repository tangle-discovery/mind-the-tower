// The generator sawn open square to the shaft, and the field in it, put together again for every picture.
import { DataTexture, FloatType, NearestFilter, RGBAFormat, WebGLRenderTarget, HalfFloatType, LinearFilter, ShaderMaterial, NoBlending, BufferGeometry, BufferAttribute, Mesh, Scene, Camera, RepeatWrapping, Vector4, LinearSRGBColorSpace } from 'three';
import { solve, phases, GE, NX, NY, NM, ROWS, R, TAU1, FACE } from './field.js';
export const CUT = { x: -7.30, half: .16, r: 4.62 }; // where the saw went
const W = 24 * NX, SPAN = 12 * TAU1;
export function gapField(E) {
  const gl = E.ctx.renderer, cx = NX + 1, cy = NY + 1, F = new Float32Array(12 * NM * 2), D = new Float32Array(cx * 4 * cy * 4), tex = new DataTexture(D, cx * 4, cy, RGBAFormat, FloatType); tex.minFilter = tex.magFilter = NearestFilter;
  const rad = new DataTexture(new Float32Array(R.flatMap(r => [r, 0, 0, 0])), cy, 1, RGBAFormat, FloatType); rad.minFilter = rad.magFilter = NearestFilter; rad.needsUpdate = true;
  const rt = new WebGLRenderTarget(W, cy, { type: HalfFloatType, format: RGBAFormat, depthBuffer: false, minFilter: LinearFilter, magFilter: LinearFilter, wrapS: RepeatWrapping, colorSpace: LinearSRGBColorSpace });
  const uF = Array.from({ length: 12 * NM / 2 }, () => new Vector4()), m = new ShaderMaterial({ uniforms: { tS: { value: tex }, tR: { value: rad }, uF: { value: uF } }, depthTest: false, depthWrite: false, blending: NoBlending, vertexShader: 'void main(){ gl_Position=vec4(position.xy,0.,1.); }',
    fragmentShader: `precision highp float; uniform sampler2D tS,tR; uniform vec4 uF[${12 * NM / 2}];
      float A(int c,int j){ c=int(mod(float(c),${W}.)); if(j<0||j>${NY}) return 0.; int t=c/${2 * NX}, i=c-t*${2 * NX}-${NX}; float m=i<0?-1.:1.; int a=i<0?-i:i; float s=0.; for(int q=0;q<4;q++){ vec4 z=texelFetch(tS,ivec2(a+q*${cx},j),0), f=uF[t*4+q]; s+=z.x*f.x+m*z.y*f.y+z.z*f.z+m*z.w*f.w; } return s; }
      void main(){ int c=int(gl_FragCoord.x), j=int(gl_FragCoord.y), jm=j>0?j-1:0, jp=j<${NY}?j+1:${NY}; float r=texelFetch(tR,ivec2(j,0),0).r; gl_FragColor=vec4(A(c,j), (A(c+1,j)-A(c-1,j))/(${(TAU1 / NX).toExponential(8)}*r), -(A(c,jp)-A(c,jm))/(texelFetch(tR,ivec2(jp,0),0).r-texelFetch(tR,ivec2(jm,0),0).r), 1.); }` });
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); const q = new Mesh(g, m), sc = new Scene(), cam = new Camera(); q.frustumCulled = false; sc.add(q);
  let job = null, ready = false; const o = { rt, get ready() { return ready; }, uniforms: { uField: { value: rt.texture }, uSaid: { value: [0, 0, 0, 0, 0, 0] }, uGap: { value: new Vector4(0, 1, 0, .008) } } };
  // a few milliseconds of the solution at a time; all of it when somebody asks for a picture now
  o.work = (ms = 5) => { if (ready) return true; job ||= solve(); const t = performance.now(); for (;;) { const s = job.next(); if (s.done) { const S = s.value; for (let k = 0; k < NM; k++) for (let j = 0; j < cy; j++) for (let i = 0; i < cx; i++) for (let c = 0; c < 2; c++) D[(j * cx * 4 + (k >> 1) * cx + i) * 4 + (k & 1) * 2 + c] = S[k][(j * cx + i) * 2 + c]; tex.needsUpdate = true; ready = true; o.sol = S; return true; } if (performance.now() - t > ms) return false; } };
  o.set = (az, amp) => { if (!ready) return; phases(az + FACE.pole0 - FACE.tooth0, amp, F); for (let i = 0; i < uF.length; i++) uF[i].fromArray(F, i * 4); const old = gl.getRenderTarget(); gl.setRenderTarget(rt); gl.render(sc, cam); gl.setRenderTarget(old); const v = o.uniforms.uGap.value; v.x = az % (Math.PI * 2); v.z = amp; };
  return o; }
// row number (as a texture coordinate) of a radius, for the shader
export const ROWS_GLSL = (() => { let n = 0, s = 'float rowOf(float r){ '; for (const [a, b, k] of ROWS) { s += `if(r<${b.toFixed(6)}) return (${n}.+${k}.*max(r-${a.toFixed(6)},0.)/${(b - a).toFixed(6)}+.5)/${NY + 1}.; `; n += k; } return s + `return (${n}.+.5)/${NY + 1}.; }`; })();
export const FIELD_GLSL = `
uniform sampler2D uField; uniform vec4 uGap; ${ROWS_GLSL}
const float TAUT=${TAU1.toFixed(9)}, T0=${FACE.tooth0.toFixed(9)}, POL0=${FACE.pole0.toFixed(9)}, POLP=${(Math.PI / 100).toFixed(9)};
vec4 fld(float p,float r){ return texture2D(uField,vec2((p-T0)/${SPAN.toFixed(9)}+${(.5 / 12).toFixed(9)}+${(.5 / W).toFixed(9)},rowOf(r))); }
// the same through a smooth kernel, so that a line of force has no corners
float smA(float p,float r){ vec2 n=vec2(${W}.,${NY + 1}.), u=vec2((p-T0)/${SPAN.toFixed(9)}+${(.5 / 12).toFixed(9)}+${(.5 / W).toFixed(9)},rowOf(r))*n-.5, i=floor(u), f=u-i; vec2 w0=(1.-f)*(1.-f)*(1.-f)/6., w1=(4.-6.*f*f+3.*f*f*f)/6., w3=f*f*f/6., w2=1.-w0-w1-w3, g0=w0+w1, g1=w2+w3, h0=i-.5+w1/g0, h1=i+1.5+w3/g1; h0=(h0+.0+.0)/n; h1=h1/n; vec2 o=.5/n*0.; return g0.y*(g0.x*texture2D(uField,h0+o).r+g1.x*texture2D(uField,vec2(h1.x,h0.y)+o).r)+g1.y*(g0.x*texture2D(uField,vec2(h0.x,h1.y)+o).r+g1.x*texture2D(uField,h1+o).r); }
`;
export function faceMesh() { const p = [], n = [], uv = [], id = [], NP = 60, rr = [GE.ri - .02, GE.rt, GE.rm, GE.ro, GE.re + .005]; for (let j = 0; j <= NP; j++) { const a = -CUT.half + 2 * CUT.half * j / NP, s = Math.sin(a), c = Math.cos(a); rr.forEach((r, i) => { p.push(CUT.x, -s * r, c * r); n.push(-1, 0, 0); uv.push(r, a); if (i && j) { const q = j * rr.length + i, d = q - rr.length; id.push(q - 1, d, q, q - 1, d - 1, d); } }); } const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(p), 3)); g.setAttribute('normal', new BufferAttribute(new Float32Array(n), 3)); g.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2)); g.setIndex(id); return g; }
