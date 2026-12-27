// Shared shader pieces: noise, the baked storm sky, and one light model for everything hard and wet.
import { toneGLSL } from '../../plate/src/tone.js';
// what the eye sees becomes what the plate shows: the vignette, then the plate's own film and glass
// by day the plate gives back most of the colour of things; in the ride everything is silver but the red and the yellow
const DAY = '#ifndef DAY_U\n#define DAY_U\nuniform float uDay;\n#endif\n';
export const DEVELOP = DAY + toneGLSL + /* glsl */`
vec3 plate(vec3 c){ return mix(onGlass(c),clamp(mix(vec3(.022,.026,.031),vec3(.985,.972,.945),c),0.,1.),uDay*.8); }
uniform vec2 uRes; vec3 develop(vec3 c){ vec2 q=(gl_FragCoord.xy/uRes*2.-1.)*vec2(.80,.72); float r2=dot(q,q);
#ifdef LOW
  c*=1.-.34*r2*(.55+.45*r2); c=1.+max(c,0.)*.525; c*=c; c*=c; c=1.-1./c; vec3 h=sqrt(c); return plate(h*sqrt(h)*(.79+.21*h)); // film(c) to within three per cent, without its two powers
#else
  c*=clamp(1.-.34*pow(r2,1.3),0.,1.); return plate(film(c));
#endif
}
#ifdef LOW
#define OUT(c) develop((c)*1.35)
#else
#define OUT(c) (c)
#endif
`;
// near is felt before it is read: when a blade comes close, the light in the strip turns red from its two edges inward
export const NEAR = /* glsl */`uniform vec4 uStrip; uniform float uNear; vec3 nearRed(vec3 c,vec2 u){ if(uNear<.004) return c; float w=max(uStrip.z-uStrip.x,.002), t=(u.x-uStrip.x)/w, e=exp(-max(min(abs(t),abs(1.-t)),0.)*w*15.)*smoothstep(-.9,0.,t)*smoothstep(1.9,1.,t)*exp(-pow(abs(u.y-uStrip.w)*1.9,2.)); float k=clamp(uNear*e*1.4,0.,1.); return c*vec3(1.+.15*k,pow(.07,k),pow(.04,k)); }`;
export const PROJ = /* glsl */`vec4 proj(vec3 P){ return projectionMatrix*viewMatrix*vec4(P,1.); }
`; // one plain lens for everything, because the machine is drawn through it too
export const NOISE = /* glsl */`
#ifndef OCT
#define OCT 6
#endif
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float a=.5,s=0.; mat2 m=mat2(1.6,1.2,-1.2,1.6); for(int i=0;i<OCT;i++){ s+=a*vn(p); p=m*p+7.1; a*=.5; } return s; }`;

// tileable noise for the detail texture
export const NOISE_BAKE = NOISE + /* glsl */`
varying vec2 vUv;
float hp(vec2 i,float n){ i=mod(i,n); return h21(i+n*.37); }
float vnp(vec2 p,float n){ vec2 i=floor(p),f=fract(p); f=f*f*f*(f*(f*6.-15.)+10.); return mix(mix(hp(i,n),hp(i+vec2(1,0),n),f.x),mix(hp(i+vec2(0,1),n),hp(i+vec2(1,1),n),f.x),f.y); }
float fb(vec2 u,float n){ float a=.5,s=0.; for(int i=0;i<6;i++){ s+=a*vnp(u*n,n); n*=2.; a*=.5; u+=.137; } return s/.984; }
float ridge(vec2 u,float n){ float a=.55,s=0.; for(int i=0;i<4;i++){ float v=1.-abs(2.*vnp(u*n,n)-1.); s+=a*v*v*v*v; n*=2.; a*=.5; u+=.31; } return s; }
void main(){ vec2 u=vUv; float e=1./512.;
  float a=fb(u,6.), ax=fb(u+vec2(e,0),6.), ay=fb(u+vec2(0,e),6.);
  vec2 w=vec2(fb(u+.3,5.),fb(u+.7,5.))-.5; float r=ridge(u+w*.10,9.);
  gl_FragColor=vec4(clamp(vec2(ax-a,ay-a)*28.*.5+.5,0.,1.),clamp(r,0.,1.),a); }`;

