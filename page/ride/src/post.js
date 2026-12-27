import { DEVELOP, NEAR } from './glsl.js';
export const DOWN = /* glsl */`varying vec2 vUv; uniform sampler2D tHdr; uniform vec2 uPxl; void main(){ vec3 c=vec3(0.); for(int i=0;i<4;i++){ vec2 o=vec2(float(i&1)*2.-1.,float(i>>1)*2.-1.); c+=min(texture2D(tHdr,vUv+o*uPxl).rgb,vec3(40.)); } gl_FragColor=vec4(c*.25,1.); }`;
export const EXPO = /* glsl */`uniform sampler2D tBloom,tPrev; uniform float uK; void main(){ float a=0.,w=0.; for(int j=0;j<6;j++) for(int i=0;i<4;i++){ vec2 p=(vec2(float(i),float(j))+.5)/vec2(4.,6.); vec3 c=textureLod(tBloom,p,4.).rgb; float k=1.-.5*length(p-.5); a+=k*log(max(dot(c,vec3(.25,.6,.15)),.002)); w+=k; } float l=exp(a/w); float e=clamp(.030/l,.7,1.7); e=mix(1.15,e,.4); float p=texelFetch(tPrev,ivec2(0),0).r; if(!(p>.01&&p<20.)) p=e; gl_FragColor=vec4(mix(p,e,uK)); }`;
export const POST = DEVELOP + NEAR + /* glsl */`varying vec2 vUv; uniform sampler2D tHdr,tBloom,tExp; uniform float uT,uFade,uUnder,uWet; uniform vec3 uFlow;
float h(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
vec3 bl(vec2 u,float l){ vec2 s=exp2(l)*4.*.5/vec2(textureSize(tHdr,0)); vec3 c=vec3(0.); for(int i=0;i<4;i++) c+=textureLod(tBloom,u+s*vec2(float(i&1)*2.-1.,float(i>>1)*2.-1.),l).rgb; return c*.25; }
void main(){ vec2 q=vUv*2.-1.; float asp=uRes.x/uRes.y;
  vec2 u=vUv; vec3 c=texture2D(tHdr,u).rgb;
  vec3 b=bl(u,1.)*.30+bl(u,2.5)*.30+bl(u,4.)*.25+bl(u,5.5)*.15; c=mix(c,b,.13); 
  float ex=texelFetch(tExp,ivec2(0),0).r; c*=ex*1.35;
  if(uUnder>.001){ float dn=.5+.5*q.y; vec3 w=mix(vec3(.004,.005,.006),vec3(.10,.11,.115),dn*dn)*(.5+.9*bl(.5+(u-.5)*.8+vec2(sin(q.y*7.+uT*2.),cos(q.x*6.+uT*1.7))*.02,3.).g*3.); float bub=smoothstep(.55,1.,h(floor((q+vec2(sin(uT+q.y*3.)*.03,-uT*.5))*vec2(asp,1.)*26.)))*.0; c=mix(c,w+bub,uUnder); }
  c=nearRed(c,vUv); c=grain(develop(c),gl_FragCoord.xy,uT); gl_FragColor=vec4(c*uFade,1.); }`;
