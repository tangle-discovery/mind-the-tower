import { toneGLSL } from './tone.js'; import { woundGLSL } from './wreck.js';
const cam = `uniform mat4 M;uniform vec4 C;uniform vec4 V;/*C: camera x, distance, z ; V: window centre x,z, px per m, aspect*/
vec2 plate(vec3 p){float d=p.y+C.y;return vec2(C.x+(p.x-C.x)*C.y/d,C.z+(p.z-C.z)*C.y/d);}`;
const noise = `float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}`;
const soft = noise + `float bn(vec2 q,int n){vec2 w=max(fwidth(q),vec2(1e-5));float f=max(w.x,w.y),a=.5,s=0.,k=0.;for(int i=0;i<n;i++){float g=1.-smoothstep(.30,.75,f);s+=a*mix(.5,vn(q),g);k+=a;q=mat2(2.,0.,0.,2.)*q+vec2(17.3,9.1);f*=2.;a*=.55;}return s/k;}`;
export const quadVS = `out vec2 uv;void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);uv=p*.5+.5;gl_Position=vec4(p,1.,1.);}`;

// The storm lid, dragged downwind for the length of the exposure, torn open once, low, behind the rotor
export const skyFS = `in vec2 uv;out vec4 o;uniform vec4 W;/*centre x,z, width,height in plate metres*/uniform vec4 C;uniform float t;${soft}
void main(){vec2 P=W.xy+(uv-.5)*W.zw;float x=(P.x+13.)/420.-.126,h=(P.y-C.z)/420.;float e=max(h,0.),d=t*.004;
 float l=log(e+.035);vec2 q=vec2((x-d)*1.15/(e+.30),l*2.1);float warp=bn(q*vec2(.8,.9)+3.,3);
 float big=bn(q*vec2(.9,1.)+vec2(warp*1.6,warp*.7),4),drag=bn(vec2(q.x*.55,l*7.+warp*2.6)+20.,4),fine=bn(vec2(q.x*.9,l*21.+big*5.)+40.,3);
 float lid=big*.62+drag*.38;float under=smoothstep(.36,.66,lid+.10*(fine-.5));
 vec3 deep=vec3(.0045,.0056,.0064),grey=vec3(.040,.0445,.0455);vec3 s=mix(deep,grey,under*(.30+1.0*exp(-e*3.2)));
 float haze=exp(-e*20.);s+=vec3(.030,.033,.033)*haze;
 vec2 c=vec2((x+.15)/.40,(e-.031-.022*(drag-.5)-.010*(x+.15))/.0125);float tear=exp(-c.x*c.x-c.y*c.y*.8);tear*=smoothstep(.30,.62,drag*.55+fine*.25+big*.25+.10);
 vec2 c2=vec2((x-.50)/.40,(e-.115-.02*(drag-.5))/.012);tear+=.10*exp(-c2.x*c2.x-c2.y*c2.y)*smoothstep(.3,.6,fine);
 s+=vec3(.40,.405,.36)*tear+vec3(.050,.053,.050)*exp(-c.x*c.x*.30-c.y*c.y*.035)*(.3+.7*under);
 o=vec4(s,1.);}`;

// The sea after eight seconds. Each wave keeps sinc(w T / 2) of its height, so the swell stays as a shadow and the chop is gone. Exact for the model's own waves.
export const seaVS = `layout(location=0)in vec2 g;${cam}uniform vec4 W[32];uniform float half_;out vec3 wp;out vec3 nn;out float dist;
void main(){float d=22.*pow(260.,g.y);float y=d-C.y;vec3 p=vec3(C.x+(V.x-C.x)*d/C.y+g.x*half_*d/C.y,y,0.);float e=0.,ex=0.,ey=0.;
 for(int i=0;i<32;i++){vec4 w=W[i];if(w.x==0.)break;float f=w.y*p.x+w.z*p.y+w.w;float s=sin(f),c=cos(f);e+=w.x*c;ex-=w.x*w.y*s;ey-=w.x*w.z*s;}
 p.z=e;wp=p;nn=normalize(vec3(-ex,-ey,1.));dist=d;gl_Position=M*vec4(p,1.);}`;