// two small tiles, made once on the card. CLOUD: the underside of a storm deck, lumps hanging down (R height, GB slope, A fine noise). CHOP: 64 metres of short wind sea, 56 waves from the tail of the usual spectrum, whole numbers of waves to a tile so that it repeats (RG slope, B height, A where the surface folds and breaks).
export const CLOUD_BAKE = NOISE + /* glsl */`
varying vec2 vUv; vec2 h22(vec2 p){ vec3 a=fract(p.xyx*vec3(.1031,.1030,.0973)); a+=dot(a,a.yzx+33.33); return fract((a.xx+a.yz)*a.zy); }
float vnp(vec2 p,float n){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); vec2 m=vec2(n); return mix(mix(h21(mod(i,m)+n),h21(mod(i+vec2(1,0),m)+n),f.x),mix(h21(mod(i+vec2(0,1),m)+n),h21(mod(i+vec2(1,1),m)+n),f.x),f.y); }
float fb(vec2 u,float n){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*vnp(u*n,n); n*=2.; a*=.5; } return s; }
float lump(vec2 u,float n){ vec2 p=u*n,i=floor(p),f=fract(p); float d=8.; for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){ vec2 g=vec2(float(x),float(y)), o=h22(mod(i+g,vec2(n))+n*.7); vec2 r=g+o-f; d=min(d,dot(r,r)); } return 1.-min(sqrt(d),1.); }
float high(vec2 u){ vec2 w=vec2(fb(u,4.),fb(u+.37,4.))-.48; vec2 q=u+w*.16; float a=fb(u+.61,3.); return clamp(a*1.05-.10+.42*lump(q,5.)*smoothstep(.2,.6,a)+.24*lump(q+w*.05,13.)+.12*lump(q+w*.03,29.)-.18,0.,1.); }
void main(){ float e=1./512.; float h=high(vUv), x=high(vUv+vec2(e,0.)), y=high(vUv+vec2(0.,e)); gl_FragColor=vec4(h,clamp(vec2(x-h,y-h)*9.+.5,0.,1.),fb(vUv+.2,7.)); }`;
export const CHOP_BAKE = /* glsl */`
varying vec2 vUv; uniform vec4 uWv[56]; void main(){ vec2 s=vec2(0.); float h=0.,jx=0.,jy=0.,jc=0.; for(int i=0;i<56;i++){ vec4 w=uWv[i]; float p=dot(w.xy,vUv)*6.2831853+w.w, c=cos(p), n=sin(p); vec2 k=w.xy*.09817477; float l=length(k); h+=w.z*c; s-=w.z*k*n; vec2 u=k/l; float q=w.z*l*c; jx+=q*u.x*u.x; jy+=q*u.y*u.y; jc+=q*u.x*u.y; }
  float J=(1.-1.5*jx)*(1.-1.5*jy)-2.25*jc*jc; gl_FragColor=vec4(s*.9+.5,h*.55+.5,clamp((.72-J)*1.15,0.,1.)); }`;

