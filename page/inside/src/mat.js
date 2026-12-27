// One shader for every surface in the machine, keyed on the finish the designers gave each part. Light is worked out in view space, in metres, so a ten millimetre gap and a hundred metre tower use the same sums.
import { SP } from './spec.js'; import { FIELD_GLSL, CUT } from './gap.js'; import { ShaderMaterial, DoubleSide, FrontSide, Vector3, Vector4, Matrix3, Matrix4, Color } from 'three';
export const FIN = { cast_paint: 0, machined: 1, ground: 2, rolled_steel: 3, laminate_gelcoat: 4, laminate_bare: 5, copper_insulated: 6, lamination_stack: 7, magnet_coated: 8, oiled: 9, galvanised: 10, weld: 11, rubber: 12, cable: 13, paint_marine: 14, concrete: 15, brass: 16, foam: 17, carbon: 18, bond: 19, words: 20, sand: 21, growth: 22, glow: 23, stress: 24, field: 25 };
export const NL = 4;
export const NOISE = /* glsl */`
float h1(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float vn(vec2 p,float n){ vec2 i=floor(p),f=fract(p); f=f*f*f*(f*(f*6.-15.)+10.); return mix(mix(h1(mod(i,n)),h1(mod(i+vec2(1,0),n)),f.x),mix(h1(mod(i+vec2(0,1),n)),h1(mod(i+1.,n)),f.x),f.y); }
float fb(vec2 u,float n,int o){ float a=.5,s=0.; for(int i=0;i<7;i++){ if(i>=o) break; s+=a*vn(u*n+float(i)*7.,n); n*=2.; a*=.5; } return s; }
float cell(vec2 u,float n){ vec2 p=u*n,i=floor(p),f=fract(p); float d=1.; for(int y=-1;y<2;y++) for(int x=-1;x<2;x++){ vec2 g=vec2(x,y),c=mod(i+g,n); d=min(d,length(g+vec2(h1(c),h1(c+71.))-f)); } return d; }`;
export const BAKE = NOISE + /* glsl */`varying vec2 vUv; void main(){ vec2 u=vUv; gl_FragColor=vec4(fb(u,6.,6), fb(u+.37,40.,3), 1.-cell(u,22.), fb(u+vec2(.1,.7),3.,7)); }`;
const VERT = /* glsl */`
uniform mat4 uA; uniform vec4 uSpin; uniform float uBend; uniform vec3 uTB[16]; uniform vec4 uTBz;
varying vec3 vP,vN,vQ,vL,vM; varying float vI; varying vec2 vUv2;
#ifdef CUT
uniform mat4 uD; varying vec3 vS;
#endif
#ifdef USE_INSTANCING
attribute float aI;
#endif
void main(){
  vec4 p=vec4(position,1.); vec3 n=normal; float s=length(uA[0].xyz);
#ifdef USE_INSTANCING
  float si=length(instanceMatrix[0].xyz); vL=position*si; vI=aI+uSpin.w; vec4 q=instanceMatrix*p; vec3 nq=mat3(instanceMatrix)*n; vN=normalMatrix*nq;
#else
  vL=position*s; vI=uSpin.w; vec4 q=p; vec3 nq=n; vN=normalMatrix*nq;
#endif
  vec4 a=uA*q; vQ=a.xyz; vM=mat3(uA)*nq;
#ifdef CUT
  vS=(uD*q).xyz;
#endif
 vUv2=uv; vec4 v=modelViewMatrix*q;
  if(uBend>.5){ float f=clamp((a.z-uTBz.x)/uTBz.y,0.,1.)*15.; int i=int(min(floor(f),14.)); v.xyz+=mat3(viewMatrix)*mix(uTB[i],uTB[i+1],f-float(i)); }
  vP=v.xyz; gl_Position=projectionMatrix*v;
}`;
const FRAG = /* glsl */`
precision highp float;
uniform sampler2D uNz; uniform mat3 uPV,uVW; uniform vec4 uSpin; uniform float uT,uWet,uFade; uniform vec4 uTint; uniform int uFin; uniform vec4 uAx;
uniform vec3 uLA[${NL}],uLB[${NL}]; uniform vec4 uLC[${NL}]; uniform vec4 uHead; uniform vec3 uHeadC,uHeadP; uniform vec4 uAmb,uAmb2; uniform vec4 uFog; uniform vec4 uCutA; uniform vec2 uGrime; uniform sampler2D uTex;
varying vec3 vP,vN,vQ,vL,vM; varying float vI; varying vec2 vUv2;
#ifdef CUT
varying vec3 vS; uniform vec4 uCutR; // the sector sawn open, and where the saw went: square to the roller axes, through their middle
#endif
#ifdef STRESS
float iron=0.;
uniform float uQ[NR]; uniform vec4 uRol; uniform sampler2D uFr;
uniform sampler2D uNum; uniform vec2 uHit; float qa(int j){ return uQ[j]*(abs(float(j)-uHit.x)<.5?uHit.y:1.); } // the one roller that hangs over a pit, and what is left of its load
uniform vec4 uPit; // where the pits are and half how long: on the turning ring, on the still one
vec2 dv(float ang,float t){ float r=RHO+t; return vec2(sin(ang),cos(ang))*r; }
vec2 csq(vec2 z){ float r=length(z); return vec2(sqrt(max(.5*(r+z.x),0.)),sign(z.y)*sqrt(max(.5*(r-z.x),0.))); }
// Hertz: a push spread as a half ellipse over a strip 2b wide. Integral of p/(z-t)^2 in closed form; far away it is 1/z^2, on the axis its shear peaks at .786 b with .300 of the peak pressure
vec2 hz(vec2 z,float b){ float z2=dot(z,z); vec2 q=vec2(z.x*z.x-z.y*z.y,2.*z.x*z.y); if(z2>300.*b*b) return vec2(q.x,-q.y)/(z2*z2); vec2 u=csq(z-vec2(b,0.)),v=csq(z+vec2(b,0.)),w=vec2(u.x*v.x-u.y*v.y,u.x*v.y+u.y*v.x); float w2=dot(w,w)+1e-14; return (vec2(z.x*w.x+z.y*w.y,z.y*w.x-z.x*w.y)/w2-vec2(1.,0.))*2./(b*b); }
// BO, BI: half width of the contact in metres = this times the root of the line load in N/m, steel 206 GPa: against the outer and the inner ring

#endif
#ifdef FIELD
${FIELD_GLSL}
uniform float uSaid[6];
#endif
float hh(float n){ return fract(sin(n*12.9898)*43758.5453); }
vec4 tri(vec3 p,vec3 n,float k){ vec3 a=abs(n); if(a.x>a.y&&a.x>a.z) return texture2D(uNz,p.yz*k); if(a.y>a.z) return texture2D(uNz,p.xz*k); return texture2D(uNz,p.xy*k); }
vec3 tdir(vec3 n,out vec3 b){ vec3 a=abs(n); vec3 t=a.x>.7?vec3(0,1,0):vec3(1,0,0); b=normalize(cross(n,t)); return normalize(cross(b,n)); }
float D(float nh,float a){ float a2=a*a,d=nh*nh*(a2-1.)+1.; return a2/(3.14159*d*d); }
float Vis(float nl,float nv,float a){ float k=a*.5; return .25/((nl*(1.-k)+k)*(nv*(1.-k)+k)); }
vec3 room(vec3 r,float ro){ vec3 w=uVW*r; float l=ro*6.; vec4 n=textureLod(uNz,w.xy/(1.+abs(w.z))*.31+.5,l); float u=smoothstep(-.6,.9,w.z); return mix(uAmb2.rgb,uAmb.rgb,u)*(mix(.25,.7,ro)+mix(1.9,.6,ro)*smoothstep(.42,.72,n.a+.35*(n.r-.5))); }
void main(){
#ifdef CUTG
  { float pa=atan(-vS.y,vS.z); if(vS.x<${CUT.x.toFixed(4)}&&abs(pa)<${CUT.half.toFixed(4)}&&length(vS.yz)>${CUT.r.toFixed(3)}) discard; }
#elif defined(CUT)
  { float pa=atan(-vS.y,vS.z); float sd=dot(vec2(vS.x-SX,length(vS.yz)-SR),vec2(-CB,SB)); if(pa>uCutR.x&&pa<uCutR.y&&sd>-uCutR.z) discard; }
#endif
  vec3 V=normalize(-vP), Ng=normalize(vN), Nq=normalize(vM); if(!gl_FrontFacing){ Ng=-Ng; Nq=-Nq; }
  float dist=length(vP); vec3 b,t=tdir(Nq,b); float px=max(length(fwidth(vQ)),1e-6);
  int F=uFin; vec3 alb=vec3(.5); float ro=.5,me=0.,cc=uWet; vec3 d=vec3(0.); vec3 emi=vec3(0.); float ao=1.;
  vec4 n0=tri(vQ,Nq,.37), n1=tri(vQ,Nq,2.3), n2=tri(vQ,Nq,13.); float fin=clamp(.0022/px,0.,1.), mid=clamp(.012/px,0.,1.);
  float rAx=length(vQ.yz), seed=hh(vI+uSpin.w);
#ifdef FIELD
  { float r=vUv2.x, p=vUv2.y, j=floor((p-T0)/TAUT+.5), th=p-T0-j*TAUT, s=r*sin(th), as_=abs(s), hb=r*cos(th)-4.927426, aa=px*.75; bool open_=false; vec4 gr=texture2D(uNz,vec2(s,r)*9.); float w1=0.; ro=.42; me=0.;
    float q=p-POL0-uGap.x, k=floor(q/POLP+.5), sm=r*sin(q-k*POLP), am=abs(sm); bool steel=false;
    if(r<5.068726){ // stator: one sheet of the stack, coils of flat copper, the wedge that shuts the slot
      float top=5.068726-r; bool notch=top>.002&&top<.010; float tw=.036-(notch?.004*smoothstep(0.,.0015,min(top-.002,.010-top)):0.);
      if(r<4.927426||as_<tw){ steel=true; me=.35; alb=vec3(.105,.122,.145); ro=.62; vec4 rl=texture2D(uNz,vec2(s*2.2+j*.37,r*40.)); alb*=.86+.3*rl.g; float e=r<4.927426?1.:tw-as_; e=min(e,top); alb=mix(alb,vec3(.62,.60,.57),smoothstep(.0010+aa,.0004,e)); if(r<4.917+aa&&r>4.917-aa) alb*=.25; if(r<4.917) { alb=vec3(.20,.19,.18)*(.7+.5*gr.r); } }
      else if(notch){ alb=vec3(.38,.36,.13)*(.75+.4*gr.g); ro=.5; alb*=.8+.35*texture2D(uNz,vec2(s*30.,r*220.)).g; }
      else if(hb<.1183&&as_<.0630){ float y=hb-.0035, l=floor(y/.0043), fy=y-l*.0043, fx=as_-.0385; alb=vec3(.62,.50,.30)*(.55+.4*gr.g); ro=.6; vec2 c=vec2(abs(fx-.011)-.010,abs(fy-.00205)-.0010); float d2=length(max(c,0.))+min(max(c.x,c.y),0.)-.0010; float cu=smoothstep(aa,-aa,d2); if(y<0.||l>25.) cu=0.; me=cu; vec3 cc=mix(vec3(.93,.52,.32),vec3(.74,.34,.18),hh(l+j*31.+step(0.,s)*7.)*.7)*(.82+.3*texture2D(uNz,vec2(s*8.,r*90.)).g); alb=mix(alb,cc,cu); ro=mix(.6,.30,cu); if(as_<.0385&&as_>.0365) alb=mix(vec3(.45,.36,.20),alb,.2); }
      else open_=true;
    } else if(r<5.078886) open_=true; else if(r<5.1373){ float x=am; float ch=max(0.,.0025-(r-5.078886)); if(x<.06442-ch){ float sk=min(min(r-5.078886,.06442-x),(.06442-x+r-5.078886-.0025)*.7071); if(sk<.0006+aa*.3){ alb=vec3(.66,.65,.62); me=1.; ro=.28; } else { float bx=abs(mod(sm+.0638,.0319)-.01595); alb=vec3(.27,.275,.285)*(.72+.45*gr.r); me=.45; ro=.60; if(bx>.01595-.00018-aa*.4) alb=vec3(.30,.27,.18); } } else if(r>5.130&&x>r*.0157080-.0135){ alb=vec3(.55,.545,.53); me=1.; ro=.33; } else open_=true; }
    else { steel=true; me=.35; alb=vec3(.085,.080,.076)*(.8+.35*texture2D(uNz,vec2(s*1.3+r*9.,r*31.)).g); ro=.62; if(r<5.1493&&am>.0696){ if(am>r*.0157080-.0135&&r<5.1483){ alb=vec3(.55,.545,.53); } else open_=r<5.1483; } if(abs(r-5.1493)<aa) alb*=.3; if(r>5.264586) discard; }
    // filings: they lie the way the field runs, and stand in chains where it is strong
    vec4 f0=fld(p,r); float B=length(f0.gb); vec2 dir=f0.bg/max(B,1e-4); float st=max(px*1.2,.0011), sum=0., wt=0.; for(int i=-7;i<8;i++){ float a=float(i)*st; vec2 qv=vec2(p*5.07,r)+dir*a; float w=1.-abs(float(i))/8.; sum+=w*(texture2D(uNz,qv*13.).g*.75+texture2D(uNz,qv*31.+.3).r*.25); wt+=w; } sum=clamp((sum/wt-.5)*3.4+.5,0.,1.);
    float A=smA(p,r), dA=uGap.w, fa=A/dA, dl=abs(fract(fa)-.5)*dA/max(B,.02); // metres to the nearest chain: between two chains runs the same flux everywhere
    float wd=.00055+.0006*sum, chain=smoothstep(wd+aa,wd-aa*.3,dl)*smoothstep(.03,.25,B); if(j>-3.5&&j<2.5){ float wq=smoothstep(.0,.012,.062-abs(r-4.997))*smoothstep(.0,.006,.031-as_); chain*=1.-.72*wq*uSaid[int(j+3.)]; }
    float fur=smoothstep(.55,.95,sum)*smoothstep(.05,.9,B)*.5, cover=clamp(max(chain,fur),0.,1.);
    if(open_){ if(chain<.35) discard; cover=1.; }
    vec3 fe=vec3(.74,.74,.75)*(.45+.8*sum); alb=mix(alb,fe,cover); me=mix(me,.55,cover); ro=mix(ro,.42,cover); emi+=fe*chain*(.05+.10*min(B,1.6))*uGap.y;
    vec3 tr=vec3(0.,-sin(p),cos(p)), tp=vec3(0.,-cos(p),-sin(p)); vec3 along=normalize(tp*dir.x+tr*dir.y), across=cross(along,vec3(-1.,0.,0.)); d=across*(sum-.5)*1.1*cover+tp*(gr.r-.5)*.05; }
#endif
#ifdef STRESS
  { float t=vUv2.x, pa=vUv2.y, k=floor((pa-uRol.x)/(PIT)+.5), p0=k*PIT+uRol.x; vec2 q=dv((pa-p0)*CB,t)-vec2(0.,RHO); float wl=length(q)-RR, aa=px; int J=int(mod(k,float(NR))+.5); if(J>NR-1) J-=NR; float half_=RHO*sin(PIT*CB*.5);
    float mark=0.; vec3 tx=vec3(0.,-cos(pa),-sin(pa)), ty=vec3(SB,-sin(pa)*CB,cos(pa)*CB); float N=0., w0=qa(J), w1=uQ[J]; vec2 od=vec2(0.); float ed=1.; alb=vec3(.085,.09,.10); ro=.20; me=0.; cc=.0; vec4 gr;
    if(wl<0.){ // the roller: two loads across a disc, exact
      float x=q.x,a=max(RR-q.y,1e-6),b1=max(RR+q.y,1e-6),sw=sqrt(max(w0,1.)*1e3); vec2 dvi=a*hz(vec2(x,a),BO*sw)+b1*hz(vec2(-x,b1),BI*sw); N=2.*w0/3.14159*length(dvi)*1e-3; ed=-wl; od=q/max(length(q),1e-5);
      float c=cos(uRol.y),s_=sin(uRol.y); vec2 z=vec2(c*q.x-s_*q.y,s_*q.x+c*q.y); gr=texture2D(uNz,z*vec2(1.3,31.)); vec2 nu=(z-vec2(0.,.040))/vec2(.052,.044)+.5; if(nu.x>0.&&nu.x<1.&&nu.y>0.&&nu.y<1.){ float nn=float(J); mark=texture2D(uNum,(vec2(mod(nn,8.),7.-floor(nn/8.))+nu)/8.).r; } 
    } else { bool out_=t>0.; if(abs(t)<RR){ // cage bar or air
        float hy=smoothstep(0.,1.,0.); hy=min(min(.040-q.y,q.y+.036),min(half_*(1.+q.y/RHO)-abs(q.x)-.0006,wl-.0012)); if(hy<0.) discard; ed=hy; F=18; alb=vec3(.020,.021,.024); ro=.42; gr=texture2D(uNz,q*vec2(9.,3.)); od=vec2(sign(q.x),0.); if(min(.040-q.y,q.y+.036)<hy+.0001) od=vec2(0.,sign(q.y)); else if(wl-.0012<hy+.0001) od=-q/max(length(q),1e-5);
      } else { float R1=out_?RHO+RR:RHO-RR, y=abs(R1*log((RHO+t)/R1)), x=R1*(pa-p0)*CB, l=R1*PIT*CB; vec2 S=vec2(0.); float fk=(pa-p0)/PIT; int ma=int(mod(k+sign(fk),float(NR))+.5); if(ma>NR-1) ma-=NR; float wb=mix(w1,uQ[ma],abs(fk)); // Kolosov: for a row of pushes P on a flat edge, s1-s2 = 2y/pi |sum P/(z-nl)^2|; the ring is unrolled by the logarithm, which keeps angles
        for(int i=-4;i<5;i++){ int m=int(mod(k+float(i),float(NR))+.5); if(m>NR-1) m-=NR; vec2 z=vec2(x-float(i)*l,y); float z2=dot(z,z)+2.2e-6; float wm=(i>2||i<-2)?wb:qa(m); S+=wm*(i==0?hz(vec2(z.x,max(y,1e-6)),(out_?BO:BI)*sqrt(max(w0,1.)*1e3)):vec2(z.x*z.x-z.y*z.y,-2.*z.x*z.y)/(z2*z2)); if(i==4||i==-4){ vec2 e=vec2(float(i)*1.125*l-x,-y); S+=wm*sign(float(i))*vec2(e.x,-e.y)/(l*dot(e,e)); } } N=2.*y/3.14159*length(S)*1e-3; gr=texture2D(uNz,vec2(pa*1.2+(out_?-uRol.z*1.2:0.),t*31.));
        float r=SR+t*CB, X=SX+t*SB; ed=abs(t)-RR; od=vec2(0.,-sign(t)); 
        float j1=out_?(X-SX-EO):-(r-EI), g=abs(j1); if(j1>0.){ gr=texture2D(uNz,vec2(pa*9.,t*7.)); iron=1.; N=0.; alb=vec3(.24,.235,.225)*(.62+.6*gr.r); alb*=1.-.5*smoothstep(.62,.7,texture2D(uNz,vec2(pa*60.,t*41.)).b)*mid; me=.8; ro=.42; } ed=min(ed,g); if(out_&&r>ES) discard;
        float pw=out_?uPit.y:uPit.w, pc=out_?uPit.x:uPit.z; if(pw>0.){ float s0=(pa-pc)-6.2831853*floor((pa-pc)/6.2831853+.5), al=s0*(out_?SR+RR*CB:SR-RR*CB)/pw; vec4 nb=texture2D(uNz,vec2(s0*3.1,t*2.)+.3), nc=texture2D(uNz,vec2(s0*19.,t*13.)); float dep=(.0055*sqrt(max(0.,1.-al*al))*(.55+.9*nb.g)+.0012*(nc.b-.4)*step(abs(al),1.)); float q_=abs(t)-RR; if(abs(al)<1.&&q_<dep){ iron=1.; N=0.; alb=mix(vec3(.05,.035,.022),vec3(.012),smoothstep(.2,.9,q_/dep)); ro=.7; me=0.; gr=nc; ed=1.; } else if(abs(al)<1.15&&q_<dep+.0016){ iron=1.; N=0.; alb=vec3(.72,.70,.66)*(.5+.9*nc.g); me=.6; ro=.5; ed=1.; } else { float dd=abs(length(vec2(al*pw,q_*1.15))-.047-.003*(nb.r-.5))-.0011; mark=max(mark,smoothstep(aa*1.2,0.,dd)*smoothstep(.25,.6,nc.r+.15)); } } } }
    d=tx*(gr.r-.5)*.05+ty*(gr.g-.5)*.05; float bv=smoothstep(.0032,.0,ed); d-=(tx*od.x+ty*od.y)*bv*.75; ao=mix(1.,.6,smoothstep(.0012+aa,.0,ed));
    if(F!=18){ float n=N/uRol.w; vec3 fc=texture2D(uFr,vec2(min(n/8.,.995),.5)).rgb; fc*=fc; float lu=dot(fc,vec3(.3,.6,.1)); fc=max(mix(vec3(lu),fc,1.35),0.)*(.35+.65*smoothstep(.5,1.,n)); emi=(1.-iron)*mix(fc*(.46+.14*gr.r),vec3(.86,.84,.76)*.62,min(mark,1.)*.92)*(1.-bv*.4)*smoothstep(0.,.004,ed+.002); cc=.0; } F=99; }
#endif
  if(F==0){ // paint over cast iron: orange peel, lumps of the mould, chips to primer and iron, dirt that runs
    alb=uTint.rgb; ro=.38+.2*n0.r; d=t*(n1.r-.5)*.10*mid+b*(n1.g-.5)*.10*mid+(t*(n0.r-.5)+b*(n0.a-.5))*.16; d+=(t*(n2.r-.5)+b*(n2.g-.5))*.10*fin;
    vec4 ns=tri(vQ+n0.rga*.05,Nq,1.1); float ch=ns.r*.62+n1.r*.30+n2.g*.16*fin; float chip=smoothstep(.735,.75,ch); alb=mix(alb,vec3(.26,.10,.06),chip*.8); alb=mix(alb,vec3(.07,.062,.056),smoothstep(.765,.78,ch)); ro+=chip*.15; float sc=smoothstep(.70,.78,texture2D(uNz,vec2(dot(vQ,vec3(.9,.3,.7))*.6,dot(vQ,vec3(-.5,.8,.3))*34.)).a*n0.g*1.9); alb=mix(alb,alb*1.35+.02,sc*.4*mid);
    float g=smoothstep(.36,.75,n0.a+.25*n1.r-.1); alb*=1.-uGrime.x*g*.62; alb=mix(alb,alb*vec3(.80,.68,.48),uGrime.x*smoothstep(.5,.8,n0.r)); ro=mix(ro,.62,g*uGrime.x);
  } else if(F==1){ // turned steel: a groove every fifth of a millimetre or so, wax and finger marks
    me=1.; alb=vec3(.47,.465,.45); float r=uAx.x>.5?(abs(Nq.x)>.6?rAx:vQ.x):vL.x; float g=texture2D(uNz,vec2(r*21.,.13)).g-.5, g2=texture2D(uNz,vec2(r*160.,.4)).g-.5; vec3 e=uAx.x>.5?(abs(Nq.x)>.6?vec3(0.,vQ.yz/max(rAx,1e-4)):vec3(1,0,0)):t; d=e*(g*.35*mid+g2*.5*fin); ro=.30+.16*n0.r; float w=smoothstep(.45,.75,n0.a); alb=mix(alb,vec3(.30,.235,.14),w*.42*uGrime.x+.05); ro+=w*.12; float st=smoothstep(.66,.74,n1.b*.6+n0.a*.4); alb=mix(alb,vec3(.16,.075,.03),st*.35*uGrime.y);
  } else if(F==2){ // ground and honed: fine lines round the axis, straw tint, wet
    me=1.; alb=vec3(.60,.595,.585); vec3 e=vec3(1,0,0); float r=uAx.x>.5?vQ.x*1.0+rAx*.5:vL.x; float g=texture2D(uNz,vec2(r*90.,.31)).g-.5; if(uAx.x>.5) e=abs(Nq.x)>.8?vec3(0.,vQ.yz/max(rAx,1e-4)):vec3(1,0,0); d=e*g*.16*fin; ro=.13+.10*n1.r*n0.r; alb=mix(alb,vec3(.56,.47,.34),.25*smoothstep(.4,.7,n0.a));
  } else if(F==3){ me=.7; alb=mix(vec3(.17,.155,.145),vec3(.24,.10,.045),smoothstep(.40,.66,n0.a*.6+n1.r*.4)); ro=.62; d=(t*(n1.r-.5)+b*(n1.g-.5))*.35*mid; me*=1.-smoothstep(.4,.6,n0.a);
  } else if(F==4){ alb=vec3(.70,.71,.69)*(.93+.1*n0.r); ro=.22+.15*n0.a; d=(t*(n0.r-.5)+b*(n0.a-.5))*.05;
  } else if(F==5){ // bare glass and resin: the weave shows, green where it is thick, amber where the resin pooled
    vec2 u=abs(Nq.x)>.6?vQ.yz:abs(Nq.y)>.6?vQ.xz:vQ.xy; vec2 w=u*3600.; float wv=(sin(w.x)*sin(w.y)*.5+.5); float far=clamp(.00035/px-.1,0.,1.); alb=mix(vec3(.33,.36,.22),vec3(.42,.36,.20),n0.a); alb*=.80+.35*mix(.5,wv,far)*(.6+.8*n1.r); { vec2 ro2=u*vec2(38.,7.); float tow=texture2D(uNz,ro2*.13).g; alb*=.86+.28*tow*mid; } ro=.36+.25*n1.r; d=(t*cos(w.x)*sin(w.y)+b*sin(w.x)*cos(w.y))*.11*far; d+=(t*(n1.r-.5)+b*(n1.g-.5))*.25*mid;
  } else if(F==6){ // form wound bar under mica tape: half lapped turns, brown and wet with resin
    float along=vL.x*62.+sign(vL.y)*vL.z*18.; float tp=fract(along); alb=mix(vec3(.30,.105,.035),vec3(.44,.20,.075),smoothstep(0.,1.,tp))*(.7+.6*n1.r); float far=clamp(.012/px,0.,1.); d=vec3(1,0,0)*(smoothstep(.0,.12,tp)-1.)*.55*far+(t*(n2.r-.5)+b*(n2.g-.5))*.12*fin; ro=.26+.2*n1.r; alb*=mix(1.,.62+.45*smoothstep(0.,.25,tp),far);
  } else if(F==7){ // half millimetre sheets, stacked along the shaft
    float x=vQ.x*2000.; float id=floor(x),f=fract(x); float far=clamp(.00042/px,0.,1.); float s0=hh(id*.37); float grp=texture2D(uNz,vec2(vQ.x*6.1,.17)).g-.5; me=.85; alb=vec3(.345,.35,.365)*(1.+(s0-.5)*.5*far+grp*.5*clamp(.02/px,0.,1.)); float gap=smoothstep(.0,.16,f)*smoothstep(1.,.84,f); alb*=mix(.86,gap,far*.8); d=vec3(1,0,0)*((f-.5)*.5+(s0-.5)*.5)*far+vec3(1,0,0)*grp*.3; ro=.36+.2*n0.r; float rs=smoothstep(.60,.75,n1.a*.5+n0.r*.5); alb=mix(alb,vec3(.20,.085,.04),rs*.5); ro+=rs*.2;
  } else if(F==8){ // aluminium vapour coat on neodymium blocks: soft satin, the odd dull edge
    me=.9; alb=vec3(.66,.67,.68)*(.88+.2*hh(floor(vQ.x/.0119)+vI*7.)); ro=.30+.22*n2.r*fin+.1*n1.r; d=(t*(n2.r-.5)+b*(n2.g-.5))*.10*fin;
  } else if(F==9){ alb=vec3(.10,.05,.012); ro=.08; me=0.; cc=1.; d=(t*(n1.r-.5)+b*(n1.g-.5))*.12;
  } else if(F==10){ me=.75; float sp=tri(vQ,Nq,9.).b; alb=vec3(.42,.43,.435)*(.75+.5*sp); ro=.44+.15*n1.r; d=(t*(n1.r-.5)+b*(n1.g-.5))*.12*mid;
  } else if(F==11){ me=.8; float r=fract((vQ.x+vQ.y+vQ.z)*120.); alb=vec3(.33,.31,.29); d=t*(r-.5)*.6*fin; ro=.42;
  } else if(F==12){ alb=vec3(.022,.022,.024)*(.8+.6*n1.r); ro=.55+.2*n0.r; d=(t*(n2.r-.5)+b*(n2.g-.5))*.12*fin; alb=mix(alb,vec3(.09,.085,.07),smoothstep(.55,.8,n0.a)*.4);
  } else if(F==13){ alb=uTint.a>.5?uTint.rgb:vec3(.030,.031,.034); ro=.42; d=(t*(n1.r-.5)+b*(n1.g-.5))*.1; alb=mix(alb,vec3(.13,.12,.10),smoothstep(.5,.8,n0.a)*.5);
  } else if(F==14){ alb=uTint.rgb*(.92+.12*n0.r); ro=.34+.2*n0.a; d=(t*(n0.r-.5)+b*(n0.a-.5))*.06+(t*(n1.r-.5)+b*(n1.g-.5))*.05*mid; float run=smoothstep(.62,.8,texture2D(uNz,vec2(atan(vQ.y,vQ.x)*3.,vQ.z*.05)).a); alb=mix(alb,alb*vec3(.62,.50,.36),run*.5*uGrime.x); vec4 ns=tri(vQ,Nq,.8); float chip=smoothstep(.735,.75,ns.r*.65+n1.r*.33); alb=mix(alb,vec3(.20,.085,.04),chip*.75);
  } else if(F==15){ alb=mix(vec3(.20,.20,.19),vec3(.34,.32,.28),n0.r)*(.7+.5*n1.r)*(.75+.5*seed); ro=.88; d=(t*(n0.r-.5)+b*(n0.a-.5))*.9+(t*(n1.r-.5)+b*(n1.g-.5))*.6;
  } else if(F==16){ me=1.; alb=vec3(.72,.50,.22)*(.8+.3*n1.r); ro=.28+.2*n1.r; d=(t*(n2.r-.5))*.1*fin;
  } else if(F==17){ alb=vec3(.66,.60,.42)*(.72+.5*n2.b*fin+.14*n1.r); ro=.9; d=(t*(n2.r-.5)+b*(n2.b-.5))*.6*fin;
  } else if(F==18){ // moulded polymer full of short carbon fibre, or a pultruded spar cap: black with a silky grain
    float g=texture2D(uNz,vec2(vL.y*8.,vL.x*.6)).g-.5; alb=vec3(.024,.025,.028)*(1.+.9*g); ro=.34+.25*n1.r; d=t*g*.25*mid+(t*(n1.r-.5)+b*(n1.g-.5))*.16*mid; me=.05;
  } else if(F==19){ alb=mix(vec3(.62,.50,.24),vec3(.50,.38,.16),n1.r); ro=.42; d=(t*(n0.r-.5)+b*(n1.r-.5))*.5;
  } else if(F==21){ alb=mix(vec3(.23,.20,.145),vec3(.32,.28,.20),n0.r); float rp=sin(vQ.x*21.+n0.a*14.+sin(vQ.y*3.)*1.3); d=vec3(1,0,0)*rp*.24+(t*(n1.r-.5)+b*(n1.g-.5))*.6; ro=.95; alb*=.8+.4*n2.r;
  } else if(F==22){ alb=mix(vec3(.035,.045,.018),vec3(.12,.105,.05),n1.b)*(.6+.9*n0.r); ro=.7; d=(t*(n1.r-.5)+b*(n1.b-.5))*1.6; float bn=smoothstep(.60,.70,n1.b); alb=mix(alb,vec3(.40,.37,.30),bn*step(.5,n0.r)*.8);
  } else if(F==20){ vec4 tx=texture2D(uTex,vUv2); float wr=uTint.a; float a=tx.a*mix(1.,smoothstep(.18,.55,n1.r*.6+n2.r*.5+tx.a*.22),wr); if(a<.02) discard; alb=tx.rgb/max(tx.a,.02); ro=.55; 
#ifdef WORDS
    if(uAx.y>.5){ float pw=atan(-vQ.y,vQ.z)+uAx.z; pw=mod(pw+3.14159,6.28318)-3.14159; if(pw<-.262||pw>1.92) discard; }
    alb*=alb; gl_FragColor.a=a; emi=alb*uAx.w; // paint pen on the lit cut face: seen by the light that shows the stress
#endif
  } else if(F==23){ gl_FragColor=vec4(uTint.rgb*uTint.a,1.); return; }
  if(uTint.a>1.5){ alb*=uTint.rgb; }
  // bearing oil: a thin amber coat that pools and runs; it fills the grain and turns every edge into a mirror
  float film=0.; if(cc>0.){ film=clamp(cc*(.55+.9*n0.a),0.,1.); alb*=mix(vec3(1.),vec3(.86,.72,.46),film*.55); d*=1.-.65*film; }
  vec3 Nd=normalize(Nq-d); vec3 N=normalize(uPV*Nd); if(dot(N,V)<0.02) N=normalize(N+V*(.02-dot(N,V)));
  vec3 Nc=film>0.?normalize(uPV*normalize(Nq-(t*(n1.r-.5)+b*(n0.r-.5))*.07)):N;
  float nv=max(dot(N,V),.02), nvc=max(dot(Nc,V),.02), a=max(ro*ro,.004); vec3 f0=mix(vec3(.04),alb,me), dif=alb*(1.-me); vec3 R=reflect(-V,N), Rc=reflect(-V,Nc);
  // a dark room: what is not a lamp is other iron
  float fr=pow(1.-nv,5.); vec3 F1=f0+(max(vec3(1.-ro),f0)-f0)*fr; float up=.5+.5*(uVW*N).z; vec3 c=dif*mix(uAmb2.rgb,uAmb.rgb,up)*.9+F1*room(R,ro)*(1.-.45*ro);
  float cF=.04+.96*pow(1.-nvc,5.); if(film>0.) c=c*(1.-cF*film)+cF*film*room(Rc,.06);
  for(int i=0;i<${NL};i++){ vec4 C=uLC[i]; if(C.a<=0.) continue; vec3 A=uLA[i]-vP,B=uLB[i]-vP; float la=length(A),lb=length(B); float nl=.5*(dot(N,A)/la+dot(N,B)/lb); vec3 mL=.5*(A+B); nl=max(nl,dot(N,normalize(mL))*.5); float E=2.*clamp(nl,0.,1.)/(la*lb+dot(A,B)+1e-9); 
    c+=dif*C.rgb*E*.318;
    vec3 S=B-A; for(int k=0;k<2;k++){ if(k==1&&film<=0.) break; vec3 rr=k==0?R:Rc, nn=k==0?N:Nc; float al=k==0?a:.0025, rs=dot(rr,S); float tt=clamp((dot(rr,A)*rs-dot(A,S))/max(dot(S,S)-rs*rs,1e-9),0.,1.); vec3 cl=A+S*tt; vec3 ce=dot(cl,rr)*rr-cl; cl+=ce*clamp(C.a/max(length(ce),1e-6),0.,1.); float dl=length(cl); vec3 L=cl/dl,H=normalize(L+V); float nL=dot(nn,L); if(nL<=0.) continue; float a1=clamp(al+C.a/(2.*dl)+length(S)/(3.*dl)*.0,0.,1.), nm=al/a1; float sp=D(max(dot(nn,H),0.),al)*nm*Vis(nL,k==0?nv:nvc,al)*nL; vec3 fF=k==0?f0+(1.-f0)*pow(1.-max(dot(V,H),0.),5.):vec3(cF*film); c+=C.rgb*fF*sp*2./(la*lb+dot(A,B)+1e-9)*(k==0?1.:.6); } }
  // the torch on the visitor's own head
  if(uHead.x>0.){ vec3 L=uHeadP-vP; float r2=dot(L,L); L/=sqrt(r2); float cone=smoothstep(uHead.z,uHead.y,dot(-L,normalize(uHeadC*0.+vec3(0,0,-1)))); float nl=max(dot(N,L),0.); vec3 H=normalize(L+V); vec3 E=uHeadC*uHead.x*cone/(r2+uHead.w); c+=E*nl*(dif*.318+(f0+(1.-f0)*pow(1.-max(dot(V,H),0.),5.))*D(max(dot(N,H),0.),max(a,.012))*Vis(max(nl,.02),nv,a)); if(film>0.){ float nc=max(dot(Nc,L),0.); c+=E*nc*cF*film*D(max(dot(Nc,normalize(L+V)),0.),.006)*Vis(max(nc,.02),nvc,.006)*.5; } }
#ifdef STRESS
  if(F==99) c=mix(c*.05/(1.+dot(c,vec3(.12))),c*.42,iron); // the analyser that shows the stress also stops the lamp's own glare
#endif
  c=c*ao+emi; c=mix(uFog.rgb,c,exp(-dist*uFog.a));
#ifdef WORDS
  gl_FragColor=vec4(c,gl_FragColor.a*uFade);
#else
  gl_FragColor=vec4(c,1.);
#endif
}`;
// the sizes of the row that is sawn open, written into the shaders that need them
const cutDefs = () => { const f = v => { const t = String(+v.toPrecision(9)); return /[.e]/.test(t) ? t : t + '.'; }; return { NR: SP.Z, SX: '(' + f(SP.X) + ')', SR: f(SP.R), CB: f(SP.cb), SB: f(SP.sb), RHO: f(SP.rho), PIT: f(SP.pit), RR: f(SP.rr), EO: f(SP.ends[0]), EI: f(SP.ends[1]), ES: f(SP.shaft[0] / 2e3), BO: f(SP.bo), BI: f(SP.bi) }; };
export const tb = Array.from({ length: 16 }, () => new Vector3());
export const shared = { uNz: { value: null }, uVW: { value: new Matrix3() }, uT: { value: 0 }, uLA: { value: Array.from({ length: NL }, () => new Vector3()) }, uLB: { value: Array.from({ length: NL }, () => new Vector3()) }, uLC: { value: Array.from({ length: NL }, () => new Vector4()) }, uHead: { value: new Vector4(1, .96, .80, .05) }, uHeadC: { value: new Vector3(1, .95, .86) }, uHeadP: { value: new Vector3(.06, .10, 0) }, uAmb: { value: new Vector4(.02, .022, .026, 1) }, uAmb2: { value: new Vector4(.01, .009, .008, 1) }, uFog: { value: new Vector4(0, 0, 0, 0) }, uTB: { value: tb }, uTBz: { value: new Vector4(-30, 174.4, 0, 0) }, uGrime: { value: new Vector4(.8, .5, 0, 0) }, uCutA: { value: new Vector4() }, uCutR: { value: new Vector4(-.262, 1.92, .0002, 0) } };
export function material(fin, pv, o = {}) {
  const words = fin === 'words', m = new ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, defines: { ...(o.cut || fin === 'stress' ? cutDefs() : {}), ...(words ? { WORDS: 1 } : {}), ...(o.cut ? { CUT: 1 } : {}), ...(o.cut === 'gap' ? { CUTG: 1 } : {}), ...(fin === 'field' ? { FIELD: 1 } : {}), ...(fin === 'stress' ? { STRESS: 1 } : {}) }, side: o.double ? DoubleSide : FrontSide, transparent: words || !!o.clear, depthWrite: !words, polygonOffset: words, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    uniforms: { ...shared, uPV: pv, uA: { value: new Matrix4() }, uSpin: { value: new Vector4(0, 0, 0, o.seed || 0) }, uBend: { value: o.bend ? 1 : 0 }, uWet: { value: o.wet || 0 }, uTint: { value: new Vector4(...(o.tint || [.55, .56, .55]), o.tintA ?? (o.tint ? 1 : 0)) }, uFin: { value: FIN[fin] ?? 0 }, uAx: { value: new Vector4(o.axis ? 1 : 0, 0, 0, 0) }, uFade: { value: 1 }, uTex: { value: o.tex || null }, ...(o.cut ? { uD: { value: new Matrix4() }, uCutR: shared.uCutR } : {}), ...(o.uniforms || {}) } });
  return m;
}
