// The weather on the machine: what rain, salt and years leave on a painted face, the low bar of the horizon lying along everything wet, the lamps that burn outside, and the shadow of the blades going by. For the machine's own material: four pieces of shader and the values they read.
import { Vector4, Vector3 } from 'three';
export const LAMPS = 8;
export function makeWet(U) {
  const rot = [new Vector4(0, 0, 150, 0), new Vector4(1, 0, 0, 0), new Vector4(0, 0, 1, 0)], lamp = Array.from({ length: LAMPS }, () => new Vector4(0, 0, -999, 0)), tint = Array.from({ length: LAMPS }, () => new Vector3(1, .86, .62));
  const uniforms = { wSun: U.uSun, wSunCol: U.uSunCol, wKey: U.uKey, wDay: U.uDay, wT: U.uT, wNoise: U.uNoise, wRot: { value: rot }, wLamp: { value: lamp }, wTint: { value: tint }, wEye: U.uCam };
  return { uniforms, rot, lamp, tint,
    // hub: where the rotor turns, axis: its line, up: blade 1 now (all in the world)
    turn(hub, axis, blade) { rot[0].set(hub.x, hub.y, hub.z, 0); rot[1].set(axis.x, axis.y, axis.z, 0); rot[2].set(blade.x, blade.y, blade.z, 0); },
    pars: /* glsl */`
uniform vec3 wSun,wSunCol,wKey,wEye; uniform float wDay,wT; uniform sampler2D wNoise; uniform vec4 wRot[3]; uniform vec4 wLamp[${LAMPS}]; uniform vec3 wTint[${LAMPS}];
float wetFilm=0.;
// P: the point in the world, N: its normal there, Q: the point in the frame of the part at rest (metres), so that marks stay where they are when it turns; out1: 1 for a face the rain reaches
void wetPaint(inout vec3 alb,inout float rough,vec3 P,vec3 N,vec3 Q,float out1){ if(out1<.01) return; float side=1.-smoothstep(.45,.85,abs(N.z)), r=length(P.xy); bool pile=r<5.9&&P.z<145.; vec2 tn=vec2(-N.y,N.x); float a=pile?atan(P.y,P.x)*5.:dot(Q.xy,tn/max(length(tn),.05)), z=pile?P.z:Q.z;
  float s1=texture2D(wNoise,vec2(a/6.3,z/110.)).a, s2=texture2D(wNoise,vec2(a/1.7+.3,z/31.)).a, s3=texture2D(wNoise,vec2(a/9.,z/7.)).a, line=smoothstep(.50,.70,s1*.45+s2*.55), run=.30; 
  // water comes off an edge and takes the dirt along: strongest just below, gone after some metres
  if(pile){ float e=z<15.?15.-z:z<41.?41.-z:z<67.?67.-z:z<106.?106.-z:145.-z; run=.16+.95*exp(-e/5.5); } else run=.55;
  float dirt=line*run*side*out1; alb*=mix(vec3(1.),vec3(.62,.60,.55),dirt*.85);
  // salt: a dull bloom where spray dries, from the water up to some thirty metres, whitest under the platform
  if(P.z<60.){ float salt=smoothstep(.44,.66,s3*.6+s1*.4)*exp(-max(P.z-6.,0.)/17.)*out1; alb=mix(alb,vec3(.60,.62,.62),salt*.34*(1.-dirt)); }
  // the splash zone: growth below the highest waves
  if(pile&&P.z<5.5){ float g=smoothstep(4.6,1.2,P.z+(s3-.5)*3.6); alb=mix(alb,vec3(.030,.042,.022),g*.88); rough=mix(rough,.30,g); }
  // a film that never dries in this weather, and rivulets in it that crawl down
  float riv=texture2D(wNoise,vec2(a*1.9+s2*.3,z*.22+wT*.22)).a; riv=smoothstep(.56,.70,riv)*side; wetFilm=out1*(.55+.45*riv); alb*=1.-.16*out1; rough=mix(rough,.10+.16*s2,wetFilm*.75); }
// the bar over the horizon, seen in the wet paint and falling on it from one side; and the lamps
vec3 wetLight(vec3 P,vec3 N,vec3 V,vec3 alb,float rough,float out1){ if(out1<.01) return vec3(0.); vec2 h=normalize(wSun.xy); vec3 R=reflect(-V,N); float nv=clamp(dot(N,V),.02,1.), F=.035+.965*pow(1.-nv,5.), s=.05+rough*.42, da=mod(atan(R.y,R.x)-.733+3.14159265,6.2831853)-3.14159265, q=da/(.68+s*.6); q*=q; float el=(asin(clamp(R.z,-1.,1.))-.045)/s, bar=exp(-q*q)*exp(-el*el)*.055/s*1.4, w=dot(N,vec3(h,0.))*.5+.5;
  vec3 c=wSunCol*(.40*bar*F*(1.+2.2*wetFilm)+alb*.020*w*w*w)*out1; for(int i=0;i<${LAMPS};i++){ vec3 L=wLamp[i].xyz-P; float d2=dot(L,L); if(d2<900.&&wLamp[i].w>0.){ float d=sqrt(d2), nl=max(dot(N,L/d),0.); vec3 hf=normalize(L/d+V); float sp=pow(max(dot(N,hf),0.),60.)*wetFilm*1.6; c+=wTint[i]*wLamp[i].w*nl*(alb+sp)/(d2+.15); } } return c; }
// how much of the low sun is left when a blade stands before it; 1 in the open
float bladeShade(vec3 P){ vec3 A=wRot[1].xyz; float k=dot(wKey,A); if(abs(k)<.02) return 1.; float t=dot(wRot[0].xyz-P,A)/k; if(t<1.) return 1.; vec3 X=P+wKey*t-wRot[0].xyz, up=wRot[2].xyz, le=cross(up,A); float r=length(X); if(r>121.||r<3.) return 1.; float f=atan(dot(X,le),dot(X,up)), d=(mod(f+1.04719755,2.0943951)-1.04719755)*r, w=.5*(r<25.?5.6:mix(5.8,1.1,(r-25.)/96.)), p=.05+t*.0065; return smoothstep(w-p,w+p,abs(d)); }
` };
}