export const seaFS = `in vec3 wp;in vec3 nn;in float dist;out vec4 o;uniform vec4 C;uniform vec4 V;uniform vec2 R;uniform float t,V0,sig,horizon,land;uniform vec4 L;uniform sampler2D A;${soft}
void main(){
 if(land>.5){vec2 q=wp.xy;float fl=L.w*5200./(dot(L.xyz-wp,L.xyz-wp)+4200.),b1=bn(q*vec2(.035,.05),4),b2=bn(q*vec2(1.7,.6),3),row=.5+.5*sin(q.y*2.1+b1*3.);float near=exp(-max(dist-40.,0.)/160.);/* a field at night: stubble in rows, lit by the flash */
  vec3 g=vec3(.0050,.0056,.0052)*(.6+b1)+vec3(.34,.325,.285)*fl*(.045+.20*b2*b2*(.55+.45*row*near))*(.55+.7*b1);g=mix(g,vec3(.016,.0175,.0175),smoothstep(300.,3000.,dist)*.9);o=vec4(g,1.);return;}
 vec3 v=normalize(vec3(C.x,-C.y,C.z)-wp);vec2 q=wp.xy;vec2 uv=gl_FragCoord.xy/R;float below=horizon-uv.y;
 vec3 n=normalize(nn*vec3(7.,7.,1.));float gl=clamp(dot(n,v),0.,1.);float F=.03+.80*pow(1.-gl,4.);
 // a rough sea throws a tall streak of what stands above it: many slopes, one long exposure
 vec3 r=vec3(0.);float ws=0.;float wob=(n.x)*.05;for(int i=0;i<12;i++){float k=.35*pow(1.42,float(i));float y=horizon+.004+below*k;float w=exp(-float(i)*.13)*step(y,1.02);float sp=(.0025+.010*float(i)/12.)*(.6+below*6.);r+=w*(texture(A,vec2(uv.x+wob-sp,y)).rgb+texture(A,vec2(uv.x+wob+sp,y)).rgb)*.5;ws+=w;}r/=max(ws,.001);
 vec3 c=vec3(.0045,.0066,.0070)+r*F*1.25;
 // foam: crests that broke during the exposure ran with the wind and left bands of white smoke
 float b1=bn(vec2(q.x*.0075-t*.018,q.y*.050+bn(q*vec2(.004,.02),2)*2.2),4),b2=bn(vec2(q.x*.020-t*.05,q.y*.19)+31.,3);float crest=clamp(wp.z/(sig+.2)*.55+n.y*-1.1+.5,0.,1.);
 float foam=smoothstep(.50,.82,b1*.62+b2*.30+crest*.24)*(.35+.65*clamp(V0/18.,0.,1.2));
 float rad=length(q);float ring=exp(-max(rad-4.6,0.)/3.6)*1.25;float wake=step(0.,q.x)*exp(-q.y*q.y/(2.*pow(3.4+.13*q.x,2.)))*exp(-q.x/75.)*.75*(.6+.8*b2);foam=foam*.75+ring+wake;
 float fl=L.w*5200./(dot(L.xyz-wp,L.xyz-wp)+4200.);vec3 white=vec3(.050,.056,.057)+vec3(.34,.325,.285)*fl;c*=.55+.9*smoothstep(.25,.75,b1);c=mix(c,white,1.-exp(-foam*1.3));
 float far=smoothstep(350.,3600.,dist);c=mix(c,vec3(.040,.044,.044)+r*.25,far*.9);o=vec4(c,1.);}`;
