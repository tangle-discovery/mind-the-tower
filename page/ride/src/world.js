import { BufferGeometry, BufferAttribute, InstancedBufferGeometry, InstancedBufferAttribute, ShaderMaterial, Mesh, DataTexture, RGBAFormat, FloatType, NearestFilter, DoubleSide, Vector3, Vector4, CanvasTexture, AdditiveBlending, NormalBlending, LinearFilter, LinearMipmapLinearFilter, SRGBColorSpace, NoColorSpace, ClampToEdgeWrapping } from 'three';
import { ENV, LIGHT, NOISE, PROJ, CORNER } from './glsl.js';
const lerp = (a, b, t) => a + (b - a) * t;
export const at = (arr, x) => { const n = arr.length, f = Math.min(1, Math.max(0, x)) * (n - 1), i = Math.min(n - 2, Math.floor(f)); return lerp(arr[i], arr[i + 1], f - i); };
export const geo = (attrs, index) => { const g = new BufferGeometry(); for (const [k, [a, n]] of Object.entries(attrs)) g.setAttribute(k, new BufferAttribute(a instanceof Float32Array ? a : new Float32Array(a), n)); if (index) g.setIndex(index); return g; };
export const still = m => { m.frustumCulled = false; m.matrixAutoUpdate = false; return m; };

export const NW = 14; // waves of the model that move the water's surface; the rest is chop, drawn from a tile (sea.js)