// the sky over the storm: a slate lid with bellies that drift with the wind, torn at its hem, one low bar of cold light left open under it, and by day one hole through which the low sun reaches the machine. In the ride the hole closes
const SKY = /* glsl */`
uniform sampler2D uCloud; uniform vec2 uDrift;
vec3 heaven(vec3 d){ float el=asin(clamp(d.z,0.,1.)), az=atan(d.y,d.x), da=mod(az-.733+3.14159265,6.2831853)-3.14159265, dk=mod(az-atan(uKey.y,uKey.x)+3.14159265,6.2831853)-3.14159265, wide=exp(-da*da/.80), core=da/.68; core*=core; core=exp(-core*core);
  vec4 w=textureLod(uCloud,vec2(az*.4774648+uDrift.x*.02,el*1.15+.13),0.), v=textureLod(uCloud,vec2(az*1.4323945+uDrift.x*.05,el*3.1+.41),0.); vec2 p=d.xy/(d.z+.10)*.135-uDrift; float far=length(p+uDrift), l0=clamp(log2(1.+far*far*6.)*.8,0.,5.); vec4 a=textureLod(uCloud,p,l0), b=textureLod(uCloud,p.yx*2.63+.3,l0+1.2);
  float k=smoothstep(.10,.42,el), big=textureLod(uCloud,p*.31+.17,0.).a, H=mix(w.r*.74+v.r*.26,a.r*.82+b.r*.18,k)+(big-.5)*.55; vec2 sl=mix((w.gb-.5)*.9+(v.gb-.5)*.35,(a.gb-.5)*1.1+(b.gb-.5).yx*.22,k);
  float hem=.036+.020*core+(w.r-.45)*.052+(v.r-.45)*.022, rag=(v.a-.5)*.030+(w.a-.5)*.024, lid=mix(smoothstep(hem-.0035,hem+.0035,el),smoothstep(-.030,.026,el-hem-.004+rag),.35+.65*uDay), up=max(el-hem,0.);
  // thin places let the day through, the bellies are dark; what faces the open light catches it
  vec2 to=normalize(uSun.xy), u2=vec2(cos(az),sin(az)); float face=mix(-sl.y*1.4,-dot(sl,to),k), thin=smoothstep(.62,.20,H);
  float day=(.014+.215*thin*thin+.018*(1.-H))*(1.-.45*smoothstep(.2,1.2,el))+max(face,0.)*(.20*core+.11*wide+.06)*exp(-up*1.6), night=.0014+.020*thin*(.35+.65*smoothstep(0.,.7,el))+max(face,0.)*(.09*core+.02*wide)*exp(-up*5.); night+=(.16*core*exp(-up*19.)+.045*wide*exp(-up*7.))*(.4+1.2*thin); day+=(.20*core*exp(-up*17.)+.06*wide*exp(-up*6.))*(.35+1.3*thin);
  float rs=textureLod(uCloud,vec2(az*.9549297+el*.5-uDrift.x*.03,el*.12+.7),0.).a*.6+textureLod(uCloud,vec2(az*4.7746483+el*2.,el*.2+.2),0.).a*.4, fall=textureLod(uCloud,vec2(az*14.323945+el*7.-uDrift.x*.2,el*.55),0.).a, shaft=smoothstep(.42,.66,rs+(fall-.5)*.16)*(1.-smoothstep(.05,.26,el)); float bar=(1.55*core+.42*wide+.024)*(.80+.5*(v.a-.5))*(1.-.90*shaft)*mix(1.,.62+.76*fall,.6); bar*=mix(1.,.345-.14*smoothstep(0.,.075,el),uDay); // by day a grey light behind rain, brightest at the water, that goes over into the cloud
  vec3 c=mix(night*vec3(.965,1.,1.035),day*vec3(.80,1.,1.22),uDay)*(1.-.35*shaft); float hole=exp(-dk*dk/.10-pow((el-.19)/.085,2.)), glow=exp(-dk*dk/.55-pow(max(el-.02,0.)/.30,2.)); c+=uDay*uKeyCol*((hole*.62*smoothstep(.62,.30,H)+glow*.13*(.25+thin))+max(-dot(sl,normalize(uKey.xy)),0.)*glow*.5*k);
  return mix(bar*vec3(1.,1.,.985),c,lid); }
`;
export const SKY_BAKE = DAY + /* glsl */`varying vec2 vUv; uniform vec3 uSun,uKey,uKeyCol;` + SKY + /* glsl */`void main(){ float az=(vUv.x-.5)*6.2831853, el=vUv.y*vUv.y*1.5707963; gl_FragColor=vec4(heaven(vec3(cos(az)*cos(el),sin(az)*cos(el),sin(el))),1.); }`;

const AIR = DAY + /* glsl */`
uniform sampler2D uSky; uniform sampler2D uNoise; uniform vec3 uSun, uSunCol, uCam, uKey, uKeyCol; uniform float uT;
vec3 skyTex(vec3 d,float lod){ float el=asin(clamp(d.z,0.,1.)); return textureLod(uSky,vec2(atan(d.y,d.x)*.15915494+.5,sqrt(el*.63661977)),lod).rgb; }
vec3 env(vec3 d,float lod){ if(d.z>=0.) return skyTex(d,lod); vec3 m=vec3(d.xy,-d.z); float f=.05+.75*pow(1.-m.z,4.); return mix(skyTex(m,max(lod,4.)),skyTex(normalize(d+vec3(0,0,1.02)),6.)*0.+vec3(.006,.017,.024),1.-f); }

#define AMB (vec3(.0185,.0195,.0205)+uDay*vec3(.085,.098,.112))
vec4 veil(vec3 P){ vec3 d=P-uCam; float r=length(d); d/=r; float w=max(dot(d.xy,normalize(uSun.xy)),0.); w*=w; w*=w; w*=w; float near=w*w; return vec4(uSunCol*(.0012+.012*w+.085*near*(1.-smoothstep(0.,.35,abs(d.z))))+uDay*vec3(.070,.080,.092),1.-exp(-r*3.6e-4-r*r*4.5e-8)); }
vec3 haze(vec3 c,vec3 P){ vec4 h=veil(P); return mix(c,h.rgb,h.a); }
`;