// spray and spindrift that never stood still: light hangs over the water, thickest where the flash reaches it
export const mistFS = `in vec2 uv;out vec4 o;uniform vec4 W,C;uniform float t,sig,V0;${soft}
void main(){vec2 P=W.xy+(uv-.5)*W.zw;float h=P.y-C.z+5.;float n=bn(vec2(P.x*.011-t*.05,P.y*.075)+5.,3),n2=bn(vec2(P.x*.035-t*.13,P.y*.16)+9.,3);float k=clamp(V0/14.,.3,2.);
 float a=exp(-max(h,0.)/(5.+5.*n*k))*smoothstep(-16.,0.,h)*(.02+.62*n*n)*k*.34;vec2 q=vec2(P.x-1.,P.y-1.-C.w);float pile=exp(-q.x*q.x/150.-max(q.y,0.)*max(q.y,0.)/(26.+20.*n2)-min(q.y,0.)*min(q.y,0.)/18.)*(.25+.95*n2);
 float lit=exp(-pow((P.x+20.)/90.,2.));vec3 c=mix(vec3(.060,.066,.066),vec3(.25,.242,.22),clamp(lit*.45+pile*.6,0.,1.));a=clamp(a+pile*.62,0.,.92);o=vec4(c*a,a);}`;

// opaque painted steel: tower, transition piece, nacelle. a: x,y,z,kind  n: normal
export const solidVS = `layout(location=0)in vec4 a;layout(location=1)in vec3 n;${cam}uniform float fa[24];uniform float ss[24];uniform vec4 T;/*tilt pitch, z0, z1*/uniform mat4 Q;uniform float nac;uniform vec2 dent;uniform vec4 fold;/*height, angle, radius there, sway there*/out vec3 wp,nn;out float kind,hz;${woundGLSL}
void main(){vec3 p=a.xyz,m=n;hz=a.z+(nac>.5?1e3:0.);if(nac>.5){p=(Q*vec4(p,1.)).xyz;m=mat3(Q)*m;}else{float f=clamp((p.z-T.y)/(T.z-T.y),0.,1.)*23.;int i=int(min(f,22.));float u=f-float(i);p.x+=mix(fa[i],fa[i+1],u);p.y+=mix(ss[i],ss[i+1],u);if(dent.y>0.||fold.z>0.){p.x-=fold.w;p=wound(p,m,vec2(dent.x,dent.y*step(a.w,.5)),fold.xyz);p.x+=fold.w;}}wp=p;nn=m;kind=a.w;gl_Position=M*vec4(p,1.);}`;
export const solidFS = `in vec3 wp,nn;in float kind,hz;uniform float above;out vec4 o;uniform vec4 L;uniform vec4 L2;uniform float amb,sig,level;uniform vec2 scar;${noise}
void main(){if(hz<above)discard;vec3 n=normalize(nn);vec3 al=vec3(.40,.41,.405);if(kind>1.5)al=vec3(.10);else if(kind>.5)al=vec3(.78,.47,.03);
 float z=wp.z;float run=vn(vec2(atan(wp.y,wp.x)*9.,z*.05));float grime=.80+.20*vn(vec2(atan(wp.y,wp.x)*26.,z*.13));if(kind<.5)al*=grime*(.93+.07*run);
 else if(kind<1.5){float rust=smoothstep(.6,.9,vn(vec2(atan(wp.y,wp.x)*20.,z*.22)));al=mix(al,vec3(.20,.09,.04),rust*.45*smoothstep(15.,3.,z));al=mix(al,vec3(.018,.026,.018),smoothstep(5.5,2.5,z+2.*run));}
 if(scar.y>0.){vec2 q=vec2(wp.y+1.2,(z-scar.x)*.55);float d=length(q)+1.1*vn(vec2(wp.y*3.,z*2.));al=mix(al*.16,al,smoothstep(.7,2.4,d));float a2=atan(wp.y,-wp.x),up_=step(wp.x,0.);/* the red of the tip, rubbed off along the way the blade went */float rub=up_*smoothstep(-.55,-.1,a2)*smoothstep(1.5,.3,a2)*smoothstep(.55,.95,vn(vec2(wp.y*.5,z*3.4))+.55*exp(-pow((z-scar.x+.25*wp.y)*.42,2.)));al=mix(al,vec3(.75,.055,.03),rub*.85*smoothstep(5.,1.5,abs(z-scar.x)));}float seam=kind<.5?smoothstep(.10,.0,abs(fract((z-15.)/12.94+.5)-.5)*12.94):0.;al*=1.-.35*seam;
 vec3 c=al*(vec3(.030,.034,.036)+vec3(.075,.079,.075)*max(0.,-n.y*.35+.35)*smoothstep(130.,10.,z)+vec3(.05,.053,.05)*max(0.,n.x)*.6)*amb;
 vec3 l=L.xyz-wp;float ld=length(l);l/=ld;float d=max(dot(n,l),0.);c+=al*L.w*d*min(2.2,58000./(ld*ld))*vec3(1.,.95,.87);
 vec3 l2=L2.xyz-wp;float r2=dot(l2,l2);c+=al*L2.w*max(dot(n,normalize(l2)),0.)*60./(r2+30.)*vec3(1.,.95,.88);
 float wet=smoothstep(level+sig*1.7,level-sig*1.3,z);c=mix(c,vec3(.20,.205,.195),wet*.82*step(-40.,z)*step(kind,1.9));
 o=vec4(c,1.);}`;

