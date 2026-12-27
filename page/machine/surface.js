// The machine's surfaces: three's own standard material, fed from the machine's textures.
import { ShaderChunk } from 'three';
const HEAD = `
attribute vec4 aP;
uniform highp sampler2D tInst, tKind, tMove; uniform sampler2D tLit; uniform highp sampler2D tBend; uniform vec4 uAxis[3]; uniform vec4 uBent; uniform vec3 uBroken; varying float vLoose; uniform float uLoad[122]; uniform float uSpin, uNudge; uniform vec3 uShaft; flat varying float vLoad; uniform highp usampler2D tVis, tDraw;
#ifndef GL_ANGLE_multi_draw
uniform int _gl_DrawID;
#define gl_DrawID _gl_DrawID
#endif
flat varying vec4 vCol; flat varying vec4 vMat; varying vec3 vObj; varying vec3 vWld; varying vec3 vNob; varying vec3 vRest; varying vec3 vN; flat varying float vOut;
vec3 unoct(float w){ vec2 e=vec2(mod(w,256.),floor(w/256.)); e=(e-128.)/127.; vec3 v=vec3(e,1.-abs(e.x)-abs(e.y)); if(v.z<0.) v.xy=(1.-abs(v.yx))*vec2(v.x<0.?-1.:1.,v.y<0.?-1.:1.); return normalize(v); }
ivec2 at2(int i,int w){ return ivec2(i%w,i/w); }
`;
// the moves of a bent blade stand station by station in tBend; a tower leans by a shift that grows with the height
const BENT = `
  vLoose=-1.;
  if(uBent.x>.5&&mk.w>.5){ vec4 X=rest*vec4(oP,1.); int n=int(uBent.y); if(mk.w<3.5){ int b=int(mk.w-.5); float s=dot(uAxis[b],X), f=clamp(s,0.,.9999)*uBent.y-clamp(s,0.,.9999), t=fract(f); int i=int(f); vec4 A0=mix(texelFetch(tBend,ivec2(i,b*3),0),texelFetch(tBend,ivec2(i+1,b*3),0),t), A1=mix(texelFetch(tBend,ivec2(i,b*3+1),0),texelFetch(tBend,ivec2(i+1,b*3+1),0),t), A2=mix(texelFetch(tBend,ivec2(i,b*3+2),0),texelFetch(tBend,ivec2(i+1,b*3+2),0),t); mo=mat4(vec4(A0.x,A1.x,A2.x,0.),vec4(A0.y,A1.y,A2.y,0.),vec4(A0.z,A1.z,A2.z,0.),vec4(vec3(A0.w,A1.w,A2.w)+mk.xyz,1.)); vLoose=s-(b==0?uBroken.x:b==1?uBroken.y:uBroken.z); }
    else { float f=clamp((X.z-uBent.z)/uBent.w,0.,.9999)*(uBent.y-1.); int i=int(f); mo[3].xy+=mix(texelFetch(tBend,ivec2(i,9),0).xy,texelFetch(tBend,ivec2(i+1,9),0).xy,fract(f)); } }
`;
const BATCH = `
  int base=int(texelFetch(tDraw,at2(gl_DrawID,2048),0).r), id=int(texelFetch(tVis,at2(base+gl_InstanceID,2048),0).r);
  ivec2 q=ivec2((id%512)*4,id/512); vec4 r0=texelFetch(tInst,q,0), r1=texelFetch(tInst,q+ivec2(1,0),0), r2=texelFetch(tInst,q+ivec2(2,0),0), r3=texelFetch(tInst,q+ivec2(3,0),0);
  vec3 oP, oN=unoct(aP.w);
  int k=int(r3.x+.5), mv=int(r3.y+.5); ivec2 kq=ivec2((k%512)*3,k/512); vec4 k0=texelFetch(tKind,kq,0), k1=texelFetch(tKind,kq+ivec2(1,0),0), k2=texelFetch(tKind,kq+ivec2(2,0),0);
  oP=k0.xyz+aP.xyz*k0.w; vLoad=0.; if(k2.w>.5){ int r=int(float(id)+1.5-k2.w); vLoad=uLoad[clamp(r,0,121)]; float a=uSpin*sign(dot(vec3(r0.z,r1.z,r2.z),uShaft)), c=cos(a), s=sin(a); oP.xy=vec2(c*oP.x-s*oP.y,s*oP.x+c*oP.y); oN.xy=vec2(c*oN.x-s*oN.y,s*oN.x+c*oN.y); }
  vec4 mk=texelFetch(tMove,ivec2(4,mv),0);
  mat4 mo=mat4(texelFetch(tMove,ivec2(0,mv),0),texelFetch(tMove,ivec2(1,mv),0),texelFetch(tMove,ivec2(2,mv),0),texelFetch(tMove,ivec2(3,mv),0));
  mat4 rest=mat4(vec4(r0.x,r1.x,r2.x,0.),vec4(r0.y,r1.y,r2.y,0.),vec4(r0.z,r1.z,r2.z,0.),vec4(r0.w,r1.w,r2.w,1.));${BENT}  mat4 batchingMatrix=mo*rest; int lt=int(texelFetch(tLit,at2(id,2048),0).r*255.+.5);
  vCol=k1; vMat=vec4(k2.x,k2.y,r3.w,float(lt%128)/127.); vOut=float(lt/128); vWld=(batchingMatrix*vec4(oP,1.)).xyz; vN=mat3(batchingMatrix)*oN;`;
