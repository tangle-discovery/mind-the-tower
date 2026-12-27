// Tower, nacelle and hub: painted steel and glass fibre, drawn until the CAD arrives.
import { BufferGeometry, BufferAttribute, ShaderMaterial, Mesh, Matrix4, Vector3, Vector4, DoubleSide } from 'three';
import { ENV, LIGHT, NOISE, PROJ, CORNER } from './glsl.js';
import { still } from './world.js';
export const NT = 16;
export function makeTower(U, machine) {
  const S = machine.tower.sections, od = z => { for (let i = 1; i < S.length; i++) if (z < S[i].z_m) { const f = (z - S[i - 1].z_m) / Math.max(1e-6, S[i].z_m - S[i - 1].z_m); return S[i - 1].od_m + f * (S[i].od_m - S[i - 1].od_m); } return S[S.length - 1].od_m; };
  const top = machine.geometry.tower_top_m, base = machine.geometry.tower_base_m, A = 72, pos = [], nor = [], idx = [], kind = [], turn = [];
  const lathe = (prof, k, seg = A) => { const o = pos.length / 3; prof.forEach(([r, z, nr = 1, nz = 0], j) => { for (let i = 0; i <= seg; i++) { const t = i / seg * Math.PI * 2; pos.push(Math.cos(t) * r, Math.sin(t) * r, z); nor.push(Math.cos(t) * nr, Math.sin(t) * nr, nz); kind.push(k); turn[kind.length - 1] = t; } if (j) for (let i = 0; i < seg; i++) { const a = o + (j - 1) * (seg + 1) + i, b = a + 1, c = a + seg + 1, d = c + 1; idx.push(a, b, c, b, d, c); } }); };
  const box = (cx, cy, cz, ax, ay, az, sx, sy, sz, k) => { const o = [cx, cy, cz], e = [[ax[0], ax[1], ax[2]], ay, az], s = [sx, sy, sz]; for (let f = 0; f < 3; f++) for (const g of [-1, 1]) { const u = (f + 1) % 3, v = (f + 2) % 3, b = pos.length / 3; for (const [p, q] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { for (let i = 0; i < 3; i++) pos.push(o[i] + e[f][i] * s[f] * g / 2 + e[u][i] * s[u] * p / 2 + e[v][i] * s[v] * q / 2); for (let i = 0; i < 3; i++) nor.push(e[f][i] * g); kind.push(k); } if (g > 0) idx.push(b, b + 1, b + 2, b, b + 2, b + 3); else idx.push(b, b + 2, b + 1, b, b + 3, b + 2); } };
  const prof = []; for (let z = -9; z < top; z += 4.5) prof.push([od(z) / 2, z]); prof.push([od(top) / 2, top]); lathe(prof, 0);
  const R = od(base) / 2, zp = base; lathe([[R, zp - .55, 0, -1], [R + 2.6, zp - .3, 0, -1], [R + 2.6, zp, 1, 0], [R + 2.6, zp, 0, 1], [R, zp, 0, 1]], 2, 48); // work platform
  for (let i = 0; i < 40; i++) { const t = i / 40 * 6.2832; box(Math.cos(t) * (R + 2.55), Math.sin(t) * (R + 2.55), zp + .6, [Math.cos(t), Math.sin(t), 0], [-Math.sin(t), Math.cos(t), 0], [0, 0, 1], .06, .06, 1.2, 1); }
  for (const h of [.55, 1.15]) lathe([[R + 2.52, zp + h - .03], [R + 2.52, zp + h + .03, 0, 1], [R + 2.6, zp + h + .03, 1, 0], [R + 2.6, zp + h - .03]], 1, 48);
  // boat landing: two fender tubes and a ladder on the lee quarter, and three cable tubes
  for (const [an, w, r] of [[-1.02, 0, .32], [-.70, 0, .32], [2.6, 0, .22], [2.78, 0, .22], [2.96, 0, .22]]) { const cx = Math.cos(an), cy = Math.sin(an), rr = 5 + (r > .3 ? 1.25 : .4), o = pos.length / 3; for (let j = 0; j < 2; j++) for (let i = 0; i <= 10; i++) { const t = i / 10 * 6.2832; pos.push(cx * rr + Math.cos(t) * r, cy * rr + Math.sin(t) * r, j ? (r > .3 ? 9 : 14.4) : -9); nor.push(Math.cos(t), Math.sin(t), 0); kind.push(1); } for (let i = 0; i < 10; i++) idx.push(o + i, o + i + 1, o + i + 11, o + i + 1, o + i + 12, o + i + 11); void w; }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3)); g.setAttribute('normal', new BufferAttribute(new Float32Array(nor), 3)); g.setAttribute('kind', new BufferAttribute(new Float32Array(kind), 1)); g.setAttribute('turn', new BufferAttribute(Float32Array.from(kind, (_, i) => turn[i] || 0), 1)); g.setIndex(idx);
  U.uTB = { value: Array.from({ length: NT }, () => new Vector3()) }; U.uBl = { value: Array.from({ length: 15 }, () => new Vector3()) }; U.uPaintZ = { value: new Vector4(30, 5, 0, 0) }; U.uFoot = { value: new Vector3(-99, 0, 0) }; // the water at the foot, a plane, for the level that draws the sea apart
  const m = new ShaderMaterial({ uniforms: U, side: DoubleSide, vertexShader: PROJ + CORNER + /* glsl */`
#ifdef LOW
    centroid varying vec3 vLo,vSp; varying float vA; attribute float turn;
#endif
    attribute float kind; uniform vec3 uTB[${NT}]; varying vec3 vP,vN,vL; varying float vK;
    void main(){ float f=clamp((position.z+30.)/${(top + 30).toFixed(3)},0.,1.)*${NT - 1}.; int i=int(min(floor(f),${NT - 2}.)); vec3 o=mix(uTB[i],uTB[i+1],f-float(i)); vL=position; vP=vec3(position.xy+o.xy,position.z); vN=normal; vK=kind; gl_Position=proj(vP);
#ifdef LOW
      vLo=corner(vP,normal,.42,.45,vSp).rgb; vA=turn;
#endif
    }`,
    fragmentShader: ENV + LIGHT + NOISE + /* glsl */`
    varying vec3 vP,vN,vL; varying float vK; uniform vec3 uBl[15]; uniform sampler2D uPaint; uniform vec4 uPaintZ; uniform float uHs;
#ifdef LOW
    uniform vec3 uFoot; centroid varying vec3 vLo,vSp; varying float vA;
    void main(){ float z=vL.z, an=vA; if((vK>.5&&vK<1.5&&z>${base.toFixed(2)})||vP.z<uFoot.x+dot(vP.xy,uFoot.yz)) discard; float arc=an*5., d=mod(${base.toFixed(2)}-z,32.35), gr=step(${base.toFixed(2)}-.02,z); vec4 n=texture2D(uNoise,vec2(arc*.31,z*.021)); vec3 alb=mix(vec3(.98,.55,.012),vec3(.52,.545,.545),gr); if(vK>1.5) alb=vec3(.17); else if(vK<.5){ alb*=.9+.18*n.b; alb=mix(alb,vec3(.17,.065,.02),clamp((n.a-.5)*3.,0.,1.)*max(1.-d/9.,0.)*gr*.5); alb*=1.-.4*clamp((.14-min(d,32.35-d))/.09,0.,1.)*gr; alb=mix(alb,vec3(.028,.040,.016),clamp((7.-z)/6.5,0.,1.)*.9);
        float ak=an-uPaintZ.z, py=(z-uPaintZ.x)/uPaintZ.y; if(py>-1.&&py<0.&&ak>0.&&ak<3.66519){ float px=(mod(ak,1.2217305)-.05236)/uPaintZ.w; vec4 pt=texture2D(uPaint,vec2(px,1.+py)); alb=mix(alb,pt.rgb/max(pt.a,.01),pt.a*.95*step(0.,px)*step(px,1.)); } }
      gl_FragColor=vec4(OUT(alb*.60*vLo+vSp+vec3(.095,.056,.002)*(1.-gr)*step(vK,1.5)*(.35+.65*clamp((z-1.)/8.,0.,1.))),1.); }
#else
    float shade(vec3 P){ float s=1.;
for(int b=0;b<3;b++) for(int i=0;i<4;i++){ vec3 A=uBl[b*5+i],B=uBl[b*5+i+1]; vec3 u=B-A, w=A-P; float a=dot(u,u),bb=dot(u,uSun),d=dot(u,w),e=dot(uSun,w); float den=a-bb*bb; float t=clamp((bb*e-d)/den,0.,1.); float k=dot(A+u*t-P,uSun); if(k<=0.) continue; float r=length(A+u*t-P-uSun*k); float hw=mix(2.1,.75,(float(i)+t)/4.); s*=1.-(1.-smoothstep(hw*.55,hw*.75+k*.02,r)); } return s; }
    void main(){ vec3 V=normalize(uCam-vP), N=normalize(vN); float z=vL.z, an=atan(vL.y,vL.x), R=length(vL.xy), arc=an*R; float base=${base.toFixed(2)};
      vec4 n1=texture2D(uNoise,vec2(arc*.10,z*.013)), n2=texture2D(uNoise,vec2(arc*.31,z*.021)+.4), n3=texture2D(uNoise,vec2(arc,z)*.53), n4=texture2D(uNoise,vec2(arc,z)*.07);
      vec3 grey=vec3(.52,.545,.545), yel=vec3(.98,.55,.012); float ye=step(z,base-.02); vec3 alb=mix(grey,yel,ye); float rough=.42;
      if(vK<.5){
        // rolled cans, 2.9 m each: a ground circumferential weld, one long seam per can, staggered
        float can=z/2.9, cid=floor(can), cz=(fract(can)-.5)*2.9, ed=1.45-abs(cz); float weld=smoothstep(.045,.012,ed); float seamA=(h21(vec2(cid,4.))-.5)*6.2832; float la=abs(mod(an-seamA+3.14159,6.28318)-3.14159)*R; float ls=smoothstep(.04,.01,la);
        N=normalize(N+vec3(0.,0.,1.)*weld*sign(cz)*.35*smoothstep(.0,.03,ed)); alb*=1.-.13*max(weld,ls); alb*=.96+.07*h21(vec2(cid,9.));
        // the plates are not perfectly round: long soft oil-canning in the reflections
        N=normalize(N+vec3(-sin(an),cos(an),0.)*(n4.r-.5)*.10+vec3(0.,0.,1.)*(n4.g-.5)*.07);
        // bolted flanges between tower sections weep
        float fl=0.; for(int k=0;k<4;k++){ float zf=base+float(k)*32.35; float d=zf-z; fl=max(fl,smoothstep(.16,.06,abs(d))); float ru=smoothstep(.52,.80,n2.a*.6+texture2D(uNoise,vec2(arc*.9,.3+float(k)*.21)).a*.5)*smoothstep(9.,0.,d)*step(0.,d); alb=mix(alb,vec3(.17,.065,.02),ru*.62); }
        alb*=1.-fl*.45;
        float run=smoothstep(.45,.85,n1.a*.55+n2.a*.55); alb=mix(alb,alb*vec3(.55,.56,.50),run*.6); vec4 st=texture2D(uNoise,vec2(arc*.95,z*.0095)+.17); alb*=1.-.38*smoothstep(.50,.72,st.a)*smoothstep(.2,.8,n1.a+.2); float wear=smoothstep(.60,.72,n3.a*.6+st.b*.5)*max(weld,ls); alb=mix(alb,vec3(.19,.08,.03),wear*.8);
        // splash zone: weed, salt, chalk
        float wt=smoothstep(6.5+n3.a*3.,.5,z); alb=mix(alb,vec3(.028,.040,.016)*(.5+n3.b),wt*.93); rough=mix(rough,.7,wt); float salt=smoothstep(.46,.74,n3.a*.7+n2.a*.4)*smoothstep(46.,10.,z); alb=mix(alb,vec3(.66,.66,.62),salt*.34); rough=mix(rough,.7,salt*.6);
        // paint: strokes and numbers left where the tip went by
        float a2=mod(an+6.28318,6.28318); float ak=a2-uPaintZ.z; vec2 pu=vec2((ak<0.||ak>3.66519?-1.:mod(ak,1.2217305)-.05236)/uPaintZ.w,1.+(z-uPaintZ.x)/uPaintZ.y); if(pu.x>0.&&pu.x<1.&&pu.y>0.&&pu.y<1.){ vec4 pt=texture2D(uPaint,pu); float wr=smoothstep(.0,.35,pt.a-(.22*n3.b+.1*n2.a)); alb=mix(alb,pt.rgb/max(pt.a,.01),wr*pt.a); rough=mix(rough,.2,wr); }
      } else if(vK<1.5){ alb=yel*vec3(.95,.9,1.); alb=mix(alb,vec3(.15,.06,.02),smoothstep(.55,.75,n3.a)*.6); float wt=smoothstep(4.5+n3.a*2.,.5,z); alb=mix(alb,vec3(.03,.04,.02),wt*.9);} else { alb=vec3(.20,.21,.21); rough=.6; float gr=step(.5,fract(vL.x*3.))*.4; alb*=.7+gr; }
      vec4 rv=texture2D(uNoise,vec2(arc*.9+n4.a*.3,z*.045+uT*.33)), r2=texture2D(uNoise,vec2(arc*3.1,z*.21+uT*.8)); float riv=smoothstep(.4,.8,rv.b+r2.b*.3); float nk=1./(1.+length(uCam-vP)*.02); vec3 T=vec3(-sin(an),cos(an),0.); vec3 Nw=normalize(N+(T*((rv.r-.5)*.5+(r2.r-.5)*.6)+vec3(0,0,1)*(r2.g-.5)*.2)*nk*(.22+riv*.7)); alb*=.78;
      float sh=dot(N,uSun)>0.?shade(vP):1.; vec3 c=lit(vP,Nw,V,alb,rough,0.,.5+.5*riv,sh,1.); c+=alb*max(ye,step(.5,vK)*step(vK,1.5))*vec3(.075,.078,.03);
      gl_FragColor=vec4(OUT(haze(c,vP)),1.); }
#endif
` });
  const mesh = still(new Mesh(g, m)); mesh.od = od; return mesh;
}