const row = `uniform sampler2D B;vec4 st(int j,int r){return texelFetch(B,ivec2(j,r),0);}`;
export const bladeVS = `layout(location=0)in vec4 a;/*station, along chord m, thickness m, -*/layout(location=1)in vec2 n;layout(location=2)in vec4 I;/*row, weight, live, cut*/${cam}${row}uniform int NS;out vec3 nn;out float sp;out vec3 wp;flat out vec3 iw;
void main(){int r=int(I.x),j=int(a.x);vec4 s=st(j,r),m=st(NS,r);float c=cos(m.x),q=sin(m.x),cf=cos(m.y),sf=sin(m.y);
 vec3 ax=vec3(cf,0.,-sf),e1=vec3(sf,0.,cf),e2=vec3(0.,-1.,0.);vec3 er=c*e1+q*e2,et=-q*e1+c*e2;vec3 nd=.99756*ax+.06976*er;
 float ct=cos(s.w),sn=sin(s.w);vec3 te=-(ct*et-sn*nd),su=ct*nd+sn*et;vec3 p=s.xyz+te*a.y+su*a.z;nn=te*n.x+su*n.y;sp=a.x/float(NS-1);wp=p;iw=I.yzw;gl_Position=M*vec4(p,1.);}`;
export const bladeFS = `in vec3 nn;in float sp;in vec3 wp;flat in vec3 iw;out vec4 o;uniform vec4 C;uniform vec4 L;uniform float px;uniform float gain;uniform vec4 tint;
void main(){if(sp>abs(iw.z)&&iw.z>0.||sp<-iw.z&&iw.z<0.)discard;vec3 n=normalize(nn),l=normalize(L.xyz-wp),v=normalize(vec3(C.x,-C.y,C.z)-wp);float d=max(dot(n,l),0.);float rim=pow(1.-abs(dot(n,v)),2.);
 float ld=length(L.xyz-wp);float k=(.05+.50*d+1.1*rim)*iw.x*(.22+.78*smoothstep(0.,.5,sp))*min(3.,58000./(ld*ld));vec3 c=mix(vec3(1.,.955,.875),vec3(1.,.90,.74),iw.y)*k;float red=smoothstep(.898,.901,sp)*smoothstep(.951,.948,sp)+smoothstep(.972,.975,sp);c=mix(c,vec3(2.9,.30,.11)*(k*.75+.35*iw.x),red);c=mix(c,tint.rgb*dot(c,vec3(.33)),tint.a);o=vec4(c*gain,0.);}`;
// The open shutter: each patch of plate is lit for as long as the blade dwelt over it. E = width / |d(plate)/d(time, span)|
export const veilVS = `layout(location=0)in vec2 g;${cam}${row}uniform int NS,KR,K0,KN;uniform float ds;uniform sampler2D G;/*chord, rthick by station*/uniform vec3 cut;/*where each blade ends*/out float det,wd,age,sp;flat out float end_;
int rw(int i){return i>=KN-1?KR*3+gl_InstanceID:((K0+i)%KR)*3+gl_InstanceID;}
void main(){int i=int(g.x),j=int(g.y),r=rw(i);vec4 s=st(j,r);vec2 P=plate(s.xyz);int a=max(i-1,0),b=min(i+1,KN-1);if(b==KN-1&&i<KN-1&&a<i)b=i;if(i==KN-1){a=KN-3;b=KN-2;}
 vec2 pt=(plate(st(j,rw(b)).xyz)-plate(st(j,rw(a)).xyz))/float(b-a);int c=max(j-2,0),d=min(j+2,NS-1);vec2 ps=(plate(st(d,r).xyz)-plate(st(c,r).xyz))/float(d-c);
 det=pt.x*ps.y-pt.y*ps.x;vec2 cg=texelFetch(G,ivec2(j,0),0).xy;wd=cg.x*mix(cg.y,1.,abs(sin(s.w)))*ds;age=float(KN-1-i);end_=cut[gl_InstanceID];sp=float(j)/float(NS-1);gl_Position=M*vec4(s.xyz,1.);}`;