/* ---------- the blades: lofted from the published chord, prebend, thickness and airfoils ---------- */
export const NF = 40; // frames along the span handed to the card each frame
const M = 30; // points per side
function sections(machine, airfoils) {
  const re = {}; for (const k in airfoils) { const [x, y] = airfoils[k].xy; let le = 0; for (let i = 0; i < x.length; i++) if (x[i] < x[le]) le = i; const up = [], lo = []; for (let i = le; i >= 0; i--) up.push([x[i], y[i]]); for (let i = le; i < x.length; i++) lo.push([x[i], y[i]]); if (lo.length < 3) for (let i = up.length - 1; i >= 0; i--) lo.unshift([up[i][0], -up[i][1]]);
    const s = (c, X) => { let i = 1; while (i < c.length - 1 && c[i][0] < X) i++; const d = c[i][0] - c[i - 1][0]; return d < 1e-9 ? c[i][1] : lerp(c[i - 1][1], c[i][1], Math.min(1, Math.max(0, (X - c[i - 1][0]) / d))); };
    re[k] = { th: airfoils[k].rthick, up: [], lo: [] }; for (let i = 0; i <= M; i++) { const xx = i / M, Xc = xx * xx * (1.6 - .6 * xx); re[k].up.push(s(up, Xc)); re[k].lo.push(s(lo, Xc)); } }
  const byTh = Object.values(re).sort((a, b) => a.th - b.th);
  return th => { let i = 1; while (i < byTh.length - 1 && byTh[i].th < th) i++; const a = byTh[i - 1], b = byTh[i], f = Math.min(1, Math.max(0, (th - a.th) / (b.th - a.th))); return { up: a.up.map((v, j) => lerp(v, b.up[j], f)), lo: a.lo.map((v, j) => lerp(v, b.lo[j], f)) }; };
}
export function makeBlades(U, machine, airfoils) {
  const B = machine.blade, L = machine.geometry.blade_length_m, sec = sections(machine, airfoils), spans = [];
  for (let i = 0; i < 44; i++) spans.push(i / 44 * .93); for (let i = 0; i < 12; i++) spans.push(.93 + i / 12 * .05); for (let i = 0; i <= 14; i++) spans.push(.98 + .02 * (1 - (1 - i / 14) ** 1.7));
  const pos = [], uv = [], idx = [], W = 2 * M + 2, chordAt = s => s <= .98 ? at(B.chord_m, s) : lerp(.26, at(B.chord_m, .98), Math.sqrt(Math.max(0, 1 - ((s - .98) / .02) ** 2.3)));
  spans.forEach((s, j) => { const c = chordAt(s), off = s <= .98 ? at(B.pitch_axis_offset_m, s) : at(B.pitch_axis_offset_m, .98) * lerp(1, c / at(B.chord_m, .98), .9), e = sec(at(B.rthick, s)); const thk = s > .98 ? c : c; let arcU = [0], arcL = [0];
    for (let i = 1; i <= M; i++) { const X = i => { const x = i / M; return x * x * (1.6 - .6 * x) * c; }; arcU.push(arcU[i - 1] + Math.hypot(X(i) - X(i - 1), (e.up[i] - e.up[i - 1]) * c)); arcL.push(arcL[i - 1] + Math.hypot(X(i) - X(i - 1), (e.lo[i] - e.lo[i - 1]) * c)); }
    for (let i = 0; i < W; i++) { const up = i <= M, k = up ? M - i : i - M - 1, x = k / M, X = x * x * (1.6 - .6 * x); pos.push(X * c - off, up ? Math.max(e.up[k] * thk, k === M ? .0025 : -9) : Math.min(e.lo[k] * thk, k === M ? -.0025 : 9), s); uv.push(up ? arcU[k] : -arcL[k], X, c); }
    if (j) for (let i = 0; i < W - 1; i++) { if (i === M) continue; const a = (j - 1) * W + i, b = a + 1, d = a + W, f = d + 1; idx.push(a, b, d, b, f, d); } if (j) { const a = (j - 1) * W + W - 1, b = (j - 1) * W, d = a + W, f = b + W; idx.push(a, b, d, b, f, d); } });
  // tip cap
  const base = (spans.length - 1) * W; for (let i = 0; i < M; i++) idx.push(base + i, base + i + 1, base + W - 1 - i, base + i + 1, base + W - 2 - i, base + W - 1 - i);
  const g0 = geo({ position: [pos, 3], uv3: [uv, 3] }, idx); g0.computeVertexNormals(); // local normals, z stretched later
  { // recompute normals with span in metres
    const p2 = new Float32Array(pos); for (let i = 2; i < p2.length; i += 3) p2[i] *= L; const t = geo({ position: [p2, 3] }, idx); t.computeVertexNormals(); const nn = t.getAttribute('normal').array; for (let j = 0; j < spans.length; j++) { const A = (j * W + M) * 3, B = A + 3, m = [0, 1, 2].map(k => nn[A + k] + nn[B + k]), l = Math.hypot(...m); for (let k = 0; k < 3; k++) nn[A + k] = nn[B + k] = m[k] / l; const u = j * W * 3, u1 = u + 3, v = (j * W + W - 1) * 3, v1 = v - 3; for (let k = 0; k < 3; k++) { nn[u + k] = nn[u1 + k]; nn[v + k] = nn[v1 + k]; } } g0.setAttribute('normal', t.getAttribute('normal')); }
  const g = new InstancedBufferGeometry(); g.index = g0.index; for (const k of ['position', 'uv3', 'normal']) g.setAttribute(k, g0.getAttribute(k)); g.setAttribute('ib', new InstancedBufferAttribute(new Float32Array([0, 1, 2, 3]), 1)); g.instanceCount = 4;
  const data = new Float32Array(NF * 16 * 4), tex = new DataTexture(data, NF, 16, RGBAFormat, FloatType); tex.minFilter = tex.magFilter = NearestFilter; tex.needsUpdate = true;
  U.uFrames = { value: tex }; U.uCut = { value: new Vector4(-1, 2, 0, 0) }; U.uL = { value: L }; U.uTw = { value: new Vector3(0, 0, 5) };
  const m = new ShaderMaterial({ uniforms: U, side: DoubleSide, vertexShader: PROJ + CORNER + /* glsl */`
#ifdef LOW
    centroid varying vec4 vLo; centroid varying vec4 vSp; uniform float uPx;
#endif
    attribute vec3 uv3; attribute float ib; uniform sampler2D uFrames; uniform float uL; varying vec3 vP,vN,vT,vCh; varying vec4 vS; varying float vB;
    vec3 fr(float r,float s){ float f=clamp(s,0.,1.)*${NF - 1}.; float i=min(floor(f),${NF - 2}.); int y=int(ib)*4+int(r); return mix(texelFetch(uFrames,ivec2(int(i),y),0).xyz,texelFetch(uFrames,ivec2(int(i)+1,y),0).xyz,f-i); }
    void main(){ float s=position.z; vec3 P=fr(0.,s), T=normalize(fr(1.,s)), C=normalize(fr(2.,s)), N=normalize(fr(3.,s));
      vP=P+C*position.x+N*position.y; vN=normalize(C*normal.x+N*normal.y+T*normal.z); vT=T; vCh=C; vS=vec4(s*uL,uv3); vB=ib; gl_Position=proj(vP);
#ifdef LOW
      vec3 sp; vLo=corner(vP,vN,.30,.62,sp); float ch=uv3.z, X=uv3.y; vLo.w*=max(dot(-vN,uSun),0.)*smoothstep(2.6,1.2,ch)*smoothstep(.50,.74,X)*(1.-smoothstep(.93,.985,X))*.17; vSp=vec4(sp,distance(uCam,vP)*uPx);
#endif
    }`,
    fragmentShader: ENV + LIGHT + NOISE + /* glsl */`
    varying vec3 vP,vN,vT,vCh; varying vec4 vS; varying float vB; uniform vec4 uCut; uniform float uL; uniform sampler2D uMarks; uniform vec4 uBeacon;
    uniform float uPx; uniform vec3 uTw;
    float gau(float x,float w){ return exp(-x*x/(w*w)); }
    float ln(float d,float w,float px){ float e=max(w,px); return (1.-smoothstep(e*.5,e*1.2,abs(d)))*w/e; } // a line that thins honestly with distance
#ifdef LOW
    centroid varying vec4 vLo; centroid varying vec4 vSp;
    void main(){ float s=vS.x, arc=vS.y, X=vS.z, ch=vS.w, tipd=uL-s; if(uCut.x>=0.){ float c0=s/uL-uCut.y; if(vB>2.5?c0<0.:(abs(vB-uCut.x)<.5&&c0>0.)) discard; } else if(vB>2.5) discard;
      vec4 mid=texture2D(uNoise,vec2(arc*.21,s*.03)+vB*.11); float q=tipd/6., aw=vSp.w/6.+.004, band=clamp((1.+aw-q)/(2.*aw),0.,1.)+clamp((q-2.+aw)/(2.*aw),0.,1.)*clamp((3.+aw-q)/(2.*aw),0.,1.); vec3 alb=mix(vec3(.68,.695,.68),vec3(.62,.055,.016),band)*(.90+.14*mid.a)*(1.-.25*clamp(1.-(1.-X)*ch/.16,0.,1.));
      if(arc>0.&&tipd>6.35&&tipd<10.35&&(vB<.5||vB>2.5)){ vec4 mk=texture2D(uMarks,vec2(1.-(X*ch-.34),(tipd-6.35)/4.)); alb=mix(alb,mk.rgb/max(mk.a,.01),mk.a*.9*step(abs(X*ch-.84),.5)); }
      gl_FragColor=vec4(OUT(min(alb*(.8*vLo.rgb+uSunCol*vLo.w*mix(vec3(.24),vec3(1.25,.60,.30),band))+vSp.rgb,vec3(2.2))),1.); }
#else
    void main(){ float s=vS.x, arc=vS.y, X=vS.z, ch=vS.w, tipd=uL-s, aa=abs(arc), dist=length(uCam-vP), px=dist*uPx; vec3 V=(uCam-vP)/dist; vec3 N=normalize(vN); if(dot(N,V)<0.) N=-N; vec3 Ng=N; float suct=arc>0.?1.:0.;
      float rag=(texture2D(uNoise,vec2(X*1.7,vB*.3)).b-.4)*.045+(texture2D(uNoise,vec2(X*9.,.2)).a-.5)*.02, cutS=uCut.y+rag;
      if(vB>2.5){ if(uCut.x<0.||s/uL<cutS) discard; } else if(abs(vB-uCut.x)<.5&&s/uL>cutS) discard;
      vec4 big=texture2D(uNoise,vec2(arc*.055,s*.011)+vB*.37), mid=texture2D(uNoise,vec2(arc*.21,s*.05)+vB*.11), fine=texture2D(uNoise,vec2(arc,s)*.9);
      // white gelcoat; red, white, red bands of six metres from the tip, edges masked by hand
      float e=(mid.a-.5)*.05+(fine.a-.5)*.012, q=(tipd+e)/6., aw=px/6.+.0008, band=(1.-smoothstep(1.-aw,1.+aw,q))+smoothstep(2.-aw,2.+aw,q)*(1.-smoothstep(3.-aw,3.+aw,q));
      vec3 gel=vec3(.70,.715,.70), red=vec3(.62,.055,.016); vec3 alb=mix(gel,red,band); float rough=.30, metal=0.;
      alb*=.965+.07*big.a; alb=mix(alb,vec3(dot(alb,vec3(.33)))+.02,band*.10*smoothstep(.45,.7,mid.a)); // red chalks first
      // the mould shows: the skin sinks a hair at the two edges of the spar cap, and prints a slow wave between
      float d1=(X-.165)*ch, d2=(X-.50)*ch; float bump=(d1/.05)*gau(d1,.05)*.020-(d2/.06)*gau(d2,.06)*.024; bump+=(big.r-.5)*.030; N=normalize(N+vCh*bump+vT*((big.g-.5)*.020));
      // bonded trailing edge: a thin line of paste, and the last hand's width a little dirty
      float te=(1.-X)*ch; alb*=1.-.45*ln(te-.055,.004,px); alb=mix(alb,alb*vec3(.72,.70,.65),smoothstep(.16,.0,te)*.5);
      // a grey film that thickens towards the trailing edge, drawn outward and barely there
      float film=texture2D(uNoise,vec2(arc*.75+big.a*.2,s*.0045+vB*.3)).a; alb=mix(alb,alb*vec3(.70,.685,.63),smoothstep(.38,.72,film)*(.22+.78*smoothstep(.30,1.,X))*.95);
      // leading edge shell on the outer 35 metres: satin, a hand wide, its step holding a little dirt
      float lep=smoothstep(81.8,82.2,s), lw=.165; float inL=(1.-smoothstep(lw-.002-px,lw+px,aa))*lep; rough=mix(rough,.46,inL); alb=mix(alb,alb*vec3(.93,.94,.93),inL); alb*=1.-.40*ln(aa-lw,.004,px)*lep; alb*=1.-.16*gau(max(aa-lw,0.),.05)*step(lw,aa)*lep*smoothstep(.35,.7,texture2D(uNoise,vec2(s*.31,.4)).a);
      // rain has eaten the last metres: pits, then gouges, then bare laminate, thinning out inboard
      float bite=smoothstep(uL-26.,uL-1.,s), ero=bite*gau(aa,.050+.095*bite); if(ero>.02){ vec4 p1=texture2D(uNoise,vec2(arc*5.1,s*4.3)), p2=texture2D(uNoise,vec2(arc*1.7,s*1.1)+.3); float pit=smoothstep(.70,.62,1.-p1.a+.0)*0.+smoothstep(.62,.70,p1.a+ero*.10)*smoothstep(.05,.3,ero), gou=smoothstep(.60,.68,p2.a+ero*.17-.03)*smoothstep(.15,.5,ero), lam=smoothstep(.62,.74,p2.a*.6+p1.a*.3+ero*.22)*smoothstep(.45,.9,ero);
        alb=mix(alb,vec3(.17,.17,.155),pit*.8); alb=mix(alb,vec3(.42,.41,.36),gou*.8); alb=mix(alb,vec3(.23,.215,.12)*(.75+.5*p1.b),lam); rough=mix(rough,.75,max(gou,lam)); N=normalize(N+vCh*(p1.r-.5)*max(pit,lam)*.9+vT*(p1.g-.5)*max(pit,lam)*.9); }
      // where the strap of the tip line rubbed when they hung me: two worn bands across the chord, scratched the way the rope ran
      { float sc=0.; for(int k=0;k<2;k++){ float d=tipd-(k==0?4.35:4.95)+.05*sin(arc*2.3+float(k)); vec4 q1=texture2D(uNoise,vec2(arc*.45+float(k)*.3,d*2.6)); sc+=gau(d,.13)*smoothstep(.44,.66,q1.a); } sc=min(sc,1.); alb=mix(alb,mix(alb*.55,vec3(.36,.35,.33),.45),sc*.75); rough=mix(rough,.62,sc); }
      // salt and insects behind the leading edge
      float salt=smoothstep(.52,.72,mid.a*.55+fine.a*.45)*smoothstep(.9,.1,X); alb=mix(alb,vec3(.66,.67,.66),salt*.10*(1.-band*.4)); float bug=smoothstep(.785,.80,texture2D(uNoise,vec2(arc*1.3,s*1.3)).a)*gau(aa-.12,.16)*(1.-smoothstep(.01,.03,px)); alb=mix(alb,vec3(.09,.07,.05),bug*.7);
      // lightning receptors: bare aluminium in the skin, a scorch thrown outward
      for(int k=0;k<4;k++){ vec2 rc=vec2(aa-(k==0?.50:.62),tipd-(k==0?1.3:k==1?3.1:k==2?5.6:8.3)); float rd=length(rc); float disc=1.-smoothstep(.062-px*.5,.062+px*.5,rd); alb*=1.-.6*ln(rd-.070,.010,px); float out1=max(-rc.y,0.), sc=gau(rc.x,.030+out1*.05)*step(rc.y,0.)*exp(-out1*1.1); alb*=1.-.66*sc*(1.-disc)*(.45+.55*fine.a); alb=mix(alb,vec3(.60,.60,.585),disc); metal=mix(metal,1.,disc); rough=mix(rough,.34,disc); }
      // drain hole near the tip, and what comes out of it at seven and a half g
      { vec2 dh=vec2(te-.21,tipd-2.9); float o=max(-dh.y,0.); alb=mix(alb,vec3(.012),(1.-smoothstep(.012,.016+px,length(dh)))*(1.-suct*0.)); float w=gau(dh.x+.02*sin(o*3.),.012+o*.012)*step(dh.y,0.)*(1.-smoothstep(1.6,2.9,o)); alb=mix(alb,alb*vec3(.22,.18,.13),w*.75*(.55+.45*mid.a)); rough=mix(rough,.16,w); }
      // a sanded and refinished patch, as after every season
      { vec2 pb=abs(vec2(aa-.95,tipd-11.0))-vec2(.32,.62)+.10; float pd=length(max(pb,0.))+min(max(pb.x,pb.y),0.)-.10+(mid.a-.5)*.03; float pt=(1.-smoothstep(-.01,.012,pd))*suct; alb=mix(alb,vec3(.755,.76,.735),pt*.8); rough=mix(rough,.42,pt); alb*=1.-.10*ln(pd,.010,px)*suct; }
      // vortex generators: pairs of fins a few centimetres high, suction side, inner third only
      if(suct>.5&&s>9.&&s<39.){ float c0=abs(X-.36)*ch, per=fract(s/.20), a=max(ln(per*.20-.06+(X-.36)*ch*.35,.006,px),ln(per*.20-.13-(X-.36)*ch*.35,.006,px))*(1.-smoothstep(.035,.04+px,c0)); alb=mix(alb,vec3(.16,.17,.18),a*.8); }
      // oil past the pitch bearing seal
      float oil=smoothstep(15.,0.,s)*smoothstep(.46,.72,texture2D(uNoise,vec2(arc*.42+vB*.4,s*.018)).a+.14*smoothstep(8.,0.,s)); alb=mix(alb,vec3(.045,.032,.018),oil*.8); rough=mix(rough,.12,oil);
      // what the crew wrote, and what this ride writes
      if(suct>.5&&(vB<.5||vB>2.5)){ vec2 mu=vec2(1.-(X*ch-.34)/1.0,(tipd-6.35)/4.0); if(mu.x>0.&&mu.x<1.&&mu.y>0.&&mu.y<1.){ vec4 mk=texture2D(uMarks,mu); alb=mix(alb,mk.rgb/max(mk.a,.01),mk.a*(.78+.2*fine.a)); } }
      // the water: a film, and a few rivulets that wander outward
      float ra=arc+.05*sin(s*.83+arc*2.)+.022*sin(s*2.7+arc*6.)+(mid.a-.5)*.30, rc0=floor(ra/.33), rh=h21(vec2(rc0,vB+3.)), rx=(fract(ra/.33)-.5)*.33+(rh-.5)*.18, seg=fract(s*mix(.16,.38,rh)-uT*(.5+.9*rh)+rh*7.), rw=(.0022+.0030*fract(rh*9.))*mix(.5,1.5,seg); float pa=max(px,fwidth(arc)); float run=step(.45,rh)*smoothstep(.25,.95,seg)*(1.-smoothstep(.96,1.,seg)); float rk=run*rw/max(rw,pa*.7)*smoothstep(.10,.02,pa); float rd=rx/max(rw,pa*.7); float drop=exp(-rd*rd); N=normalize(N+vCh*rd*drop*rk*.45); alb*=.92-.08*drop*rk; { vec2 pe=texture2D(uNoise,vec2(arc,s)*2.7).rg-.5, pf=texture2D(uNoise,vec2(s,arc)*.62).rg-.5; float ph=1./(1.+px*220.); N=normalize(N+(vCh*pe.x+vT*pe.y)*.085*ph+(vCh*pf.x+vT*pf.y)*.060); } float mk2=1./(1.+dist*.16); vec2 mic=texture2D(uNoise,vec2(arc*1.3,s*.21-uT*.55)).rg-.5; N=normalize(N+(vCh*mic.x*.055+vT*mic.y*.02)*mk2);
      float wet=(.62+.38*drop*rk)*(1.-.45*band*smoothstep(.45,.7,X)); if(te<.0009){ wet=0.; rough=.8; alb*=.6; }
      // the tower takes the sun away for a moment on the way in
      vec2 tw=vP.xy-uTw.xy; float along=-dot(tw,normalize(uSun.xy)), off=abs(tw.x*uSun.y-tw.y*uSun.x)/length(uSun.xy); float shz=vP.z+along*uSun.z/length(uSun.xy); float sh=1.-step(0.,along)*(1.-smoothstep(uTw.z-.25,uTw.z+.25+along*.012,off))*step(shz,146.);
      vec3 c=lit(vP,N,V,alb,rough,metal,wet,sh,1.); c+=uSunCol*drop*rk*rk*(.012+.075*pow(max(dot(-V,uSun),0.),3.))*(.12+.88*smoothstep(.50,.78,texture2D(uNoise,vec2(rh*3.,s*.19-uT*.21)).a)); // every rivulet is a small lens to the light behind
      float thin=smoothstep(2.6,1.2,ch)*smoothstep(.50,.78,X+(mid.a-.5)*.10)*(1.-smoothstep(.93,.985,X))*(.62+.55*film+.35*(fine.a-.5))*(1.-.22*ln(fract(s/1.25)*1.25-.6,.012,px)); c+=uSunCol*alb*mix(vec3(.24),vec3(1.45,.52,.24),band)*max(dot(-Ng,uSun),0.)*thin*.24*sh; { float gz=1.-max(dot(N,V),0.); c+=uSunCol*pow(gz,6.)*pow(max(dot(-V,uSun),0.),4.)*.55*wet; }
      vec3 lb=uBeacon.xyz-vP; float ld=dot(lb,lb); c+=alb*vec3(1.,.05,.02)*uBeacon.w*max(dot(N,normalize(lb)),0.)/ld; c=min(c,vec3(2.2));
      gl_FragColor=vec4(haze(c,vP),1.); }
#endif
` });
  const mesh = still(new Mesh(g, m)); mesh.frameData = data; mesh.frameTex = tex; mesh.chordAt = chordAt; return mesh;
}