// Nacelle and hub in one buffer builder; colour and roughness per vertex
function builder() { const pos = [], nor = [], col = [], idx = []; const v = (p, n, c) => { pos.push(...p); nor.push(...n); col.push(...c); return pos.length / 3 - 1; };
  return { pos, nor, col, idx, v,
    lathe(ax, prof, c, seg = 40, phase = 0, O = [0, 0, 0]) { // ax: axis frame [axis, u, v]
      const [a, u, w] = ax, o = pos.length / 3; prof.forEach(([r, h], j) => { const q = prof[Math.min(prof.length - 1, j + 1)], p = prof[Math.max(0, j - 1)]; let dr = q[0] - p[0], dh = q[1] - p[1]; const l = Math.hypot(dr, dh) || 1; dr /= l; dh /= l; for (let i = 0; i <= seg; i++) { const t = phase + i / seg * 6.28318, cs = Math.cos(t), sn = Math.sin(t), e = [0, 1, 2].map(k => u[k] * cs + w[k] * sn); v([0, 1, 2].map(k => O[k] + a[k] * h + e[k] * r), [0, 1, 2].map(k => e[k] * dh - a[k] * dr), c); } if (j) for (let i = 0; i < seg; i++) { const A = o + (j - 1) * (seg + 1) + i, B = A + 1, C = A + seg + 1, D = C + 1; idx.push(A, B, C, B, D, C); } }); },
    box(c0, s, c, r = 0) { const [cx, cy, cz] = c0; void r; for (let f = 0; f < 3; f++) for (const g of [-1, 1]) { const u = (f + 1) % 3, w = (f + 2) % 3, ids = []; for (const [p, q] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const P = [cx, cy, cz], n = [0, 0, 0]; P[f] += s[f] * g / 2; P[u] += s[u] * p / 2; P[w] += s[w] * q / 2; n[f] = g; ids.push(v(P, n, c)); } idx.push(ids[0], ids[1], ids[2], ids[0], ids[2], ids[3]); } },
    hull(x0, x1, w, h, zc, c, n = 5) { // superellipse hull along x with pulled-in ends
      const J = 16, I = 56, o = pos.length / 3; for (let j = 0; j <= J; j++) { const f = j / J, x = x0 + (x1 - x0) * f, k = Math.pow(1 - Math.pow(Math.abs(f * 2 - 1), 9), 1 / 3) * .16 + .84, e = f < .5 ? -1 : 1, tilt = Math.pow(Math.abs(f * 2 - 1), 10); for (let i = 0; i <= I; i++) { const t = i / I * 6.28318, cs = Math.cos(t), sn = Math.sin(t), y = Math.sign(cs) * Math.pow(Math.abs(cs), 2 / n) * w / 2 * k, z = Math.sign(sn) * Math.pow(Math.abs(sn), 2 / n) * h / 2 * k; const ny = Math.sign(cs) * Math.pow(Math.abs(cs), 2 - 2 / n), nz = Math.sign(sn) * Math.pow(Math.abs(sn), 2 - 2 / n), l = Math.hypot(ny, nz, tilt); v([x, y, zc + z], [e * tilt / l, ny / l, nz / l], c); } if (j) for (let i = 0; i < I; i++) { const A = o + (j - 1) * (I + 1) + i, B = A + 1, C = A + I + 1, D = C + 1; idx.push(A, B, C, B, D, C); } }
      for (const [j, nx] of [[0, -1], [J, 1]]) { const b = o + j * (I + 1), ce = v([j ? x1 : x0, 0, zc], [nx, 0, 0], c); const r = []; for (let i = 0; i <= I; i++) r.push(v(pos.slice((b + i) * 3, (b + i) * 3 + 3), [nx, 0, 0], c)); for (let i = 0; i < I; i++) idx.push(ce, r[i], r[i + 1]); } },
    mesh(mat) { const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3)); g.setAttribute('normal', new BufferAttribute(new Float32Array(nor), 3)); g.setAttribute('col', new BufferAttribute(new Float32Array(col), 4)); g.setIndex(idx); return still(new Mesh(g, mat)); } }; }