export const veilFS = `in float det,wd,age,sp;flat in float end_;out vec4 o;uniform float gain,turn,rim;void main(){if(sp>end_)discard;float E=wd/sqrt(det*det+wd*wd*.6);float f=smoothstep(turn+6.,turn-2.,age);float red=smoothstep(.898,.901,sp)*smoothstep(.951,.948,sp)+smoothstep(.972,.975,sp);o=vec4(mix(vec3(.80,.90,1.),vec3(2.4,.24,.09),red*rim)*E*f*gain,0.);}`;

export const lineVS = `layout(location=0)in vec4 a;layout(location=1)in vec4 b;layout(location=2)in vec2 w;/*brightness at a and b*/uniform vec2 S;uniform float wide;${cam}out float u,k;out float along;
void main(){float e=float(gl_VertexID&1),s=gl_VertexID<2?-1.:1.;
 vec4 A=M*vec4(a.xyz,1.),B=M*vec4(b.xyz,1.);vec2 pa=A.xy/A.w*S,pb=B.xy/B.w*S,d=pb-pa;float l=length(d);d=l>1e-4?d/l:vec2(1,0);vec2 n=vec2(-d.y,d.x);float r=wide+1.;
 vec4 P=mix(A,B,e);P.xy+=(n*s*r+d*(e*2.-1.)*.35)/S*P.w;gl_Position=P;u=s*r;k=mix(w.x,w.y,e);along=e;}`;
export const threadVS = `layout(location=0)in vec4 a;layout(location=1)in vec4 b;layout(location=2)in vec4 c;layout(location=3)in vec4 d;uniform vec2 S;uniform float wide;${cam}out float u,k;out float along;
vec4 cr(float t){vec4 r=.5*((2.*b)+(c-a)*t+(2.*a-5.*b+4.*c-d)*t*t+(3.*b-a-3.*c+d)*t*t*t);r.w=mix(b.w,c.w,t);return r;}
void main(){float t=float(gl_VertexID>>1)/4.,s=(gl_VertexID&1)==0?-1.:1.;vec4 q=cr(t),q0=cr(t-.06),q1=cr(t+.06);vec4 P=M*vec4(q.xyz,1.),A=M*vec4(q0.xyz,1.),B=M*vec4(q1.xyz,1.);vec2 e=(B.xy/B.w-A.xy/A.w)*S;float l=length(e);e=l>1e-5?e/l:vec2(1,0);float r=wide+1.;
 P.xy+=vec2(-e.y,e.x)*s*r/S*P.w;gl_Position=P;u=s*r;k=(b.w==0.||c.w==0.)?0.:q.w;along=0.;}`;
export const lineFS = `in float u,k;in float along;out vec4 o;uniform vec3 col;uniform float wide;void main(){float g=exp(-u*u/(wide*wide*.55));o=vec4(col*k*g,0.);}`;

