// The tones of the plate, one small file for the ride, the inside, the record and the plate itself. The plate's own shader reads the functions below; glass, silver,
// redSilver and yellow were read off its finished pictures (phone and large, 11 to 50 m/s). cold, red and the ink tones were chosen to stand with them.
// Two rules: the ground is black glass and light is only added to it; red and yellow are the only colours, and only the tip and the foot have them.
export const TONE = {
  glass: '#0b0d0e',        // the ground, and the shade behind words
  silver: ['#0d0d0e', '#151616', '#212221', '#40403e', '#676661', '#b0ada4', '#cdcabf', '#f3ead8'], // from unexposed to fully exposed, slightly warm
  white: '#f3ead8',        // fully exposed silver; all writing
  dark: '#14181a',         // writing where the plate itself is bright
  cold: '#d3dbd9',         // light that passes through or stands behind things: X-ray, the low bar of sky. Never for writing
  red: '#e5311b',          // the tip as paint in full light; thin lines that mean struck
  redSilver: '#e26b54',    // the same tip as a flash on the plate, silver mixed in
  redInk: '#ff7d68',       // red writing, more than 7 to 1 on the glass
  yellow: '#e8c636',       // the foot; and the one thing a hand may hold
  yellowInk: '#ffd9a0',    // numbers a visitor can change
};
// the same in linear light, for shaders that make light instead of paint
export const LIGHT = { glass: [.0045, .0056, .0064], silver: [1, .955, .875], cold: [.83, .93, .98], red: [2.9, .30, .11], yellow: [.78, .47, .03] };
// film(c): linear light in, density out. onGlass(c): everything turns to silver except what is strongly coloured. grain(c, pixel, seconds): 3 per cent, strongest in the middle tones, most of it gone in black.
export const toneGLSL = `
float toneH(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
vec3 film(vec3 c){c=max(c,0.);return pow(1.-exp(-c*2.1),vec3(.80));}
vec3 onGlass(vec3 c){float l=dot(c,vec3(.3,.55,.15)),hi=max(c.r,max(c.g,c.b)),lo=min(c.r,min(c.g,c.b));vec3 silver=mix(vec3(.030,.033,.036),vec3(.972,.945,.885),l);return mix(silver,c,mix(.35,.95,smoothstep(.22,.6,(hi-lo)/(hi+.05))));}
vec3 grain(vec3 c,vec2 px,float t){float l=max(dot(c,vec3(.3,.55,.15)),0.);vec2 g=floor(px);return c+(toneH(g+fract(t)*91.7)+toneH(g*1.37+fract(t*1.7)*37.)-1.)*.030*(.35+1.3*sqrt(l)*(1.-l));}
`;