export function makeHead(U, machine) {
  const mat = new ShaderMaterial({ uniforms: U, side: DoubleSide, vertexShader: PROJ + `attribute vec4 col; varying vec3 vP,vN,vL; varying vec4 vC; void main(){ vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vL=position; vN=mat3(modelMatrix)*normal; vC=col; gl_Position=proj(vP); }`,
    fragmentShader: ENV + LIGHT + NOISE + /* glsl */`varying vec3 vP,vN,vL; varying vec4 vC; uniform vec4 uBeacon;
    void main(){ vec3 V=normalize(uCam-vP),N=normalize(vN); if(!gl_FrontFacing) N=-N; if(vC.a>1.5){ gl_FragColor=vec4(OUT(vC.rgb*(vC.a>2.5?uBeacon.w*.16:1.)),1.); return; }
      vec4 n=texture2D(uNoise,vL.xz*vec2(.13,.05)+vL.y*.1), n2=texture2D(uNoise,vec2(vL.x*.5+vL.y*.5,vL.z*.05)); vec3 alb=vC.rgb; float up=clamp(N.z,0.,1.); alb=mix(alb,alb*vec3(.52,.50,.44),smoothstep(.45,.8,n2.a)*.5*(1.-up*.5)); alb*=.86+.24*n.a;
      vec3 Nw=normalize(N+vec3(n2.rg-.5,n.r-.5)*.12); vec3 c=lit(vP,Nw,V,alb*.82,vC.a,0.,.8,1.,1.); vec3 lb=uBeacon.xyz-vP; c+=alb*vec3(1.,.05,.02)*uBeacon.w*max(dot(N,normalize(lb)),0.)/(dot(lb,lb)+.3); gl_FragColor=vec4(OUT(haze(c,vP)),1.); }` });
  const G = machine.geometry, X = [[1, 0, 0], [0, 1, 0], [0, 0, 1]], white = [.62, .64, .63, .38], grey = [.30, .32, .33, .5], dark = [.05, .055, .06, .6], org = [.80, .20, .02, .45], yel = [.75, .42, .02, .5];
  const rg = machine.generator.radius_m + .25, hr = G.hub_radius_m;
  const n = builder(); n.lathe(X, [[3.4, 2.3], [rg - .3, 2.5], [rg, 2.8], [rg, 3.6], [rg + .1, 3.62], [rg + .1, 3.75], [rg, 3.77], [rg, 5.4], [rg - .25, 5.7], [3.9, 5.9]], white, 64);
   n.hull(5.7, 21.5, 9.8, 9.4, .55, white, 6); n.box([13.2, 0, 5.35], [9.6, 6.4, .18], grey); // hoist deck
  for (const y of [-3.2, 3.2]) { for (const h of [.6, 1.2]) n.box([13.2, y, 5.4 + h], [9.6, .07, .07], org); for (let i = 0; i <= 8; i++) n.box([8.4 + i * 1.2, y, 6.0], [.07, .07, 1.25], org); }
  for (const h of [.6, 1.2]) n.box([8.4, 0, 5.4 + h], [.07, 6.4, .07], org);
  n.box([20.2, 0, 6.6], [1.1, 9.0, 2.9], grey); for (let i = 0; i < 9; i++) n.box([19.6, -4 + i, 6.6], [.12, .82, 2.5], dark); // radiators across the wind
  for (const y of [-3.9, 3.9]) { n.box([18.6, y, 7.6], [.09, .09, 4.2], grey); n.box([18.6, y, 9.6], [.5, .06, .06], grey); }
  n.box([18.6, 0, 8.4], [.4, .4, .5], [1, .045, .02, 3]); n.box([18.6, 0, 7.3], [.16, .16, 1.9], grey); n.box([7.2, 0, 5.5], [1.0, 1.0, .12], dark);
  n.box([13.2, 4.93, .9], [6.5, .04, .07], [.2, .21, .22, .5]); n.box([13.2, -4.93, .9], [6.5, .04, .07], [.2, .21, .22, .5]);
  const h = builder(); h.lathe(X, [[0, -5.2], [.8, -5.12], [1.7, -4.75], [2.6, -3.95], [3.35, -2.8], [3.8, -1.4], [3.95, 0], [3.9, 1.5], [3.6, 2.35], [3.2, 2.4]], white, 48);
  const cone = G.cone_deg * Math.PI / 180; for (let b = 0; b < 3; b++) { const t = b * 2.0944, r = [-Math.sin(cone), -Math.sin(t) * Math.cos(cone), Math.cos(t) * Math.cos(cone)], u = [0, Math.cos(t), Math.sin(t)], w = [r[1] * u[2] - r[2] * u[1], r[2] * u[0] - r[0] * u[2], r[0] * u[1] - r[1] * u[0]]; h.lathe([r, u, w], [[2.95, 1.6], [2.95, hr - .5], [2.86, hr - .35], [2.86, hr - .12], [2.78, hr + .1]], white, 40); h.lathe([r, u, w], [[2.72, hr - .1], [2.72, hr + .16], [2.62, hr + .2]], dark, 40); }
  const nacelle = n.mesh(mat), hub = h.mesh(mat), out = { nacelle, hub, cad: false };
  // the designers' own bodies, once they are unpacked: only what can be seen from outside
  const FIN = { laminate_gelcoat: [.66, .675, .665, .30], galvanised: [.40, .42, .43, .5], paint_marine: [.72, .19, .02, .42], cast_paint: [.50, .52, .53, .45], rubber: [.03, .03, .032, .8], machined: [.45, .46, .47, .3] };
  out.useCad = (nac, rot) => { const take = (root, names) => { root.updateMatrixWorld(true); const P = [], N = [], C = [], I = [], v = new Vector3(), M = new Matrix4(); root.traverse(o => { if (!o.isMesh) return; let q = o, hit = null; while (q && !hit) { if (names.test(q.name || '')) hit = q; q = q.parent; } if (!hit) return; const g = o.geometry; if (!g.getAttribute('normal')) g.computeVertexNormals(); const p = g.getAttribute('position'), nn = g.getAttribute('normal'), cnt = o.isInstancedMesh ? o.count : 1, fin = (hit.userData && hit.userData.finish) || (o.userData && o.userData.finish) || 'laminate_gelcoat', c = /^rotor_(rim|plate)$/.test(hit.name) ? [.60, .62, .615, .36] : FIN[fin] || FIN.cast_paint;
      for (let k = 0; k < cnt; k++) { M.copy(o.matrixWorld); if (o.isInstancedMesh) { const m2 = new Matrix4(); o.getMatrixAt(k, m2); M.multiply(m2); } const b = P.length / 3; for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(M); P.push(v.x, v.y, v.z); v.fromBufferAttribute(nn, i).transformDirection(M); N.push(v.x, v.y, v.z); C.push(...c); } if (g.index) for (let i = 0; i < g.index.count; i++) I.push(b + g.index.getX(i)); else for (let i = 0; i < p.count; i++) I.push(b + i); } });
      const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(P), 3)); g.setAttribute('normal', new BufferAttribute(new Float32Array(N), 3)); g.setAttribute('col', new BufferAttribute(new Float32Array(C), 4)); g.setIndex(I); return I.length ? g : null; };
    const a = take(nac, /^(cover|helihoist_deck|helihoist_rails|roof_cooler|lightning_rods|rotor_rim|rotor_plate|stator_frame|front_cover)$/), b = take(rot, /^(spinner|spinner_collar_[123])$/); if (!a || !b) throw new Error('no bodies found'); nacelle.geometry.dispose(); hub.geometry.dispose(); nacelle.geometry = a; hub.geometry = b; out.cad = true; a.computeBoundingBox(); out.box = a.boundingBox; };
  return out;
}