export const manVS = `${cam}uniform vec4 P;/*foot, height*/out vec2 q;void main(){vec2 c=vec2((gl_VertexID&1)==0?-1.:1.,gl_VertexID<2?0.:1.);q=vec2(c.x*.6,c.y*1.15);gl_Position=M*vec4(P.x+q.x*P.w,P.y,P.z+q.y*P.w,1.);}`;
export const manFS = `in vec2 q;out vec4 o;uniform float px;uniform float lit;float cap(vec2 p,vec2 a,vec2 b,float r){vec2 e=b-a;float h=clamp(dot(p-a,e)/dot(e,e),0.,1.);return length(p-a-e*h)-r;}
void main(){vec2 p=q;float d=cap(p,vec2(.045,.93),vec2(.05,.94),.062);d=min(d,cap(p,vec2(.0,.56),vec2(.035,.78),.095));d=min(d,cap(p,vec2(-.03,.50),vec2(-.10,.05),.052));d=min(d,cap(p,vec2(.03,.50),vec2(.08,.05),.052));
 d=min(d,cap(p,vec2(.0,.79),vec2(-.10,.60),.036));d=min(d,cap(p,vec2(-.10,.60),vec2(-.20,.54),.032));d=min(d,cap(p,vec2(-.12,.02),vec2(-.15,.02),.03));d=min(d,cap(p,vec2(.07,.02),vec2(.04,.02),.03));
 float a=smoothstep(px,-px,d);if(a<.02)discard;float hel=step(.93,p.y);float band=smoothstep(.012,.0,abs(p.y-.62))+smoothstep(.012,.0,abs(p.y-.16));vec3 c=mix(vec3(.62,.16,.03),vec3(.85,.82,.72),hel);c=mix(c,vec3(1.3),clamp(band,0.,1.)*.8);
 c*=(.25+.9*smoothstep(.12,-.14,p.x))*lit;o=vec4(c*a,a);}`;

// Radiograph: every closed body adds its far faces and takes away its near ones, which leaves metres of metal along the ray
export const rayVS = `layout(location=0)in vec3 a;${cam}uniform mat4 Q;uniform float fa[24];uniform vec4 T;uniform float bend;out float dd;flat out float oc;void main(){vec4 p=Q*vec4(a,1.);if(bend>.5){float f=clamp((p.z-T.y)/(T.z-T.y),0.,1.)*23.;int i=int(min(f,22.));p.x+=mix(fa[i],fa[i+1],f-float(i));}dd=p.y;oc=0.;gl_Position=M*vec4(p.xyz,1.);}`;
// Clamping the depth keeps only the metal inside a slab around the shaft plane: the radiograph narrows into a tomogram, exactly.
export const rayFS = `in float dd;uniform vec4 ch;uniform float slab,mid;flat in float oc;out vec4 o;/* the third number only counts: in at a face, out at a face, so a ray through whole bodies ends at nought */void main(){float d=clamp(dd-mid,-slab,slab)-clamp(oc-mid,-slab,slab)/*measured from the body's own middle: it cancels, and keeps the sum small*/,k=gl_FrontFacing?-1.:1.;o=vec4(ch.r*d*k,ch.g*d*k,k,ch.a*d*k);}`;
export const cadVS = `layout(location=0)in vec3 a;layout(location=1)in vec3 m0;layout(location=2)in vec3 m1;layout(location=3)in vec3 m2;layout(location=4)in vec3 m3;${cam}uniform mat4 Q;uniform float fa[24];uniform vec4 T;uniform float bend,slab,mid;uniform vec3 half_;out float dd;flat out float oc;
void main(){vec4 p=Q*vec4(m0*a.x+m1*a.y+m2*a.z+m3,1.);oc=(Q*vec4(m0*half_.x+m1*half_.y+m2*half_.z+m3,1.)).y;if(abs(oc-mid)>slab+length(vec3(length(m0)*half_.x,length(m1)*half_.y,length(m2)*half_.z))){gl_Position=vec4(9.,9.,9.,1.);dd=0.;return;}if(bend>.5){float f=clamp((p.z-T.y)/(T.z-T.y),0.,1.)*23.;int i=int(min(f,22.));p.x+=mix(fa[i],fa[i+1],f-float(i));}dd=p.y;gl_Position=M*vec4(p.xyz,1.);}`;
export const rayBladeFS = `in vec3 nn;in float sp;in vec3 wp;flat in vec3 iw;out vec4 o;uniform float gain,slab;void main(){if(sp>iw.z)discard;float d=clamp(wp.y,-slab,slab);if(gl_FrontFacing)d=-d;o=vec4(0.,0.,0.,d*gain*iw.x);}`;