export const ENV = DEVELOP + AIR;
export const SKYDOME = DEVELOP + AIR + SKY;
// at the poorest level the light falls on the corners of the mesh and only the paint is worked out for every pixel: D is light for the paint to throw back, S what the wet skin adds
export const CORNER = /* glsl */`
#ifdef LOW
${AIR}
vec4 corner(vec3 P,vec3 N,float rough,float wet,out vec3 S){ vec3 V=normalize(uCam-P); float bk=dot(N,V); if(bk<.02) N=normalize(N+V*(.02-bk)); float nv=clamp(dot(N,V),.02,1.), nl=pow(clamp((dot(N,uSun)+.22)/1.22,0.,1.),1.6), nh=clamp(dot(N,normalize(V+uSun)),0.,1.), w=dot(N,normalize(vec3(uSun.xy,0.)))*.5+.5;
  vec3 E=AMB*(1.35+.75*N.z)+uSunCol*(.0015+.022*w*w*w); float wf=clamp(.035+.95*pow(1.-nv,4.4),0.,1.)*(.35+.6*wet), a2=max(rough*rough,.12), d=nh*nh*(a2*a2-1.)+1.; vec4 h=veil(P);
  S=mix(env(reflect(-V,N),2.+rough*4.)*wf+uSunCol*(nl*a2*a2/(3.14159*d*d)*.012+pow(1.-nv,6.)*pow(max(dot(-V,uSun),0.),4.)*.34*step(.6,wet)),h.rgb,h.a); return vec4((E+uSunCol*nl*.19+uKeyCol*max(dot(N,uKey),0.)*uDay)*(1.-wf),1.)*(1.-h.a); }
#endif
`;

// one wet, hard, weathered surface; albedo in, light out
export const LIGHT = /* glsl */`
float ggx(float nh,float a){ float a2=a*a,d=nh*nh*(a2-1.)+1.; return a2/(3.14159*d*d); }
vec3 lit(vec3 P,vec3 N,vec3 V,vec3 alb,float rough,float metal,float wet,float shadow,float ao){
  float bk=dot(N,V); if(bk<.02) N=normalize(N+V*(.02-bk)); float nv=clamp(dot(N,V),.02,1.), nl=pow(clamp((dot(N,uSun)+.22)/1.22,0.,1.),1.6)*shadow; vec3 H=normalize(V+uSun); float nh=clamp(dot(N,H),0.,1.), vh=clamp(dot(V,H),0.,1.);
  vec3 F0=mix(vec3(.04),alb,metal), F=F0+(1.-F0)*pow(1.-nv,5.)*(1.-rough*.6);
  vec3 R=reflect(-V,N);
#ifdef LOW
  { float w=dot(N,normalize(vec3(uSun.xy,0.)))*.5+.5; vec3 E=AMB*(1.35+.75*N.z)+uSunCol*(.0015+.022*w*w*w); vec3 rf=env(R,2.+rough*4.); float wf=clamp(.035+.95*pow(1.-nv,4.4),0.,1.)*(.35+.6*wet), a2=max(rough*rough,.12); return mix(alb*(1.-metal)*(E+uSunCol*nl*.19+uKeyCol*max(dot(N,uKey),0.)*uDay)*ao,rf*mix(vec3(1.),alb,metal),max(wf,metal*.8))+uSunCol*nl*ggx(nh,a2)*.012; }
#endif
  vec3 E=env(N,7.2)*1.5+env(vec3(N.xy,N.z*.5+.5),6.2)*.7+uSunCol*.0052*(1.+dot(N,normalize(vec3(uSun.xy,.0)))*.8);
  vec3 c=alb*(1.-metal)*(E+uSunCol*nl*.19+uKeyCol*max(dot(N,uKey),0.)*uDay)*ao;
  c+=env(R,rough*7.)*F*mix(ao,1.,.4);
  float a=max(rough*rough,.16); c+=uSunCol*nl*ggx(nh,a)*(F0+(1.-F0)*pow(1.-vh,5.))/(4.*max(nl*0.+.25,.1)*max(nv,.15))*.25;
  float wf=(.03+.97*pow(1.-nv,4.2))*wet; c=mix(c,env(R,.8),wf*.9); c+=uSunCol*nl*ggx(nh,.14)*wet*.06;
  return c; }`;
