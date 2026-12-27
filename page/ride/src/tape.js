// The gap, measured in the world: a line from the steel to the nearest point of the blade's tip, a stop at each end, a mark and a figure at every ten metres, counted from the steel. On the steel stands what it means and the number, the model's own clearance.
// The line lives in the scene. The words, the number and the figures are real text over the picture, sharp at every quality, laid out as the lens sees them. They stand on the tower and leave with it.
import { BufferGeometry, BufferAttribute, ShaderMaterial, Mesh, Vector3, DoubleSide, CustomBlending, OneFactor, OneMinusSrcAlphaFactor } from 'three';
import { PROJ } from './glsl.js'; import { still } from './world.js';
export function makeTape(U, el) {
  const u = { ...U, uA: { value: new Vector3() }, uB: { value: new Vector3() }, uOn: { value: 0 }, uLen: { value: 0 }, uK: { value: 1 }, uSee: { value: 0 } }, g = new BufferGeometry(); { const N = 24, p = [], ix = []; for (let i = 0; i <= N; i++) { const x = i / N; p.push(x * x, -1, 0, x * x, 1, 0); if (i) { const o = i * 2; ix.push(o - 2, o, o - 1, o - 1, o, o + 1); } } g.setAttribute('position', new BufferAttribute(new Float32Array(p), 3)); g.setIndex(ix); }
  const line = new ShaderMaterial({ uniforms: u, side: DoubleSide, transparent: true, depthWrite: false, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor, premultipliedAlpha: true, vertexShader: PROJ + /* glsl */`uniform vec3 uA,uB,uCam; uniform float uLen; varying vec2 vQ; void main(){ float x=1.-position.x; vec3 d=normalize(uB-uA), b=mix(uA,uB,x)+d*(x<.001?-.12:x>.999?.12:0.), up=normalize(cross(normalize(uCam-b),d)); vQ=vec2(x*uLen+(x<.001?-.12:x>.999?.12:0.),position.y*.9); gl_Position=proj(b+up*position.y*.9); }`,
    fragmentShader: /* glsl */`uniform float uOn,uLen,uK,uSee; varying vec2 vQ; float mark(float g,float fx,float fy){ float w=max(.026,fy*.95*uK)+g*fy*uK, a=(1.-smoothstep(w-fy*.5,w+fy*.5,abs(vQ.y))); float k=clamp(floor(vQ.x/10.+.5)*10.,0.,uLen), wt=max(.045,fx*.9*uK)+g*fx*uK, stop=max(1.-smoothstep(wt-fx*.5,wt+fx*.5,abs(vQ.x)),1.-smoothstep(wt-fx*.5,wt+fx*.5,abs(vQ.x-uSee)))*(1.-smoothstep(-fy,fy,abs(vQ.y)-mix(.62,.42,step(3.,vQ.x))-g*fy*uK)), ten=(1.-smoothstep(wt-fx*.5,wt+fx*.5,abs(vQ.x-k)))*(1.-smoothstep(-fy,fy,abs(vQ.y)-.34-g*fy*uK))*step(5.,k)*step(k,uSee-.8); return max(a*step(0.,vQ.x)*step(vQ.x,uSee),max(stop,ten)); }
#ifdef LOW
      const vec3 WHITE=vec3(.953,.918,.847);
#else
      const vec3 WHITE=vec3(1.35,1.28,1.15);
#endif
      void main(){ float fx=fwidth(vQ.x), fy=fwidth(vQ.y), a=mark(0.,fx,fy), c=mark(1.15,fx,fy)*.97, o=max(a,c)*uOn; if(o<.004) discard; gl_FragColor=vec4(mix(vec3(.012,.013,.014)*c,WHITE,a)*uOn,o); }` });
  const mesh = still(new Mesh(g, line)), v = new Vector3(), q = new Vector3(), at = {}, num = el.querySelector('span'), tens = [...document.querySelectorAll('.ten')]; let last = '', red = null;
  const toQ = (p, c) => { v.copy(p).sub(c.eye); const x = v.dot(c.rt), y = v.dot(c.up), z = v.dot(c.look), w = Math.max(z, .05); return [x / w, y / w]; };
  const hide = () => { el.style.opacity = 0; for (const e of tens) e.style.opacity = 0; };
  return { mesh, u, at, toQ, hide,
    // A steel, B blade; c: the eye {eye, rt, up, look}, the tangents of the half angles of the frame {h, v}, its size in pixels {W, H}, the tower's axis at the line and its radius {mid, r}; near: 0 far, 1 close
    set(A, B, gap, on, c, near, edge) {
      mesh.visible = on > .003; if (!mesh.visible) { hide(); return; } u.uA.value.copy(A); u.uB.value.copy(B); u.uOn.value = on; u.uK.value = Math.max(1, c.dens); const len = u.uLen.value = A.distanceTo(B);
      // the end stop stands where the eye sees the line meet the blade; the last bit, round the back of the blade to its nearest point, is hidden anyway
      const E = edge.map(p => toQ(p, c)), xAt = y => { let i = 1; while (i < E.length - 1 && E[i][1] > y) i++; const f = (y - E[i - 1][1]) / Math.min(-1e-4, E[i][1] - E[i - 1][1]); return E[i - 1][0] + (E[i][0] - E[i - 1][0]) * Math.min(1, Math.max(0, f)); }; let see = len; const tipY = E[E.length - 1][1]; for (let i = 1; i <= 60; i++) { const p = toQ(q.copy(A).lerp(B, i / 60), c); if (p[1] > tipY && p[0] < xAt(p[1])) { see = len * i / 60; break; } } u.uSee.value = see;
      const t = Math.max(0, gap).toFixed(1); if (t !== last) num.textContent = last = t; const r = near > .5; if (r !== red) document.body.classList.toggle('near', red = r);
      const s = toQ(c.mid, c), a = toQ(A, c), half = Math.tan(Math.asin(Math.min(.98, c.r / c.mid.distanceTo(c.eye)))), L = s[0] - half, R = Math.min(s[0] + half, c.h), h = Math.min(2 * half * .95 / 3.45, c.h * (c.h > c.v ? .13 : .23)), w = 3.45 * h / 2;
      const x = Math.max((L + R) / 2, L + w + .01), y = c.h > c.v ? Math.max(a[1] - h * 2.5, -c.v + h * 2.4) : Math.min(Math.max(s[1], a[1]) + h * 1.55, c.v - h * 2.6); at.x = .5 + x / c.h / 2; at.y = .5 - y / c.v / 2; at.s = h / c.v / 2; Object.assign(el.style, { opacity: on, left: at.x * c.W + 'px', top: at.y * c.H + 'px', fontSize: at.s * c.H * 1.36 + 'px' });
      let px = -99, py = -99; const p0 = toQ(A, c), X = p => (.5 + p[0] / c.h / 2) * c.W, Y = p => (.5 - p[1] / c.v / 2) * c.H; for (let i = tens.length - 1; i >= 0; i--) { const m = 10 * (i + 1), e = tens[i]; let ok = m < see - .8; if (ok) { const p = toQ(q.copy(A).lerp(B, m / len), c), x = X(p), y = Y(p); ok = Math.hypot(x - px, y - py) > 26 && Math.hypot(x - X(p0), y - Y(p0)) > 18; if (ok) { px = x; py = y; e.style.left = x + 'px'; e.style.top = y + 'px'; } } e.style.opacity = ok ? on * .92 : 0; } } };
}
