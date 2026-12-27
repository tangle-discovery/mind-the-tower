// The water. Its long waves are the model's own, corner by corner; on them lies 64 metres of short storm chop, two sizes of it running with the wind at the speed such waves have, and foam: where crests fold, and torn out in lines along the wind.
import { ShaderMaterial, Mesh, DoubleSide, Vector4 } from 'three';
import { ENV, PROJ } from './glsl.js'; import { geo, still, NW } from './world.js';
// the short waves: lengths from 32 metres down to 0.7, heights from the tail of the spectrum (falls with the third power of the wave number), directions spread about the wind
export function chopWaves() { let s = 77; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, out = []; for (let i = 0; i < 56; i++) { const n = 2 * Math.pow(46, (i + r()) / 56), t = (r() + r() + r() - 1.5) * 1.15; let x = Math.round(n * Math.cos(t)), y = Math.round(n * Math.sin(t)); if (!x && !y) x = 2; const k = Math.hypot(x, y) * 2 * Math.PI / 64; out.push(new Vector4(x, y, .034 / k * (k < .35 ? k / .35 : 1), r() * 6.2832)); } return out; }
export function makeSea(U, poor) {
  const A = poor ? 84 : 144, R = poor ? 54 : 80, G = poor ? 1.168 : 1.110, pos = [], idx = [];
  for (let j = 0; j <= R; j++) { const r = j === 0 ? 0 : 4 * Math.pow(G, j - 1) + j * 1.2; for (let i = 0; i < A; i++) { const t = (i + (j & 1) * .5) / A * Math.PI * 2; pos.push(Math.cos(t), Math.sin(t), r); } }
  for (let j = 0; j < R; j++) for (let i = 0; i < A; i++) { const a = j * A + i, b = j * A + (i + 1) % A, c = a + A, d = b + A; idx.push(a, c, b, b, c, d); }
  const m = new ShaderMaterial({ uniforms: U, side: DoubleSide, vertexShader: PROJ + /* glsl */`
    #define NW ${NW}
    uniform vec3 uCam; uniform vec4 uW[NW]; uniform vec4 uGrid; uniform sampler2D uGust; varying vec3 vP; varying vec3 vN; varying float vC; varying float vG;
    void main(){ vec2 p=uCam.xy+position.xy*position.z; float h=0.; vec2 s=vec2(0.), chop=vec2(0.); float fade=1.-smoothstep(900.,3200.,position.z);
      if(fade>0.) for(int i=0;i<NW;i++){ vec4 w=uW[i]; float ph=w.y*p.x+w.z*p.y+w.w, c=cos(ph), sn=sin(ph); h+=w.x*c; s-=w.x*w.yz*sn; chop-=normalize(w.yz)*w.x*sn*.8; }
      vC=h; vN=normalize(vec3(-s*fade,1.)); vP=vec3(p+chop*fade,h*fade); vG=texture2D(uGust,(p-uGrid.xy)/uGrid.zw).r*2.5; gl_Position=proj(vP); }`,
    fragmentShader: ENV + /* glsl */`
    varying vec3 vP; varying vec3 vN; varying float vC; varying float vG; uniform float uHs,uV; uniform vec2 uFoamOff; uniform sampler2D uChop; uniform vec4 uTowS;
    void main(){ vec3 Vv=uCam-vP; float dist=length(Vv); vec3 V=Vv/dist; vec2 p=vP.xy; float gust=smoothstep(.75,1.7,vG), far=1./(1.+dist*.0011);
      // two sizes of chop, the smaller turned a little, each at the pace of its own waves
      vec4 a=texture2D(uChop,(p-vec2(uT*5.2,uT*.5))/64.), b=texture2D(uChop,(mat2(.921,.389,-.389,.921)*p-vec2(uT*2.9,-uT*.4))/21.7);
      float wind=clamp((uV-3.)/12.,.12,1.25); vec2 dn=((a.rg-.5)*1.45+(b.rg-.5)*1.15*far)*wind*(.8+.5*gust); 
#ifndef LOW
      vec4 c=texture2D(uChop,(mat2(.83,-.56,.56,.83)*p-vec2(uT*1.6,uT*.2))/6.9); dn+=(c.rg-.5)*.80*wind/(1.+dist*.012);
#endif
      vec2 sl=vN.xy/vN.z+dn; vec3 N=normalize(vec3(sl,1.)); float nv=max(dot(N,V),0.), graze=1.-smoothstep(.0,.35,V.z);
      float crest=vC/max(uHs,.5), F=.02+.98*pow(1.-nv,5.)*(1.-.45*graze); vec3 R=reflect(-V,N); R.z=abs(R.z)+.05*graze+.02; R=normalize(R);
      // under the surface: black green, a little light through the tops where they stand against the bar
      vec2 sn=normalize(uSun.xy); float face=dot(sl,sn); vec3 deep=mix(vec3(.0024,.0029,.0031),vec3(.0085,.0145,.0165),uDay)*clamp(1.+face*2.4,.35,2.6)+mix(vec3(.010),vec3(.012,.030,.028),uDay)*max(crest+(a.b-.5)*1.6-.10,0.)+uDay*uKeyCol*vec3(.030,.040,.042)*max(dot(N,uKey)-.10,0.);
      vec3 mir=skyTex(R,2.2); // what stands in the water: the tower, yellow foot below 15 metres
      { float rr=dot(R.xy,R.xy)+1e-4, t=-dot(p,R.xy)/rr; vec2 q=p+R.xy*t; float z=R.z*t, w=mix(5.,3.4,clamp(z/145.,0.,1.)), on=step(0.,t)*(1.-smoothstep(w*.8,w*1.15,length(q-uTowS.xy*step(15.,z))))*step(z,146.); vec2 fn=normalize(vec2(-R.xy)); float lit1=max(dot(fn,normalize(uKey.xy)),0.); mir=mix(mir,mix(vec3(.55,.30,.02),vec3(.62),step(15.,z))*(AMB*1.6+uKeyCol*lit1*uDay*.8),on*.9); }
      vec3 col=mix(deep,mir,F); vec3 H=normalize(V+uSun); vec2 tt=H.xy/H.z-sl; float way=exp(-dot(tt,tt)/.036)*(.02+.98*pow(1.-max(dot(V,H),0.),5.))*1.25;
      // the light's way over the water is no carpet: single faces flash. The share of faces that flash is what the slopes say, which ones is chance, and they change
      { vec2 g=vec2(atan(Vv.y,Vv.x)*230.,V.z*(170.+2600.*exp(-V.z*9.))); vec4 c1=texture2D(uNoise,g/vec2(37.,23.)+vec2(uT*.013,-uT*.021)), c2=texture2D(uNoise,g/vec2(11.,8.)+vec2(-uT*.031,uT*.017)); float ch=c1.a*.45+c2.b*.55+(a.b-.5)*.25, sh=min(way*.95,.74); way=way*.13+smoothstep(.70-.38*sh,.79-.38*sh,ch)*min(way*1.5,.62); }
      col+=min(uSunCol*way,vec3(1.5)); H=normalize(V+uKey); tt=H.xy/H.z-sl; col+=uDay*min(uKeyCol*7.*exp(-dot(tt,tt)/.030)*(.02+.98*pow(1.-max(dot(V,H),0.),5.)),vec3(1.2));
      // foam. Folded crests first, then the streaks: thin, sharp, along the wind, torn where the water breathes
      vec2 w=vec2(p.x-uFoamOff.x*600.,p.y); vec4 n1=texture2D(uNoise,w/vec2(210.,64.)+.21), n2=texture2D(uNoise,(w+vec2(0.,(n1.a-.5)*22.))/vec2(150.,9.2)), n3=texture2D(uNoise,(w+vec2(0.,(a.b-.5)*3.))/vec2(58.,3.3)+.4);
      float torn=clamp((uV-6.)/14.,0.,1.), pat=smoothstep(.40,.66,n1.a+crest*.10+gust*.08), e=.035+.10*(1.-far);
      // near by, foam is lace: a web of small holes that opens as it ages
      vec4 l1=texture2D(uNoise,(p-vec2(uT*.9,0.)+dn*2.)/13.), l2=texture2D(uNoise,(p.yx-vec2(0.,uT*.8)+dn.yx)/4.3); float lace=l1.b*.62+l2.b*.38+(l2.a-.5)*.5, near1=smoothstep(.10,.75,far), web=mix(.62,smoothstep(.20,.52,lace),near1);
      float hot=crest*.80+(a.b-.5)*1.5+(n1.a-.5)*1.1+gust*.10, cap=smoothstep(.36,.36+e*2.5,a.a*.70+b.a*.22*far+hot*.42)*smoothstep(.02,.25,torn), tail=smoothstep(.61,.61+e*1.6,n2.a*.60+n3.a*.40+crest*.05+pat*.09*torn+a.a*.05)*(.10+.90*pat)*torn, fine=smoothstep(.58,.58+e*2.,n3.a+(n2.a-.5)*.35+pat*.05)*pat*torn*.5*far;
      float r0=length(p), wash=exp(-max(r0-5.2,0.)/1.9)*step(4.6,r0)*(.55+.6*max(crest+.3,0.)), lee=exp(-pow(p.y/(5.2+max(p.x,0.)*.10),2.))*smoothstep(2.,7.,p.x)*exp(-max(p.x-5.,0.)/46.); float foam=clamp(max(cap*mix(1.,.45+.55*web,near1),max(tail,fine)*web*1.15)+wash*smoothstep(.10,.42,lace+wash*.3)*1.3+lee*smoothstep(.20,.55,lace+lee*.16-.10)*.9,0.,1.);
      vec3 fcol=AMB*1.7+uSunCol*(.016+.14*pow(max(dot(-V,uSun),0.),9.))+uDay*uKeyCol*.34*max(dot(N,uKey)+.10,0.); col=mix(col,fcol,foam*.90);
      gl_FragColor=vec4(OUT(haze(col,vP)),1.); }` });
  return still(new Mesh(geo({ position: [pos, 3] }, idx), m));
}