export const downFS = `in vec2 uv;out vec4 o;uniform sampler2D A;uniform vec2 e;uniform float th;void main(){vec3 c=texture(A,uv+e*vec2(-1,-1)).rgb+texture(A,uv+e*vec2(1,-1)).rgb+texture(A,uv+e*vec2(-1,1)).rgb+texture(A,uv+e).rgb;c*=.25;if(th>0.)c=max(c-th,0.)/(1.+.25*max(c-th,0.));o=vec4(min(c,vec3(20.)),1.);}`;
export const upFS = `in vec2 uv;out vec4 o;uniform sampler2D A;uniform vec2 e;uniform float k;void main(){vec3 c=texture(A,uv).rgb*4.;c+=2.*(texture(A,uv+e*vec2(1,0)).rgb+texture(A,uv-e*vec2(1,0)).rgb+texture(A,uv+e*vec2(0,1)).rgb+texture(A,uv-e*vec2(0,1)).rgb);c+=texture(A,uv+e).rgb+texture(A,uv-e).rgb+texture(A,uv+e*vec2(1,-1)).rgb+texture(A,uv+e*vec2(-1,1)).rgb;o=vec4(c/16.*k,1.);}`;
export const developFS = `in vec2 uv;out vec4 o;uniform sampler2D A,G,X;uniform vec2 R;uniform float t,xr,ex,asp,deep,bed,wash;uniform vec3 mu;uniform vec4 W,spot;${noise}${toneGLSL}
vec4 plate(vec2 p){vec4 m=texture(X,p);if(abs(m.b)>.03){vec2 e=1./vec2(textureSize(X,0));vec4 a=vec4(0.);float w=0.;for(int i=1;i<9;i++)for(int k=0;k<4;k++){vec2 d=k==0?vec2(1,0):k==1?vec2(-1,0):k==2?vec2(0,1):vec2(0,-1);vec4 q=texture(X,p+d*e*float(i));if(abs(q.b)<.03){float g=1./float(i*i);a+=q*g;w+=g;}}if(w>0.)m=a/w;}return max(m,0.);}/* a ray that met an open seam in the CAD is not believed; its neighbours are */
void main(){vec3 c=texture(A,uv).rgb;c+=texture(G,uv).rgb*.16;c*=ex;
 vec2 PP=W.xy+(uv-.5)*W.zw;float under=deep*smoothstep(1.,-9.,PP.y);
 if(under>0.){float d=-PP.y,hole=max(0.,wash-max(abs(PP.x)-5.,0.)*.55)*(1.+.05*sin(PP.x*.9)),bb=bed-hole,soil=smoothstep(bb+.25,bb-.25,PP.y);float n=vn(PP*vec2(.35,2.3))*.5+vn(PP*vec2(1.7,7.))*.3+vn(PP*6.)*.2;float lay=vn(vec2(PP.x*.012,PP.y*.21+3.));
  vec3 water=vec3(.019,.027,.029)*exp(-d*.05)*(.7+.6*vn(PP*vec2(.03,.12)+t*.05));vec3 mud=vec3(.046,.043,.037)*(.25+1.1*n)*(.35+1.1*lay)*exp(-(d+bed)*.010);mud+=vec3(.075,.071,.062)*exp(-pow((PP.y-bb+.2)*1.1,2.))*(.4+.9*n);
  c=mix(c,c*.10+mix(water,mud,soil),under);}
 float dist=length((uv-spot.xy)*vec2(asp,1.));float disc=spot.w*smoothstep(spot.z,spot.z*.80,dist);float hard=max(max(xr,disc),under);
 if(hard>0.){vec4 m=plate(uv);float a=m.r*mu.x+m.g*mu.y+m.a*.55;float s=1.-exp(-a);vec3 ray=vec3(.83,.93,.98)*s*.62+vec3(1.,.60,.24)*(1.-exp(-m.g*mu.y))*.22;c=mix(c,c*mix(.05+.10*(1.-s),1.-.5*s,under*(1.-max(xr,disc)))+ray,hard);}
 vec2 q=uv-.5;c*=1.-.55*dot(q,q)*vec2(1.,.8).x;c=film(c);
 c=grain(onGlass(c),uv*R,t);
 o=vec4(c,1.);}`;
