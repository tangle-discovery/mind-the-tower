// One look of a broken machine, for the ride and for the plate. What broke, where and how fast is the model's: s.broken (what, blade, z, span, speed), s.blade[b].brokenAt, s.tower.yielded.z.
// The shape of the wound is drawn, not computed: the model stays elastic after a break, and says so itself. No number here may be shown to a visitor.
export const DENT = { deep: 1.7, tall: 4.2, wide: .95 }; // metres into the tube, half height in metres, half width in radians, on the face that looks into the wind
export const FOLD = { hang: 150 * Math.PI / 180, lie: 84 * Math.PI / 180, flat: 4.5 }; // how far the top goes over the downwind edge; how far the whole machine leans when the pile gives; metres over which the tube is pressed flat at the crease
// said in the same words wherever a wound is explained
export const DRAWN = { dent: 'The dent is drawn, not computed.', fold: 'The fall is drawn, not computed.' };
// the fall: a stiff top on a hinge, slow at first. t in seconds since the break, deep = the hinge lies under the sea
const fall = (end, lever) => { const a = [0]; let p = .015, w = .02; for (let i = 0; i < 1500; i++) { const h = .02; w += (9.81 / lever * .8 * Math.sin(p) + .012 * (p < 1 ? 1 : 0) - .05 * w) * h; p += w * h; if (p > end) { p = end; w *= -.16; if (Math.abs(w) < .01) w = 0; } a.push(p); } return a; }, table = {};
export const foldAngle = (t, deep = false) => { const a = table[deep] ||= fall(deep ? FOLD.lie : FOLD.hang, deep ? 120 : 52), i = Math.max(0, Math.min(a.length - 2, t / .02)); return a[i | 0] + (a[(i | 0) + 1] - a[i | 0]) * (i - (i | 0)); };
// GLSL. p and n of the bare tower: x downwind, z up, metres, the tower's axis at x = y = 0. dent: x height (m), y depth (m, 0 for none). fold: x height, y angle, z radius of the tube there (0 for none)
export const woundGLSL = /* glsl */`
vec3 wound(vec3 p, inout vec3 n, vec2 dent, vec3 fold){
 if(dent.y>0.){float r=max(length(p.xy),.01),u=(p.z-dent.x)/${DENT.tall.toFixed(1)},a=acos(clamp(-p.x/r,-1.,1.))/${DENT.wide.toFixed(2)};
  float w=exp(-1.6*u*u-1.3*a*a),k=dent.y*w,fold1=.20*dent.y*w*sin(p.z*2.1+a*2.4);p.x+=k+fold1;p.y*=1.+.10*exp(-1.6*u*u)*smoothstep(.2,1.4,a);
  /* the slope of the same surface */float su=2.*1.6*u/${DENT.tall.toFixed(1)}*k,sa=2.*1.3*a/${(DENT.wide * 4.2).toFixed(2)}*k*sign(p.y);n=normalize(n+vec3(0.,-sa,-su+.42*dent.y*w*cos(p.z*2.1+a*2.4)));}
 if(fold.z>0.){float h=p.z-fold.x,q=smoothstep(0.,1.,min(abs(fold.y),1.)),c0=1.-(1.-smoothstep(0.,${FOLD.flat.toFixed(1)},abs(h)))*.86*q;p.x=fold.z-(fold.z-p.x)*c0;p.y*=1.+.42*(1.-c0);
  float t=fold.y*smoothstep(-.7,.7,h),c=cos(t),s=sin(t),x=p.x-fold.z;if(h>-.7){p.x=fold.z+x*c+h*s;p.z=fold.x-x*s+h*c;n=vec3(n.x*c+n.z*s,n.y,-n.x*s+n.z*c);}}
 return p;}`;
// the same turn for anything that rides on the top and is moved on the processor: a point about the hinge
export const over = (p, z, r, a) => { const c = Math.cos(a), s = Math.sin(a), x = p[0] - r, h = p[2] - z; return [r + x * c + h * s, p[1], z - x * s + h * c]; };