export const VERT = s => s.replace('#include <common>', '#include <common>\n' + HEAD).replace('#include <batching_pars_vertex>', '').replace('#include <batching_vertex>', BATCH).replace('#include <beginnormal_vertex>', 'vec3 objectNormal=oN; vNob=unoct(aP.w);').replace('#include <begin_vertex>', 'vec3 transformed=oP; vObj=k0.xyz+aP.xyz*k0.w; vRest=(rest*vec4(transformed,1.)).xyz;').replace('#include <project_vertex>', '#include <project_vertex>\n{ float sk=mod(floor(k2.y/64.+1e-3),4.); if(sk>.5) gl_Position=projectionMatrix*vec4(mvPosition.xyz*(1.-uNudge*sk),1.); }') // paint, letters and stripes are drawn a hair nearer: the same place on the screen, but in front of what they lie on
  ;
const PARS = `
flat varying vec4 vCol; flat varying vec4 vMat; varying vec3 vObj; varying vec3 vWld; varying vec3 vNob; varying vec3 vRest; varying vec3 vN; flat varying float vOut; varying float vLoose; flat varying float vLoad; uniform vec4 uCut, uHole; uniform vec3 uEye; uniform float uLight, uDry;
`;
// what is sawn away, what is looked through, and what a sawn face is made of
const START = `
  int fam=int(mod(vMat.y,32.)+.5); bool keep=vMat.y>255.5, cap=false; vec3 capN=uCut.xyz; if(vLoose>0.) discard;
  if(!keep&&dot(uCut.xyz,uCut.xyz)>0.){ float s=dot(uCut.xyz,vWld)+uCut.w; if(s>0.) discard; float se=dot(uCut.xyz,uEye)+uCut.w; cap=!gl_FrontFacing&&se>0.; }
  float skin_=mod(floor(vMat.y/64.+1e-3),4.); if(skin_>.5&&!gl_FrontFacing) discard;
#ifdef DOUBLE_SIDED
  gl_FragDepth=cap?1.-(1.-gl_FragCoord.z)*1.002:gl_FragCoord.z; // a sawn face wins where two parts touch
#endif
  if(uHole.w>0.){ vec3 ax=uHole.xyz-uEye; float l=length(ax); ax/=l; vec3 p=vWld-uEye; float a=dot(p,ax); if(a<l-uHole.w*.6&&length(p-ax*a)<uHole.w*(.55+.45*a/l)) discard; }
`;
const COLOR = `
  diffuseColor.rgb=vCol.rgb*(.96+.08*vMat.z); float rough_=vCol.a, metal_=vMat.x;
  if(cap){ rough_=.32; if(fam==0||fam==7||fam==1||fam==2||fam==5||fam==6||fam==28||fam==27){ diffuseColor.rgb=vMat.x>.5?mix(vCol.rgb,vec3(.55),.4):vec3(.45,.45,.44); metal_=1.; } else if(fam==4||fam==19){ diffuseColor.rgb=vec3(.72,.32,.18); metal_=1.; } }
  float lit=mix(1.,mix(.16,1.,vMat.w),uLight); diffuseColor.rgb*=lit; metal_*=mix(1.,.4+.6*vMat.w,uLight);
`;
// what the weather does to it (page/ride/src/wet.js): marks of rain and salt, the light of the horizon in the wet, the blades' shadow
const RAIN = '\n float wetOut=cap?0.:vOut*(1.-uDry); wetPaint(diffuseColor.rgb,rough_,vWld,normalize(vN)*(gl_FrontFacing?1.:-1.),vRest,wetOut);', SHEEN = '\n{ reflectedLight.indirectDiffuse+=wetLight(vWld,inverseTransformDirection(normal,viewMatrix),normalize(wEye-vWld),diffuseColor.rgb,rough_,wetOut); }\n';
export const FRAG = (s, glass, wet) => (wet ? s.replace('#include <lights_fragment_begin>', ShaderChunk.lights_fragment_begin.replace('getDirectionalLightInfo( directionalLight, directLight );', '$&\n directLight.color*=bladeShade(vWld);')).replace('#include <lights_fragment_end>', '#include <lights_fragment_end>' + SHEEN) : s).replace('#include <common>', '#include <common>\n' + (wet ? wet.pars : '') + PARS).replace('#include <clipping_planes_fragment>', START)
  .replace('#include <color_fragment>', COLOR + (wet ? RAIN : '') + (glass ? ' diffuseColor.a=.22;' : '')).replace('#include <roughnessmap_fragment>', 'float roughnessFactor=rough_;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor=metal_;')
  .replace('#include <normal_fragment_maps>', 'if(cap) normal=normalize((viewMatrix*vec4(capN,0.)).xyz);').replace('#include <emissivemap_fragment>', 'if(vLoad>0.) totalEmissiveRadiance+=vec3(1.,.34,.05)*vLoad*vLoad*1.5; if(fam==16) totalEmissiveRadiance+=vCol.rgb*6.; totalEmissiveRadiance+=vCol.rgb*vMat.w*uLight*(.10+.5*pow(1.-abs(dot(normal,normalize(vViewPosition))),3.));');
