"""The second money shot: the whole machine at sea, at true scale, in a storm, seen from another boat.

    python machine/look/sea.py                                          # cad side: build/machine/*.npz and the clouds to build/look/whole.npz, sky_*.npy
    blender -b -t 4 -P machine/look/sea.py -- [whole|wide] [w=900] [s=48] [out=renders/work/whole.png] [any key of VIEW]
    python machine/look/sea.py develop renders/work/whole.png renders/whole.jpg          # the darkroom: glare, grain, corners, jpg

Nothing here is a photograph: the clouds are marched through a computed cloud field, the waves are a computed sea, the drops are drops.
Assumed (a): 20 m/s of wind along the shaft, significant height 6.4 m with a peak period of 10.4 s from 30 degrees to one side (the wind has veered, the swell has not), sun 13 degrees high behind the camera's left shoulder.
In that sea no ship lies alongside: she stands 157 m off, bow into the swell, gangway stowed along the deck; how she pitches is read off the water under her.
From the files: blade pitch and tip bend at this wind (validation/openfast/steady.csv), the bending shape of the blade (first flapwise mode of the published ElastoDyn deck).
"""
import json, math, os, pathlib, re, sys, time
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent.parent; OUT = ROOT / 'build' / 'look'; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
import numpy as np
VIEW = dict(at=(-156, 46, 3.4), to=(6, -9, 90), lens=21, ratio=.8, w=900, s=48, exposure=0., hs=6.4, tp=10.4, wind=0., swell=.52, sun_az=118, sun_el=13, visibility=2600., wind_speed=20., rotor=48., least=90, grid=1300, t0=0., ship=(103, -119), heading=210, sky_az=-16.4, skies='sky')
STORM = dict(slot_mist=1, ripple=1.8, pack='storm.npz', crest=420000, spray_from=70, jets=60, skies='storm', sky_az=45., sun_az=-104., sun_el=12., wind_speed=25., hs=7.6, tp=11.4, rotor=22., noship=1, ship=(-6000, -6000), fixed=1, visibility=2200., others=[(1500, -420), (1900, 640), (2600, -1240), (3300, 260), (3700, 1700)],
             layer=dict(cover=.78, cover_sun=.66, patchy=1.4, base=.62, lump=3., gap=(5.2, 4.6), gap_r=1.5, gap_open=.42, scud=1.4, rain_az=88., rain_w=17., rain=1.8, slot_az=45., slot_w=34., slot_km=8.5, slot=1., slot_round=.8, bars=2.5))
VIEWS = {'whole': dict(t0=6.), 'wide': dict(at=(-226, 67, 3.4), to=(10, -46, 82), lens=18.5, ratio=16 / 9, spread=52, t0=12.),
         'page': dict(STORM, panorama=1), 'tall': dict(STORM, at=(-262, -236, 7), to=(0, 0, 119), fov=54, ratio=390 / 844, w=780, spread=30, t0=0.), 'broad': dict(STORM, at=(-205, -262, 7), to=(22, 0, 124), fov=50, ratio=16 / 9, w=1600, spread=52, t0=0.),
         'tip': dict(layer=STORM['layer'], pack='tip.npz', sky='sky_tip.npy', wind_speed=10.5, hs=1.9, tp=6.8, swell=.25, visibility=7000., rotor=167., least=45, stand=(2.6, -2.2, 113.5), aim=(-.08, .60), lens=11., skies='storm', sky_az=45., sun_az=-104., sun_el=12., others=[(1500, -420), (1900, 640), (2600, -1240), (3300, 260)], ratio=.8, spread=180, t0=3., grid=1700, ship=(-60, -170), heading=200, crest=150000, break1=.004, break2=.0015, streaks=.3, omega=.79, shutter=1 / 160, spray_from=60)}
MODE = (0., 0., -.01520658920198625, 2.420976935410554, -2.620664545616402, 1.870759058733083, -.6558648593252485)      # published, coefficients of x^0 to x^6
T0 = time.time()
def say(*a): print(f'[sea {time.time() - T0:6.1f}s]', *a, flush=True)

# ================================================================== the clouds, marched in C
SKY_C = r'''
#include <math.h>
#include <stdlib.h>
#define N 128
static float A[N*N*N], B[N*N*N];
static unsigned h3(int x,int y,int z,int s){unsigned h=x*374761393u+y*668265263u+z*2147483647u+s*1274126177u;h=(h^(h>>13))*1274126177u;h^=h>>16;h*=2246822519u;return h^(h>>13);}
static float r3(int x,int y,int z,int s){return h3(x,y,z,s)/4294967295.f;}
static float fade(float t){return t*t*t*(t*(t*6-15)+10);}
static float grad(int x,int y,int z,int s,float a,float b,float c){unsigned h=h3(x,y,z,s);float t=(h&1023)/1023.f*6.2831853f,u=((h>>10)&1023)/511.5f-1,q=sqrtf(1-u*u);return q*cosf(t)*a+q*sinf(t)*b+u*c;}
static float perlin(float x,float y,float z,int p,int s){int i=floorf(x),j=floorf(y),k=floorf(z);float a=x-i,b=y-j,c=z-k,u=fade(a),v=fade(b),w=fade(c),r=0;for(int e=0;e<8;e++){int di=e&1,dj=(e>>1)&1,dk=e>>2;r+=grad((i+di)%p,(j+dj)%p,(k+dk)%p,s,a-di,b-dj,c-dk)*(di?u:1-u)*(dj?v:1-v)*(dk?w:1-w);}return r;}
static float worley(float x,float y,float z,int p,int s){int i=floorf(x),j=floorf(y),k=floorf(z);float m=9;for(int a=-1;a<2;a++)for(int b=-1;b<2;b++)for(int c=-1;c<2;c++){int I=(i+a+p)%p,J=(j+b+p)%p,K=(k+c+p)%p;float dx=i+a+r3(I,J,K,s)-x,dy=j+b+r3(I,J,K,s+1)-y,dz=k+c+r3(I,J,K,s+2)-z,d=dx*dx+dy*dy+dz*dz;if(d<m)m=d;}return 1-fminf(1,sqrtf(m));}
void make(void){
#pragma omp parallel for schedule(dynamic)
 for(int k=0;k<N;k++)for(int j=0;j<N;j++)for(int i=0;i<N;i++){float x=i/(float)N,y=j/(float)N,z=k/(float)N,p=0,a=.55f;for(int o=0,f=4;o<5;o++,f*=2,a*=.55f)p+=a*perlin(x*f,y*f,z*f,f,o*7+1);p=p*.75f+.5f;float w=worley(x*6,y*6,z*6,6,50)*.6f+worley(x*12,y*12,z*12,12,60)*.28f+worley(x*24,y*24,z*24,24,70)*.12f;float q=(p-(w-1)*-.0f);A[k*N*N+j*N+i]=.62f*q+.38f*w;
  B[k*N*N+j*N+i]=worley(x*8,y*8,z*8,8,90)*.55f+worley(x*16,y*16,z*16,16,97)*.3f+worley(x*32,y*32,z*32,32,103)*.15f;}
}
static float tri(const float*T,float x,float y,float z){x-=floorf(x);y-=floorf(y);z-=floorf(z);x*=N;y*=N;z*=N;int i=x,j=y,k=z;float a=x-i,b=y-j,c=z-k;i&=N-1;j&=N-1;k&=N-1;int I=(i+1)&(N-1),J=(j+1)&(N-1),K=(k+1)&(N-1);
#define T_(k,j,i) T[(k)*N*N+(j)*N+(i)]
 return (1-c)*((1-b)*((1-a)*T_(k,j,i)+a*T_(k,j,I))+b*((1-a)*T_(k,J,i)+a*T_(k,J,I)))+c*((1-b)*((1-a)*T_(K,j,i)+a*T_(K,j,I))+b*((1-a)*T_(K,J,i)+a*T_(K,J,I)));}
static float ss(float a,float b,float x){float t=(x-a)/(b-a);t=t<0?0:t>1?1:t;return t*t*(3-2*t);}
/* q: 0 base, 1 top, 2 cover, 3 cover on the sun side, 4 extinction per km, 5 size of the lumps km, 6 7 8 sun, 9 10 gap km, 11 its radius, 12 how open, 13 rain azimuth, 14 its half width, 15 rain depth, 16 scud */
static float dens(const float*q,float x,float y,float z,int fine){
 float s=x*q[6]+y*q[7];float n2=tri(A,x/31.f+.31f,y/31.f+.77f,.37f),n1=tri(A,x/12.f+.1f,y/12.f+.4f,.81f),n3=tri(A,x/3.1f+.6f,y/3.1f+.2f,.13f);float zb=q[0]+(n1-.5f)*.8f+(n3-.5f)*.55f,zt=q[1]+(n2-.5f)*2.2f;float h=(z-zb)/(zt-zb);
 float sc=0;if(q[16]>0&&z>.28f&&z<q[0]+.35f){float hs=(z-.28f)/(q[0]+.07f);float b=tri(A,x/.95f+.3f,y/1.5f+.9f,z/.62f);sc=(b-(.655f-.10f*(n1-.5f)*q[16]))*3.6f*ss(0,.25f,hs)*(1-ss(.7f,1.f,hs));if(sc>0&&fine){sc-=tri(B,x/.42f,y/.42f,z/.42f)*.34f+tri(B,x/.11f,y/.11f+.4f,z/.11f)*.16f;}if(sc<0)sc=0;sc*=.8f*q[16];}
 if(h<=0||h>=1)return sc>.5f?.5f:sc;
 float c=q[2]+(q[3]-q[2])*ss(2.4f,6.5f,s);c+=(n2-.5f)*.9f+(n1-.5f)*q[21];float n4=tri(A,x/.95f+.15f,y/.95f+.55f,z/1.5f+.47f);float gx=x-q[9]+(n3-.5f)*2.0f,gy=y-q[10]+(n4-.5f)*1.9f,g=(gx*gx+gy*gy)/(q[11]*q[11]);c-=q[12]*expf(-g*g);if(q[20]>0){float da=atan2f(y,x)-q[17];da-=6.2831853f*floorf(da/6.2831853f+.5f);da+=(n1-.5f)*.5f;da/=q[18];float R_=sqrtf(x*x+y*y);float w_=q[19]*(1+q[22]*da*da);float n5=tri(A,x/5.3f+.4f,y/5.3f+.8f,.6f);c-=q[20]*ss(w_*.72f,w_*1.3f,R_+(n5-.5f)*q[19]*2.2f+(n3-.5f)*q[19]*1.2f)*(1+(n3-.5f)*q[23]);}c=c<0?0:c>1?1:c;
 float b=tri(A,x/q[5],y/q[5],z/q[5]*1.25f)*.74f+tri(A,x/(q[5]*.39f)+.2f,y/(q[5]*.39f)+.7f,z/(q[5]*.33f))*.26f;float d=(b-(1-c)*.86f)/(1-(1-c)*.86f+.02f)*ss(0,.08f,h)*(1-ss(.55f,1.f,h));if(d<=0)return sc;
 if(fine){float e=tri(B,x/1.05f,y/1.05f,z/1.05f),f=tri(B,x/.33f+.5f,y/.33f,z/.33f),k=tri(B,x/.105f,y/.105f+.3f,z/.105f);d=d-(1-ss(.1f,.7f,d))*(e*.21f+f*.13f+k*.075f);}d=d>0?ss(0,.30f,d)*(.45f+.55f*d):0;return d>sc?d:sc;}
void march(float*out,int W,int H,double az0,double az1,double el0,double el1,const float*q,const float*col,int steps){
 /* col: 0-2 sun, 3-5 from above, 6-8 from below, 9-11 horizon, 12-14 clear low, 15-17 clear high */
#pragma omp parallel for schedule(dynamic,4)
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){double az=az0+(az1-az0)*(i+.5)/W,el=el0+(el1-el0)*(j+.5)/H;float dx=cos(el)*cos(az),dy=cos(el)*sin(az),dz=sin(el);float*o=out+3*(j*W+i);float mu=dx*q[6]+dy*q[7]+dz*q[8];float up=dz<0?0:dz;
  float ci=0;if(dz>.02f)ci=ss(.36f,.66f,tri(A,dx/dz*.21f+.1f,dy/dz*.34f+.3f,.9f)*.65f+tri(A,dx/dz*.8f+.4f,dy/dz*1.4f+.7f,.3f)*.35f);float sky[3];for(int c=0;c<3;c++){sky[c]=col[15+c]+(col[12+c]-col[15+c])*ci;sky[c]+=col[c]*.10f*powf(mu>0?mu:0,10);}
  float L[3]={0,0,0},T=1,far=0;if(dz>.0035f){float za=q[0]-.5f,ze=q[1]+1.1f,t0=za/dz,t1=ze/dz;const float R=46.f;if(t0<R){if(t1>R)t1=R;float dt=(t1-t0)/steps;float jit=r3(i,j,3,11);float t=t0+dt*jit;float g=.55f,hg=(1-g*g)/powf(1+g*g-2*g*mu,1.5f)*.0796f*.75f+.0796f*.25f;float wd=0,ww=0;
    float big=dt,small_=fmaxf(.016f,.0035f*t0);small_=small_>big?big:small_;int in=0,none=0;for(int k=0;k<1400&&T>.008f&&t<t1;t+=dt){k++;float x=dx*t,y=dy*t,z=dz*t;float d=dens(q,x,y,z,1);if(d<=0){if(in&&++none>5){in=0;dt=big;}continue;}none=0;if(!in){in=1;t-=dt*(1-.5f*jit);dt=small_;if(t<t0)t=t0;continue;}float sg=d*q[4];float tau=0,st=.045f,u=0;for(int m=0;m<8;m++){u+=st*.5f;tau+=dens(q,x+q[6]*u,y+q[7]*u,z+q[8]*u,m<3)*st;u+=st*.5f;st*=1.75f;}tau*=q[4];
     float sun=(expf(-tau)*hg*1.f+.45f*expf(-tau*.28f)*.0796f+.22f*expf(-tau*.08f)*.0796f)*12.566f;float h=(z-q[0])/(q[1]-q[0]);h=h<0?0:h>1?1:h;float occ=expf(-(1-h)*1.9f*ss(0,.6f,d));
     float e=1-expf(-sg*dt);for(int c=0;c<3;c++)L[c]+=T*e*(col[c]*sun+col[3+c]*(.05f+h*h)*occ+col[6+c]*(1-h)*(1-h)*(.45f+.55f*(1-ss(.1f,.8f,d))));wd+=T*e*t;ww+=T*e;T*=1-e;}
    if(ww>0)far=wd/ww;}}
  float bk=0;if(q[20]>0){float da=(float)az-q[17];da-=6.2831853f*floorf(da/6.2831853f+.5f);da/=q[18]*1.15f;bk=expf(-da*da)*expf(-up*up/.022f);}float hor[3];for(int c=0;c<3;c++){hor[c]=col[9+c]+(col[12+c]*1.05f-col[9+c])*bk*.72f;sky[c]+=col[12+c]*bk*.18f;}float fogc=1-expf(-far/17.f),fogs=dz<.012f?1:expf(-(dz-.012f)*20.f);for(int c=0;c<3;c++){float cl=ww_dummy(0),v;v=L[c];v=v+(1-T)*(col[9+c]-0)*0;(void)cl;float a=L[c]*(1-fogc)+hor[c]*(1-T)*fogc;float b=T*(sky[c]*(1-fogs)+hor[c]*fogs);o[c]=a+b;}
  if(q[15]>0){double u=(az-q[13]);while(u>3.14159)u-=6.28318;while(u<-3.14159)u+=6.28318;u=(u+el*.35)/q[14];float st_=tri(A,(float)u*.55f+.2f,(float)el*.35f,.6f)*.6f+tri(A,(float)u*2.6f,(float)el*.5f+.3f,.2f)*.4f;float edge=expf(-(float)(u*u*u*u)),r=1-expf(-q[15]*edge*(.55f+1.0f*ss(.34f,.70f,st_))*(1-ss(.10f,.34f,(float)el)));for(int c=0;c<3;c++)o[c]=o[c]*(1-r)+col[9+c]*(.80f+.16f*st_)*r;}
 }}
'''.replace('float cl=ww_dummy(0),v;v=L[c];v=v+(1-T)*(col[9+c]-0)*0;(void)cl;', '')
def sun_dir(k): a, e = math.radians(k['sun_az']), math.radians(k['sun_el']); return np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
LIGHT = dict(sun=(5.6, 4.35, 3.0), above=(.40, .50, .64), below=(.060, .074, .090), horizon=(.205, .238, .268), low=(.84, .85, .82), high=(.40, .50, .62))
LAYER = dict(base=.7, top=2.4, cover=.72, cover_sun=.30, ext=46., lump=2.2, gap=(1.42, -.40), gap_r=.50, gap_open=.62, rain_az=16., rain_w=14., rain=1.7, scud=1., slot_az=0., slot_w=30., slot_km=8., slot=0., patchy=0., slot_round=1.5, bars=0.)
def mist(a, e0, e1, round_=False):
    """low cloud is seen through kilometres of wet air: its edges soften and the light of a gap bleeds over them, the more the nearer to the horizon"""
    from scipy.ndimage import gaussian_filter as g; H = len(a); d = H / (e1 - e0); el = e0 + (np.arange(H) + .5) / d; 
    if round_:      # tears a few points wide, low and far from the gap, would look like street lamps
        W = a.shape[1]; az = np.abs((np.arange(W) + .5) / W * 360 - 180 - 45); far = np.clip((np.minimum(az, 360 - az) - 50) / 12, 0, 1)[None, :, None] * np.clip((7 - el) / 2, 0, 1)[:, None, None]; ref = g(np.minimum(a, .32), (.5 * d, 30, 0), mode=('nearest', 'wrap', 'nearest')) * 1.15; a = a * (1 - far) + np.minimum(a, ref) * far
    soft = lambda s: g(a, (s * d, s * d, 0), mode=('nearest', 'wrap' if round_ else 'nearest', 'nearest')); w = np.clip(1 - (el - 4) / 14, 0, 1)[:, None, None] * (el > -.5)[:, None, None]; return (a * (1 - w) + (soft(.16) * .52 + soft(.75) * .33 + soft(2.6) * .15) * w).astype(np.float32)
def clouds(k, preview=None):
    """two pictures of the sky: the whole of it, coarse, for the light and the mirror of the sea; and the part behind the machine, fine"""
    import ctypes, subprocess; os.environ['OMP_NUM_THREADS'] = str(min(4, os.cpu_count() or 4))
    OUT.mkdir(parents=True, exist_ok=True); so = OUT / 'sky.so'; c = OUT / 'sky.c'; c.write_text(SKY_C); subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', str(so), str(c), '-lm'], check=True); lib = ctypes.CDLL(str(so)); lib.make(); say('noise')
    l, s = {**LAYER, **k.get('layer', {})}, sun_dir(k); q = np.array([l['base'], l['top'], l['cover'], l['cover_sun'], l['ext'], l['lump'], *s, *l['gap'], l['gap_r'], l['gap_open'], math.radians(l['rain_az']), math.radians(l['rain_w']), l['rain'], l['scud'], math.radians(l['slot_az']), math.radians(l['slot_w']), l['slot_km'], l['slot'], l['patchy'], l['slot_round'], l['bars']], np.float32); col = np.array(sum((LIGHT[n] for n in ('sun', 'above', 'below', 'horizon', 'low', 'high')), ()), np.float32); f = np.ctypeslib.ndpointer(np.float32, flags='C'); lib.march.argtypes = [f, ctypes.c_int, ctypes.c_int] + [ctypes.c_double] * 4 + [f, f, ctypes.c_int]
    az = math.radians(k['sky_az']); sc = preview or 1
    def go(W, H, a0, a1, e0, e1, n): o = np.zeros((H, W, 3), np.float32); lib.march(o, W, H, a0, a1, math.radians(e0), math.radians(e1), q, col, n); return o
    if k.get('patch'): a0, a1, e0, e1, W, H = k['patch']; return go(W, H, math.radians(a1), math.radians(a0), e0, e1, k.get('steps', 220))
    if k.get('panorama'): W = int(4096 * sc); a = mist(go(W, W // 4, -math.pi, math.pi, -2, 60, k.get('steps', 220)), -2, 60, True); say('panorama'); np.save(OUT / ('panorama.npy' if sc == 1 else 'panorama_small.npy'), a); return a
    if k.get('sky'):      # the whole sky for a lens that looks up: the panorama to 60 degrees and a cap on it (run the view `page` first)
        from scipy.ndimage import map_coordinates; P = np.load(OUT / 'panorama.npy')[:, ::-1]; el = (np.arange(690) + .5) / 1024 * 90; low = np.stack([map_coordinates(P[..., c], np.meshgrid((np.minimum(el, 59.9) + 2) / 62 * 1024 - .5, np.arange(4096), indexing='ij'), order=1, mode='nearest') for c in range(3)], -1); top = go(4096, 354, math.pi, -math.pi, 670 / 1024 * 90, 90, 100); w = np.linspace(1, 0, 14)[2:-2, None, None]; o = np.concatenate([low[:672], low[672:682] * w + top[2:12] * (1 - w), top[12:]]); np.save(OUT / k['sky'], o.astype(np.float32)); say('the sky all round', o.shape); return
    fine = go(int(2800 * sc), int(2268 * sc), az + math.radians(50), az - math.radians(50), -1, 80, 64); say('fine sky'); fine = mist(fine, -1, 80) if k.get('slot_mist') else fine; np.save(OUT / f"{k['skies']}_fine.npy", fine)
    if not preview: np.save(OUT / f"{k['skies']}_all.npy", go(1024, 256, math.pi, -math.pi, 0, 90, 40)); say('whole sky')
    return fine

# ================================================================== the machine, one mesh for each material, only what the camera can see
OUTSIDE = {'blade': 'gelcoat|edge_tape|paint_|marking|stainless|aluminium|plastic|rubber|lamp', 'gen_rotor': '.*', 'cover': '.*', 'hub': '.*', 'cooling': '.*', 'tower': '.*', 'foundation': '.*', 'vessel': '.*'}
def blade_state(u):
    """pitch in degrees and out of plane tip bend in mm at this wind, from the steady OpenFAST runs"""
    import csv; r = [x for x in csv.DictReader(open(ROOT / 'validation/openfast/steady.csv')) if x['blade_model'] == csv_first()]; w = [float(x['wind_m_s']) for x in r]; return tuple(float(np.interp(u, w, [float(x[c]) for x in r])) * f for c, f in (('pitch_deg', 1), ('tip_out_of_plane_mean_m', 1000)))
def csv_first(): import csv; return next(csv.DictReader(open(ROOT / 'validation/openfast/steady.csv')))['blade_model']
def bend(w, F, Fi, beta, tip):
    """w: world mm of one blade piece. Pitch to feather turns the leading edge up wind; the bend is the first flapwise shape of the published deck, scaled to the tip"""
    q = w @ Fi[:3, :3].T + Fi[:3, 3]; b = -math.radians(beta); x, y = q[:, 0] * math.cos(b) - q[:, 1] * math.sin(b), q[:, 0] * math.sin(b) + q[:, 1] * math.cos(b); u = np.clip(q[:, 2] / 117000, 0, 1); q = np.stack([x + tip * np.polyval(MODE[::-1], u), y, q[:, 2]], -1); return q @ F[:3, :3].T + F[:3, 3]
def finer(v, f, most=1500.):
    """cut every triangle that is longer than `most` mm in two until none is: a bent blade must not have straight chords"""
    for _ in range(14):
        p = v[f]; e = np.linalg.norm(p - np.roll(p, -1, 1), axis=2); j = e.argmax(1); long = e.max(1) > most
        if not long.any(): break
        g = f[long]; j = j[long]; r = np.arange(len(g)); a, b, c = g[r, j], g[r, (j + 1) % 3], g[r, (j + 2) % 3]; n = len(v) + r; v = np.concatenate([v, (v[a] + v[b]) / 2]); f = np.concatenate([f[~long], np.c_[a, n, c], np.c_[n, b, c]])
    return v, f
def outer(v, f, mid):
    """a skin half a millimetre thick, bent, pushes its inside through its outside: keep the face that looks away from the middle of the blade. The faces are what is left when the mesh is cut along its sharp edges"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as parts
    p = v[f]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); a = np.linalg.norm(n, axis=1); u = n / np.maximum(a, 1e-9)[:, None]; e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); t = np.tile(np.arange(len(f)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, t = e[o], t[o]; j = np.where((e[1:] == e[:-1]).all(1))[0]; i, j = t[j], t[j + 1]; ok = (u[i] * u[j]).sum(1) > .6
    m, lab = parts(coo_matrix((np.ones(ok.sum()), (i[ok], j[ok])), shape=(len(f),) * 2), directed=False); c = p.mean(1); out = np.bincount(lab, (n[:, :2] * (c[:, :2] - np.c_[np.interp(c[:, 2], mid[0], mid[1]), np.interp(c[:, 2], mid[0], mid[2])])).sum(1), m); return f[out[lab] > 0]
def machine(k):
    """places in metres, world frame. Left out: what is inside the tower, the nacelle, the hull or under 14 m of water, and what is smaller than `least` mm"""
    import layout as L; from parts import vessel as ship
    turn = np.linalg.inv(L.F.SHAFT); a = math.radians(k['rotor']); R = np.eye(4); R[1:3, 1:3] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]; turn = L.F.SHAFT @ R @ turn; iv = np.linalg.inv(L.VESSEL.at); beta, tip = blade_state(k['wind_speed']); BL = [L.F.HUB @ L.BLADE(i) for i in range(3)]; BLi = [np.linalg.inv(b) for b in BL]; stow = L.T(*ship.GT, 0) @ L.RZ(180 - ship.SLEW) @ L.T(*-ship.GT, 0); lamps = []; hub = L.F.HUB[:3, 3]; lots = {}; n = t = 0
    wall = [(z, od / 2 - w) for z, od, w in L.W.sections]; wz, wr = [np.array([q[i] for q in wall], float) for i in (0, 1)]
    for sub, mats in OUTSIDE.items():
        f = ROOT / f'build/machine/{sub}.npz'
        if not f.exists(): say('not there yet:', sub); continue
        d = np.load(f); V, F, AT, vo, fo, ao = [d[q] for q in ('V', 'F', 'AT', 'voff', 'foff', 'aoff')]
        if sub == 'blade':      # the middle of the blade, station by station
            q = np.concatenate([V[vo[j]:vo[j + 1]] for j, x in enumerate(map(str, d['names'])) if x.startswith('gelcoat_')]); g = np.linspace(0, 116000, 59); w_ = [q[np.abs(q[:, 2] - z) < 2100] for z in g]; mid_ = (g, *[np.array([(a[:, i].min() + a[:, i].max()) / 2 for a in w_]) for i in (0, 1)])
        for j, (name, mat) in enumerate(zip(map(str, d['names']), map(str, d['mats']))):
            if not re.match(mats, mat): continue
            v, tri = V[vo[j]:vo[j + 1]].astype(float), F[fo[j]:fo[j + 1]]; lo, hi = v.min(0), v.max(0); size = np.linalg.norm(hi - lo)
            if size < k['least']: continue
            if sub == 'blade':
                if name.startswith('gelcoat_'): tri = outer(v, tri, mid_)
                v, tri = finer(v, tri)
            M = AT[ao[j]:ao[j + 1]]
            if sub in ('hub', 'gen_rotor'): M = turn @ M
            if sub == 'vessel' and STOW.match(name): M = L.VESSEL.at @ stow @ iv @ M
            c = np.einsum('aij,j->ai', M[:, :3, :3], (lo + hi) / 2) + M[:, :3, 3]; r = size / 2; keep = c[:, 2] + r > -14000
            if sub == 'tower': far = np.hypot(c[:, 0], c[:, 1]) + (r if size < 9000 else 1e6); keep &= far > np.interp(c[:, 2], wz, wr) - 60
            if sub == 'foundation': keep &= (np.hypot(c[:, 0], c[:, 1]) + r > 4900)
            if sub == 'gen_rotor': rel = (np.linalg.inv(L.F.SHAFT) @ np.c_[c, np.ones(len(c))].T)[:3].T; keep &= (np.hypot(rel[:, 1], rel[:, 2]) + r > 5150) | (size > 9000)
            if sub == 'cooling': keep &= c[:, 2] + r > L.TOWER_TOP + L.N.roof
            if sub == 'cover': keep &= mat not in ('laminate', 'foam_core', 'plastic_grey')
            if sub == 'hub': keep &= (np.linalg.norm(c - hub, axis=1) + r > 3900)
            if sub == 'vessel': q = (iv @ np.c_[c, np.ones(len(c))].T)[:3].T; deck = np.where(q[:, 0] > ship.XF, ship.FC, ship.DECK); keep &= ~((q[:, 2] + r < deck - 20) & (np.abs(q[:, 1]) + r < np.array([float(ship.half(x, min(z, 4000.))) for x, z in q[:, [0, 2]]]) - 60))
            for m in M[keep]:
                w = v @ m[:3, :3].T + m[:3, 3]
                if sub == 'blade': mid = w.mean(0); i = max(range(3), key=lambda i: (BLi[i] @ [*mid, 1])[2]); w = bend(w, BL[i], BLi[i], beta, tip) @ turn[:3, :3].T + turn[:3, 3]
                if sub == 'vessel': w = w @ iv[:3, :3].T + iv[:3, 3]
                w = w / 1000
                if mat.startswith('lamp'): lamps.append((*w.mean(0), ('lamp', 'lamp_red', 'lamp_green').index(mat), sub == 'vessel', min(size, 1500) / 1000))
                e = lots.setdefault((('r_' if sub in ('blade', 'hub', 'gen_rotor') else 'v_' if sub == 'vessel' else 's_') + mat), [[], [], 0]); e[0].append(w.astype(np.float32)); e[1].append(tri + e[2]); e[2] += len(w); n += 1; t += len(tri)
    o = {}
    for mat, (a, b, _) in lots.items(): o['V_' + mat], o['F_' + mat] = np.concatenate(a), np.concatenate(b)
    z = np.linspace(ship.XS, ship.XB - 2400, 70); o['line'] = np.c_[np.r_[z, z[::-1]], np.r_[ship.half(z, 0.), -ship.half(z[::-1], 0.)]] / 1000; o['hub'] = hub / 1000; o['shaft'] = L.F.SHAFT[:3, 0]; o['blade1'] = turn @ BL[0]; o['state'] = np.array([beta, tip / 1000]); o['lamps'] = np.array(lamps); o['flange'] = np.array([f['z'] for f in L.W.flanges.values()]) / 1000; say(f'blades at {beta:.1f} deg, tip bent {tip / 1000:.1f} m, {len(lamps)} lamps'); OUT.mkdir(parents=True, exist_ok=True); np.savez(OUT / k.get('pack', 'whole.npz'), **o); say(f'{n:,} pieces, {t:,} triangles, {len(lots)} materials')

STOW = re.compile(r'(slew_drive|gangway_cab_deck|operator_cabin|boom_(?!rest)|telescope|landing_bumper|landing_flap|hazard_stripe|traffic_light|luffing|winch_frame|winch_rope$|hydraulic_unit|accumulator|slewing_deck_rail|stop_gate)')

# ================================================================== the waves
def spectrum(size, n, seed, k, lo, hi, turn):
    """complex heights of one tile of a random sea: JONSWAP with gamma 2.6, cos^4 round the main direction: the swell's for long waves, the wind's for short ones. Only waves of lo to hi metres"""
    g = 9.81; r = np.random.default_rng(seed); q = np.fft.fftfreq(n, size / n) * 2 * np.pi; kx, ky = np.meshgrid(q, q); q = np.hypot(kx, ky); q[0, 0] = 1; w = np.sqrt(g * q); l = 2 * np.pi / q; wp = 2 * np.pi / k['tp']; J = lambda w: w ** -5. * np.exp(-1.25 * (wp / w) ** 4) * 2.6 ** np.exp(-(w - wp) ** 2 / 2 / (np.where(w < wp, .07, .09) * wp) ** 2); f = np.linspace(.2, 12, 6000); m0 = np.sum(J(f)) * (f[1] - f[0])
    b = np.clip((l - 18) / 50, 0, 1); th = np.arctan2(ky, kx) - (k['wind'] + (k['swell'] - k['wind']) * b - turn); D = np.where(np.cos(th) > 0, np.cos(th) ** 4, .015) * .84; E = J(w) * k['hs'] ** 2 / 16 / m0 * .5 * np.sqrt(g / q) / q * D * (2 * np.pi / size) ** 2; E[(l < lo) | (l >= hi)] = 0; E[0, 0] = 0; a = np.sqrt(E) * np.exp(2j * np.pi * r.random((n, n))) * np.sqrt(-np.log(r.random((n, n)) + 1e-12)) * n * n * math.sqrt(2); return a, w, kx, ky, q
def tile(size, n, seed, k, lo, hi, turn, thr, lam=1.25, back=10., life=3.6):
    """height, the two sideways moves, fresh foam and old foam at the moment t0. Foam is made where the surface folds, stays on its water and dies: that is what draws the long torn streaks up the back of a wave"""
    a, w, kx, ky, q = spectrum(size, n, seed, k, lo, hi, turn); a = a * np.exp(-1j * w * k['t0']); I = lambda m, p: np.fft.ifft2(a * p * m).real; fresh = old = None
    for t in np.arange(0, back + .01, .45 if back else 1.):      # t seconds ago
        p = np.exp(1j * w * t); jx, jy, jxy = I(-kx * kx / q, p), I(-ky * ky / q, p), I(-kx * ky / q, p); J = (1 + lam * jx) * (1 + lam * jy) - (lam * jxy) ** 2
        if t == 0: h, dx, dy = I(1, p), I(1j * kx / q, p) * lam, I(1j * ky / q, p) * lam; T = np.quantile(J, thr); s = max(np.std(J) * .55, 1e-6); fresh = np.clip((T - J) / s + .5, 0, 1); old = fresh.copy()
        else: old = np.maximum(old, np.clip((T - J) / s + .5, 0, 1) * math.exp(-t / life))
    return np.stack([h, dx, dy, fresh, old], -1).astype(np.float32)
TILES = ((900., 1024, 5, 7., 1e9, 0., 'break1', .017), (97., 512, 8, .8, 7., .42, 'break2', .004), (17., 256, 21, .13, .8, -.33, '', 0.))
class Sea:
    def __init__(s, k):
        s.tiles = []
        for size, n, seed, lo, hi, turn, key, thr in TILES:
            thr = k.get(key, thr); t = tile(size, n, seed, k, lo, hi, turn, max(thr, 1e-4), back=10. if thr else 0.); lev = [t]
            if not thr: t[..., 3:] = 0
            if size < 100 and thr: t[..., 3:] *= .8
            while lev[-1].shape[0] > 8: q = lev[-1]; lev.append((q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) / 4)
            s.tiles.append((size, turn, lev))
    def __call__(s, X, Y, foot=0., tiles=3):
        """(height, move x, move y, fresh, old) at the places X, Y of still water, seen as coarsely as foot metres"""
        X, Y = np.broadcast_arrays(np.atleast_1d(np.asarray(X, float)), np.atleast_1d(np.asarray(Y, float))); foot = np.broadcast_to(foot, X.shape); P = np.zeros(X.shape + (5,), np.float32)
        for size, turn, lev in s.tiles[:tiles]:
            c, sn = math.cos(turn), math.sin(turn); n = lev[0].shape[0]; u, v = (X * c + Y * sn) / size, (-X * sn + Y * c) / size; lv = np.clip(np.log2(np.maximum(foot / (size / n), 1e-3)), 0, len(lev) - 1.001); o = np.zeros_like(P)
            for j, q in enumerate(lev):
                m = np.clip(1 - np.abs(lv - j), 0, 1); i = np.where(m > 0)
                if not len(i[0]): continue
                N = q.shape[0]; e = (2 ** j - 1) / 2 ** (j + 1); x_, y_ = u[i] * N - e, v[i] * N - e; x0, y0 = np.floor(x_).astype(int), np.floor(y_).astype(int); fx, fy = (x_ - x0)[:, None], (y_ - y0)[:, None]; g = lambda e, f: q[(y0 + f) % N, (x0 + e) % N]; o[i] += (m[i][:, None] * ((g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy)).astype(np.float32)
            P[..., 0] += o[..., 0]; P[..., 1] += o[..., 1] * c - o[..., 2] * sn; P[..., 2] += o[..., 1] * sn + o[..., 2] * c; P[..., 3] = np.maximum(P[..., 3], o[..., 3]); P[..., 4] = np.maximum(P[..., 4], o[..., 4])
        return P
def ship_place(k, sea):
    """how she lies: a plane laid through the water under her, she follows nine tenths of its height and most of its slope along her length"""
    a = math.radians(k['heading']); c, s = math.cos(a), math.sin(a); u, v = [q.ravel() for q in np.meshgrid(np.linspace(-38, 38, 20), np.linspace(-8, 8, 5))]; h = sea(k['ship'][0] + u * c - v * s, k['ship'][1] + u * s + v * c, tiles=1)[..., 0]; A = np.c_[u, v, np.ones(len(u))]; (px, py, z), *_ = np.linalg.lstsq(A, h, rcond=None); return z * .9, math.atan(px) * .85, math.atan(py) * .5
def moment(k, n=160, step=.75):
    """the photographer waits in the trough: the moment when a crest stands above the horizon beside the machine, while the foot of the pile and the ship stay in sight and she lifts her bow"""
    size, N, seed, lo, hi, turn = TILES[0][:6]; a, w, *_ = spectrum(size, N, seed, k, lo, hi, turn); at = np.array(k['at'][:2], float); to = np.array(k['to'][:2], float) - at; best = []; ang = lambda p: math.degrees(math.atan2(p[1], p[0])); look = ang(to); fan = np.radians(look + np.linspace(-38, 38, 77)); r = np.linspace(14, 260, 124); fx, fy = at[0] + r[:, None] * np.cos(fan), at[1] + r[:, None] * np.sin(fan); feet = [((-4, 3), 1.8), (k['ship'] if not k.get('noship') else (-4, 3), 2.2)]
    for t in np.arange(n) * step:
        h = np.fft.ifft2(a * np.exp(-1j * w * t)).real; g = lambda p: h[(np.asarray(p)[..., 1] / size * N).round().astype(int) % N, (np.asarray(p)[..., 0] / size * N).round().astype(int) % N]; eye = k['at'][2] + (0 if k.get('fixed') else g(at)); H = g(np.stack([fx, fy], -1)); rise = np.degrees(np.arctan((H - eye) / r[:, None])); top = rise.max(0); hide = []
        for p, z in feet: p = np.array(p, float); f = np.linspace(.04, .96, 90); hide.append(float((g(at + f[:, None] * (p - at)) - (eye + (z + g(p) - eye) * f)).max()))
        A = math.radians(k['heading']); d = np.array([math.cos(A), math.sin(A)]); s = np.array(k['ship'], float); lift = float(g(s + d * 34) - g(s - d * 34)) / 68; best.append((np.clip(top, 0, 5).mean() * 2.2 + min(top.max(), 6) * .3 - max(hide[0], -.3) * 1.6 - max(hide[1], -.3) * 1.6 + lift * 14, t, eye, hide + [top.max(), np.clip(top, 0, 9).mean()], math.degrees(lift)))
    return sorted(best, key=lambda q: -q[0])[:7]
def water_mesh(k, z, sea):
    """the grid is laid out from the camera, one row for every line of the picture, so that the waves are as fine as the lens can see and reach the horizon"""
    at, to = np.array(k['at'], float), np.array(k['to'], float); az = math.atan2(to[1] - at[1], to[0] - at[0]) + math.radians(k.get('look', 0)); half = math.radians(k.get('spread', 50)); W = int(k['grid']); H = W; near, far = 4., 42000.; ez = max(at[2], 3.) + 1.5
    n1 = int(H * .80); row = ez / np.tan(np.linspace(math.atan2(ez, near), math.atan2(ez, 1500.), n1)); row = np.r_[row, np.geomspace(1504, far, H - n1)]; a = np.linspace(-half, half, W) + az; X = at[0] + row[:, None] * np.cos(a)[None]; Y = at[1] + row[:, None] * np.sin(a)[None]; foot = np.maximum(np.gradient(row)[:, None] * .5, row[:, None] * (2 * half / W)) * np.ones_like(X); P = sea(X, Y, foot)
    # white water the machine makes: a collar where the waves run up the pile, its wake down the swell, the bow wave of the ship and the wash of her thrusters
    wx, wy = math.cos(k['swell']), math.sin(k['swell']); d = np.hypot(X, Y); lee = X * wx + Y * wy; side = np.abs(-X * wy + Y * wx); up = .5 - .5 * lee / np.maximum(d, 1e-3); collar = np.exp(-np.maximum(d - 5.0, 0) / (1.3 + 3.2 * up)); wake = np.exp(-np.maximum(lee - 3, 0) / 42) * (lee > 0) * np.exp(-(side / (5.4 + np.maximum(lee, 0) * .10)) ** 4) * .85
    A = math.radians(k['heading']); dx, dy = X - k['ship'][0], Y - k['ship'][1]; u, v = dx * math.cos(A) + dy * math.sin(A), -dx * math.sin(A) + dy * math.cos(A); L = z['line']; o = np.argsort(L[:len(L) // 2, 0]); hb = np.interp(u, L[o, 0], L[o, 1], left=8.5, right=0.); off = np.abs(v) - hb; on = (u > -60) & (u < 46); hull = np.where(on & (u > -42), np.exp(-np.maximum(off, 0) / 1.1), 0) * .85; back = np.maximum(40 - u, 0); bow = np.where(u < 46, np.exp(-np.maximum(off - .3, 0) / (1.2 + back * .13)) * np.exp(-back / 34), 0) * 1.1; aft = -39 - u; wash = np.clip(aft / 5 + 1, 0, 1) * np.exp(-np.maximum(aft, 0) / 45) * np.exp(-(np.maximum(np.abs(v) - 7, 0) / (2 + .2 * np.maximum(aft, 0))) ** 2) * .85
    P[..., 3] = np.maximum(P[..., 3], np.maximum(collar, bow)); P[..., 4] = np.maximum.reduce([P[..., 4], wake, hull, wash, collar, bow]); say('waves'); return X, Y, P

if __name__ == '__main__' and '--' not in sys.argv and not {'develop', 'panorama'} & set(sys.argv):
    kv = {a: json.loads(b) for a, b in (x.split('=', 1) for x in sys.argv[1:] if '=' in x)}
    name = next((a for a in sys.argv[1:] if a in VIEWS), 'whole'); k = {**VIEW, **VIEWS[name], **kv}; what = [a for a in sys.argv[1:] if '=' not in a and a not in VIEWS]
    if not what: machine(k); clouds(k)
    if what == ['clouds']: clouds(k)
    if sys.argv[1:2] == ['moment']:
        for n in VIEWS: print(n, *[(round(a, 2), float(t), round(float(h), 1), [round(q, 1) for q in hd], round(l, 1)) for a, t, h, hd, l in moment({**VIEW, **VIEWS[n]})], sep='\n  ')
    if what == ['machine']: machine(k)
    if sys.argv[1:2] == ['sky']:
        from PIL import Image; f = clouds(k, .35)[::-1]; Image.fromarray((np.clip(1 - np.exp(-f * 1.9), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save('/tmp/sky.png')

# ================================================================== Blender
def build(k):
    import bpy, materials, sets; from materials import Tree, rgb, X as Sock; from mathutils import Matrix, Vector
    z = np.load(OUT / k.get('pack', 'whole.npz')); link = sets.link; S = sun_dir(k)
    def mesh(name, V, F, mat, smooth=None):
        m = bpy.data.meshes.new(name); m.vertices.add(len(V)); m.vertices.foreach_set('co', V.ravel()); n = F.shape[1]; m.loops.add(F.size); m.loops.foreach_set('vertex_index', F.ravel()); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * n); m.update(calc_edges=True); m.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        if smooth: m.set_sharp_from_angle(angle=math.radians(smooth))
        m.materials.append(mat); o = link(name, m); o.color = (0., 0., 4., 1.); return o
    sea = Sea(k); r = np.random.default_rng(4); c, s = [Matrix.Translation(q * z['hub']) for q in (1, -1)]; far = []; own = weather(z['flange'])
    heave, pitch, roll = ship_place(k, sea); boat = Matrix.Translation((*k['ship'], heave)) @ Matrix.Rotation(math.radians(k['heading']), 4, 'Z') @ Matrix.Rotation(-pitch, 4, 'Y') @ Matrix.Rotation(roll, 4, 'X'); eye = 0.
    if 'stand' in k: k['view'] = on_blade(k, z); k['at'], k['to'] = tuple(k['view'][0]), tuple(k['view'][0] + k['view'][1])
    elif not k.get('fixed'): eye = float(sea(k['at'][0], k['at'][1], tiles=1)[0, 0]); k['at'] = (*k['at'][:2], k['at'][2] + eye)
    say(f'the ship: {heave:.1f} m up, bow {math.degrees(pitch):.1f} deg up; the camera rides {eye:.1f} m up')
    for n, (d, side) in enumerate(k.get('others', [(1750, -330), (2100, 520), (3500, -1010), (3900, 210), (4100, 1330)])):      # the rest of the farm, seven rotors apart and more (a)
        a_ = math.radians(k['sky_az']); w_ = np.array([d * math.cos(a_) - side * math.sin(a_), d * math.sin(a_) + side * math.cos(a_), 0]); far.append((Matrix.Translation(w_), Matrix.Translation(w_) @ c @ Matrix.Rotation(r.uniform(0, 2.1), 4, Vector(z['shaft'])) @ s))
    for n in z.files if not k.get('bare') else []:
        if n.startswith('V_') and not (k.get('noship') and n[2] == 'v'):
            m = own[n[2:]]() if n[2:] in own and not (n[2] == 'r' and 'stand' in k) else materials.get(n[4:]); m.cycles.emission_sampling = 'NONE'; o = mesh(n[2:], z[n], z['F_' + n[2:]].astype(np.int32), m, 33)
            if n[2] == 'v': o.matrix_world = boat
            elif re.search('gelcoat|paint_tower|paint_yellow|paint_white|galvanised', n): [setattr(link(f'far_{i}_{n}', o.data, t[n[2] == 'r']), 'color', o.color) for i, t in enumerate(far)]
    glow(k, z['lamps'], boat, far)
    say('machine')
    # ---- the sky: two pictures of computed cloud, the fine one only for the eye of the camera
    def image(name, a): h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h, float_buffer=True, is_data=True); i.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1), np.float32)], -1).ravel()); i.pack(); return i
    fine, all_ = np.load(OUT / f"{k['skies']}_fine.npy"), np.load(OUT / k.get('sky', f"{k['skies']}_all.npy")); low = np.repeat(all_[:1] * .55, all_.shape[0], 0); az = math.radians(k['sky_az']); hz = fine[int(len(fine) * 2.2 / 81)].mean(0) * .5 + fine[int(len(fine) * 4 / 81)].mean(0) * .5; I1, I2 = image('sky_fine', fine), image('sky_all', np.concatenate([low, all_], 0))
    def sky(t):
        v = t.node('TexCoord', 'Generated'); x, y, h = t.xyz(v); c, s = math.cos(az), math.sin(az); u = t.math('ARCTAN2', x * -s + y * c, x * c + y * s); e = t.math('ARCSINE', h); m = math.radians(50); eye = t.node('TexEnvironment', 'Color', {0: v}, image=I2, interpolation='Cubic') if k.get('sky') else t.node('TexImage', 'Color', {0: t.join(.5 - u / (2 * m), (e - math.radians(-1)) / math.radians(81), 0.)}, image=I1, extension='EXTEND', interpolation='Cubic'); wide = t.node('TexEnvironment', 'Color', {0: v}, image=I2, interpolation='Linear'); return t.node('Background', 0, {0: t.mix(t.node('LightPath', 'Is Camera Ray'), wide, eye), 1: 1.})
    w = sets.world(sky); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 512; l = bpy.data.lights.new('sun', 'SUN'); l.energy, l.angle, l.color = k.get('sun', 8.), math.radians(1.6), (1., .82, .62); link('sun', l, Vector(S).to_track_quat('Z', 'Y').to_matrix().to_4x4()); materials.haze(1 / k['visibility'], tuple(float(q) for q in hz)); say('haze', hz.round(3))
    # ---- the water
    X, Y, P = water_mesh(k, z, sea); n, m = X.shape; V = np.stack([X + P[..., 1], Y + P[..., 2], P[..., 0]], -1).reshape(-1, 3).astype(np.float32); i = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel(); Q = np.stack([i + m, i + m + 1, i + 1, i], 1).astype(np.int32); o = mesh('sea', V, Q, water(k))
    for name, c in (('fresh', 3), ('old', 4)): a = o.data.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', P[..., c].ravel().astype(np.float32))
    say('sea', V.shape); spray(k, V, P, np.array(boat))

def on_blade(k, z):
    """the lens rides on blade 1: stand = metres down wind of the bent blade, along the chord (minus is the leading edge), and out from the root. It looks back at the hub; aim turns it from there to the side and down towards the horizon, in radians. Gives the place, the way it looks and what is up"""
    B = z['blade1'].copy(); B[:3, 3] /= 1000; tip = z['state'][1]; f = lambda x, y, r: (B @ [x + tip * np.polyval(MODE[::-1], r / 117), y, r, 1])[:3]; at = f(*k['stand']); d = z['hub'] - at; d /= np.linalg.norm(d)
    r = np.cross(d, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, d); a, b = k['aim']; w = d * math.cos(b) - u * math.sin(b); u = d * math.sin(b) + u * math.cos(b); w, r = w * math.cos(a) + r * math.sin(a), r * math.cos(a) - w * math.sin(a); return at, w, u, r
def ride(k, z, view):
    """the camera and the rotor turn together while the shutter is open: the blade stays sharp, the tower and the sea are drawn out"""
    import bpy; from mathutils import Matrix, Vector; at, w, u, r = view; o = bpy.context.scene.camera; o.matrix_world = Matrix(((r[0], u[0], -w[0], at[0]), (r[1], u[1], -w[1], at[1]), (r[2], u[2], -w[2], at[2]), (0, 0, 0, 1))); bpy.context.view_layer.update()
    q = Vector(z['shaft']).to_track_quat('X', 'Z'); e = bpy.data.objects.new('turn', None); bpy.context.scene.collection.objects.link(e); e.matrix_world = Matrix.Translation(z['hub']) @ q.to_matrix().to_4x4(); bpy.context.view_layer.update(); inv = e.matrix_world.inverted(); s = bpy.context.scene; e.rotation_mode = 'QUATERNION'
    for c in [o] + [c for c in bpy.data.objects if c.name.startswith('r_')]: c.parent = e; c.matrix_parent_inverse = inv
    for f in (0, 1, 2): e.rotation_quaternion = q @ __import__('mathutils').Quaternion((1, 0, 0), (f - 1) * k['omega'] / 24); e.keyframe_insert('rotation_quaternion', frame=f)
    for c in e.animation_data.action.fcurves:
        for p in c.keyframe_points: p.interpolation = 'LINEAR'
    s.frame_set(1); s.render.fps = 24; s.render.use_motion_blur = True; s.render.motion_blur_shutter = 24 * k['shutter']; s.cycles.motion_blur_position = 'CENTER'

def weather(flange):
    """the paint of the tower and the foot after some winters: rust and salt run down from every flange and from under the platform, and the lower third is wet"""
    from materials import Tree, rgb
    def make(name, col, rough, tops, wet):
        def go():
            t = Tree('storm_' + name); x, y, h = t.xyz(t.pos); arc = t.math('ARCTAN2', y, x) * 5.; g = t.join(arc, 0., h); c = t.scale(col, .93 + t.noise(t.join(arc * .7, 0., h * .16), 1., 6, .65) * .13); rust = salt = 0.
            for i, (top, l, amount) in enumerate(tops):
                d = top - h; on = t.math('GREATER_THAN', d, 0.); u = t.line(arc + 31.7 * i, 2.1, 5, .72); v = t.line(arc + 11.3 * i + 5, 1.3, 6, .75); wob = t.noise(t.join(arc * 5, 0., h * .5), 1., 4, .6); ru = t.step(u, .53, .74); rust = rust + on * ru * t.math('EXPONENT', 0. - d / (l * (.25 + ru * 1.1))) * (.45 + wob * .8) * amount; salt = salt + on * t.step(v, .50, .72) * t.math('EXPONENT', 0. - d / (l * 1.6)) * (.4 + wob * .7) * amount
            c = t.mix(t.math('MINIMUM', salt * .55, .6), c, rgb(228, 229, 224)); c = t.mix(t.math('MINIMUM', rust * .80, .78), c, rgb(116, 66, 36)); w = t.step(h + (t.noise(g, .22, 5, .6) - .5) * 34, wet[0], wet[1], 1., 0.); run = t.noise(t.join(arc * 3.2, 0., h * .12), 1., 5, .7); w = w * (.55 + t.step(run, .38, .62) * .45); c = t.scale(c, 1 - w * .34); return t.finish(t.bsdf(c, rough - w * (rough - .13), 0., t.bump(run * w * 1.5e-3, t.n), Coat_Weight=w * .5, Coat_Roughness=.08))
        return go
    rgb_ = rgb; tw = [(float(f), 9., 1.) for f in sorted(flange) if f > 16] + [(144.3, 7., .6)]
    def coat(name, col, rough):      # the blades from a quarter of a kilometre: one point of the picture is up to 30 cm of blade, so no dirt finer than that, or it glitters
        def go():
            t = Tree('storm_' + name); p = t.p0; c = t.scale(col, .90 + t.noise(p, .22, 5, .6) * .16); return t.finish(t.bsdf(c, rough + t.noise(p, .5, 3) * .12, 0., t.n, Coat_Weight=.25, Coat_Roughness=.22))
        return go
    blade = {'r_gelcoat': coat('blade', rgb_(222, 226, 226), .26), 'r_gelcoat_red': coat('blade_red', rgb_(158, 26, 22), .26), 'r_edge_tape': coat('tape', rgb_(196, 198, 194), .42), 'r_plastic_grey': coat('fins', rgb_(150, 154, 156), .5)}
    return {**blade, 's_paint_tower': make('tower', rgb_(200, 203, 201), .38, tw, (38., 66.)), 's_paint_yellow': make('yellow', rgb_(228, 164, 10), .40, [(14.6, 3.6, 1.15), (5.2, 2.2, .9)], (9., 15.))}

def glow(k, lamps, boat, far):
    """every lamp lights the wet air round it: a disc that faces the camera, bright in the middle and gone at the rim; and a few of them light the deck they hang over"""
    import bpy, sets; from materials import Tree; from mathutils import Matrix, Vector; eye = Vector(k['at']); V, F, U, C = [], [], [], []; col = [(1., .80, .52), (1., .10, .06), (.25, 1., .45)]
    def disc(p, r, c, a): d = (eye - p).normalized(); x = d.cross(Vector((0, 0, 1))).normalized(); y = x.cross(d); p = p + d * 1.2; n = len(V); V.extend([tuple(p + x * i * r + y * j * r) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); F.append((n, n + 1, n + 2, n + 3)); U.extend([(-1, -1), (1, -1), (1, 1), (-1, 1)]); C.extend([(*(q * a for q in col[c]), 1.)] * 4)
    lit = []
    for x, y, h, c, ship, size in lamps:
        if ship and k.get('noship'): continue
        p = Vector((x, y, h)); p = boat @ p if ship else p; c = int(c)
        if not ship and c == 0 and not (13 < h < 24 or h > 140) or (ship and h < 5): continue      # inside the tower
        if any((p - q).length < 1.1 for q, _ in lit): continue
        lit.append((p, c)); disc(p, (2.4, 2.0, 1.7)[c] * (1.25 if h > 100 else 1.), c, (.9, .8, .7)[c]); disc(p, (.5, .55, .4)[c], c, (13., 9., 12.)[c])
    for a, _ in far: disc(a @ Vector((2., 0, 152.)), 6., 1, 1.1)
    me = bpy.data.meshes.new('glow'); me.from_pydata(V, [], F); a = me.attributes.new('uv2', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.array([(*u, 0) for u in U], np.float32).ravel()); a = me.attributes.new('tone', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.array(C, np.float32).ravel()); t = Tree('glow'); u = t.node('Attribute', 'Vector', attribute_name='uv2'); r = t.node('VectorMath', 'Value', {0: u}, operation='LENGTH'); f = t.math('EXPONENT', 0. - r * r * 9.) * .55 + t.math('EXPONENT', 0. - r * 7.) * .75; f = f * t.step(r, .75, 1., 1., 0.) * t.node('LightPath', 'Is Camera Ray')
    out = t.nt.nodes.new('ShaderNodeOutputMaterial'); add = t.node('AddShader', 0, {0: t.node('BsdfTransparent'), 1: t.node('Emission', 0, {0: t.node('Attribute', 'Color', attribute_name='tone'), 1: f})}); t.nt.links.new(add.s, out.inputs[0]); me.materials.append(t.mat); t.mat.cycles.emission_sampling = 'NONE'; o = sets.link('glow', me); o.visible_shadow = False
    near = [p for p, c in lit if c == 0 and 13 < p.z < 24 and math.hypot(p.x, p.y) < 10][:8]
    for p in near: l = bpy.data.lights.new('deck', 'POINT'); l.energy, l.color, l.shadow_soft_size = k.get('deck_watt', 420.), col[0], .12; setattr(sets.link('deck', l, Matrix.Translation(p + Vector((0, 0, -.25)))), 'visible_glossy', False)
    say(len(lit), 'lamps lit,', len(near), 'light the platform')

def water(k):
    """grey-green water with the sky on it; the small ripples the grid cannot hold are a bump near by and a blur far off. Air under the breaking crests makes it pale green; fresh foam is thick, old foam is a net that the wind has drawn out"""
    from materials import Tree, rgb; t = Tree('storm_water'); fr, old = t.node('Attribute', 'Fac', attribute_name='fresh'), t.node('Attribute', 'Fac', attribute_name='old'); x, y, h = t.xyz(t.pos); d = t.node('CameraData', 'View Distance'); c, s = math.cos(k['wind']), math.sin(k['wind']); along, across = x * c + y * s, y * c - x * s; flat = t.join(x, y, 0.); q = t.join(along * .40, across, 0.)
    cell = lambda v, per, w: 1 - t.math('MINIMUM', t.node('TexVoronoi', 0, {'Vector': t.vec('ADD', v, t.scale(t.noise(v, per * .55, 4, .62, out='Color'), w / per)), 'Scale': per}, feature='DISTANCE_TO_EDGE') / .42, 1.)
    br = t.noise(q, .8, 12, .74); big = t.noise(q, .13, 5, .62); fine = t.noise(flat, 8., 8, .76); e1, e2, e3 = cell(q, .75, 2.4), cell(flat, 2.3, 1.6), cell(flat, 7., 1.2)
    # what is left of a patch of foam: first a sheet, then a sheet with holes, at last only the walls between the holes. The more of it is gone, the wider the holes. The wind draws all of it into streaks
    wall = lambda e, w: t.math('MULTIPLY', t.math('MAXIMUM', (e - (1 - w)) / (w * .55), 0., clamp=True), 1.)
    net = e1 * .46 + e2 * .34 + e3 * .14 + (fine - .5) * .34; age = t.math('MAXIMUM', old, 0.) ** 1.35 + (big - .5) * .55 + (br - .5) * .80; age = t.math('MULTIPLY', t.step(age, .06, 1.02), 1.); in_ = t.step(age, .02, .22)
    f_old = t.math('MAXIMUM', t.math('MAXIMUM', wall(e1, .08 + age * .50) * .80, wall(e2, .06 + age * .52) * t.step(age, .16, .50) * .72), wall(e3, .10 + age * .55) * t.step(age, .38, .80) * .62) * in_ * (.34 + fine * 1.05) + t.step(age, .40, 1.) * (.05 + fine * .22)
    f_new = t.step(fr + (br - .5) * 1.7 + (fine - .5) * 1.1, .90, 1.22) * (.50 + fine * .60); st = t.noise(t.join(along * .030, across * .50, 7.), 1., 6, .62); s2 = t.noise(t.join(along * .055, across * 1.7, 3.), 1., 5, .62); wisp = (t.step(st + (br - .5) * .5, .54, .74) * .62 + t.step(s2 + (br - .5) * .6, .60, .78) * .34) * t.step(net + (fine - .5) * .3, .50, .86) * (.25 + t.step(big, .42, .64) * .75) * k.get('streaks', .85); f = t.math('MAXIMUM', t.math('MAXIMUM', f_old, wisp), f_new, clamp=True)
    near = t.step(d, 60., 900., 1., .12); gust = .55 + t.step(t.noise(q, .045, 4, .6), .35, .65) * .9; crest_ = lambda v, per, d_: 1 - t.abs(t.noise(v, per, d_, .62) * 2 - 1); rip = (crest_(t.join(along * 1.25 + t.noise(flat, .5, 3) * 1.5, across * .55, 0.), 1.5, 5) * .115 + crest_(t.join(along, across * .7, 2.), 5.2, 4) * .034 + t.noise(flat, 19., 3, .6) * .007) * near * gust * k.get('ripple', 1.4); body = t.mix(t.step(h, -2.5, 6.5), (.0085, .0245, .0275, 1), (.0190, .0620, .0600, 1)); body = t.mix(t.step(age, .20, .95) * .85, body, (.046, .098, .096, 1)); n = t.bump(rip, t.n)
    a = t.bsdf(body, (.10 + t.step(d, 40., 900.) * .32) * (.8 + gust * .2), 0., n, IOR=1.333, Specular_IOR_Level=.5); b = t.bsdf(t.scale(rgb(226, 232, 233), .62 + fine * .5), .9, 0., t.bump(fine * .06 + br * .10 + e2 * .03, t.n)); return t.finish(t.blend(f, a, b))      # roughness: the slopes of the waves too small to see, from the wind (Cox and Munk 1954, mean square slope .003 + .00512 U)

def spray(k, V, P, boat):
    """drops: thrown up where the waves hit the pile and the bow, torn off the breaking crests and carried off by the wind. Each is a ball of a few millimetres to centimetres; together they are the white air of a storm"""
    import bpy, sets; from materials import Tree, rgb; r = np.random.default_rng(11); wind = np.array([math.cos(k['wind']), math.sin(k['wind']), 0]); swell = np.array([math.cos(k['swell']), math.sin(k['swell']), 0]); at = np.array(k['at'], float); pts, rad = [], []; q_ = np.linalg.norm(V[:, :2] - at[:2], axis=1); put = lambda p, m, s: (pts.append(p), rad.append(r.lognormal(math.log(m), s, len(p))))
    f = np.where((P[..., 3].ravel() > .72) & (q_ < 1100) & (q_ > k.get('spray_from', 24)) & (np.hypot(V[:, 0], V[:, 1]) > 9))[0]
    if len(f):      # spindrift: a comb of streamers off each crest, longer than high
        p = q_[f] ** 1.5; j = r.choice(f, int(k.get('crest', 900000)), p=p / p.sum()); gust = r.random(4001)[(V[j, 0] * -wind[1] * 1.1 + V[j, 1] * wind[0] * 1.1).astype(int) % 4001]; run = r.exponential(1., len(j)) * (1.2 + 7.5 * gust ** 2); e = r.exponential(.16, len(j)) + run * .055 * r.random(len(j)); put(V[j] + wind * run[:, None] + np.stack([r.normal(0, .3, len(j)), r.normal(0, .3, len(j)), e], -1), .0062, .55)
    ang = math.atan2(-swell[1], -swell[0]); lvl = float(np.median(V[(np.hypot(V[:, 0], V[:, 1]) > 5.2) & (np.hypot(V[:, 0], V[:, 1]) < 9), 2]))
    for jet in range(int(k.get('jets', 90))):      # the pile: tongues of water run up its weather side, tear into strings and fall back, the wind takes the tops
        a = ang + r.normal(0, .55); n = int(r.integers(6000, 15000)); hgt = min(r.exponential(4.6) * math.cos((a - ang) * .6) ** 2 + 1.4, 15.); st = int(r.integers(5, 13)); own_ = r.integers(0, st, n); top = r.random(st) ** .8 * .8 + .2; lean = r.normal(0, .26, st); u = r.random(n) ** 1.15 * hgt * top[own_]; sp = .07 + u * .045; b = a + (lean[own_] * (.35 + u * .30) + r.normal(0, 1, n) * sp) / 5.2; q = 5.15 + np.abs(r.normal(0, 1, n)) * sp + u * .16 * (.5 + np.abs(lean[own_]) * 2); put(np.stack([q * np.cos(b), q * np.sin(b), u + lvl - .3], -1) + wind * (u ** 1.5 * .10)[:, None] * r.random(n)[:, None], .0125, .6)
    for jet in range(0 if k.get('noship') else 90):      # the bow: two sheets thrown out and back
        side = 1 if jet % 2 else -1; n = int(r.integers(4000, 13000)); x0 = 39.5 - r.exponential(5.); hgt = min(r.exponential(3.4) + 1., 11.); u = r.random(n) ** 1.3 * hgt; out = .4 + u * r.uniform(.35, .9) + np.abs(r.normal(0, .35, n)); hb = np.interp(x0, [10, 25, 33, 40], [9.3, 7.4, 4.2, .4]); w = np.c_[x0 - u * .5 + r.normal(0, .5 + u * .12, n), side * (hb + out), u - .4, np.ones(n)]; put((w @ boat.T)[:, :3] + wind * (u ** 1.35 * .30 * r.random(n))[:, None], .0120, .6)
    pts, rad = np.concatenate(pts).astype(np.float32), np.concatenate(rad).astype(np.float32); far = np.linalg.norm(pts - at, axis=1); ok = far > 26; pts, rad = pts[ok], (rad * np.clip(far / 170, .14, 1.6))[ok]; me = bpy.data.meshes.new('spray'); me.vertices.add(len(pts)); me.vertices.foreach_set('co', pts.ravel()); a = me.attributes.new('rad', 'FLOAT', 'POINT'); a.data.foreach_set('value', rad); t = Tree('drops'); mat = t.finish(t.bsdf(rgb(232, 237, 239), .6, 0.)); o = sets.link('spray', me)
    g = bpy.data.node_groups.new('drops', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); i, u = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput'); mp, na, sm = g.nodes.new('GeometryNodeMeshToPoints'), g.nodes.new('GeometryNodeInputNamedAttribute'), g.nodes.new('GeometryNodeSetMaterial'); na.data_type = 'FLOAT'; na.inputs[0].default_value = 'rad'; sm.inputs['Material'].default_value = mat; g.links.new(i.outputs[0], mp.inputs['Mesh']); g.links.new(na.outputs['Attribute'], mp.inputs['Radius']); g.links.new(mp.outputs[0], sm.inputs[0]); g.links.new(sm.outputs[0], u.inputs[0]); q = o.modifiers.new('drops', 'NODES'); q.node_group = g; say(f'{len(pts):,} drops')

def main():
    import bpy, scene; name = next((a for a in sys.argv[sys.argv.index('--') + 1:] if a in VIEWS), 'whole'); k = {**VIEW, **VIEWS[name], **{a: (json.loads(b) if b[:1] in '[-0123456789' else b) for a, b in (x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:] if '=' in x)}}; bpy.ops.wm.read_factory_settings(use_empty=True); w = int(k['w']); h = int(w / k['ratio']); build(k); scene.camera(k['at'], k['to'], 18 / max(k['ratio'], 1) / math.tan(math.radians(k['fov']) / 2) if 'fov' in k else k['lens']); 'view' in k and ride(k, np.load(OUT / k['pack']), k['view']); scene.settings(w, h, int(k['s']), 4, k['exposure'], bounces=5); s = bpy.context.scene; s.cycles.filter_width = 1.5; s.cycles.use_light_tree = True      # the sun is one light among many: without the tree the thin blades glitter
    if k.get('crop'): x0, x1, y0, y1 = k['crop']; s.render.use_border = s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = x0, x1, y0, y1
    out = ROOT / k.get('out', f'renders/work/{name}.png'); out.parent.mkdir(parents=True, exist_ok=True); s.render.filepath = str(out); bpy.ops.render.render(write_still=True); say('wrote', out)

def tone(src, dst):
    """the bare sky through the same film as the pictures: python side, called inside Blender with -- tone src.npy dst.png"""
    import bpy, scene; a = np.load(src)[..., :3]; h, w = a.shape[:2]; bpy.ops.wm.read_factory_settings(use_empty=True); scene.settings(64, 64, 1, 4, 0.); i = bpy.data.images.new('sky', w, h, float_buffer=True); i.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1), np.float32)], -1).astype(np.float32).ravel()); i.update(); i.save_render(str(dst), scene=bpy.context.scene); say('toned', dst)
def panorama(png, k):
    """the toned sky to renders/sky_storm.webp, its light as numbers beside it"""
    from PIL import Image; im = Image.open(png).convert('RGB'); out = ROOT / 'renders/sky_storm.webp'; W, H = im.size; a = np.load(OUT / 'panorama.npy'); lin = lambda q: (np.asarray(q, float) / 255) ** 2.2; b = np.asarray(im)
    for q in range(95, 40, -3):
        im.save(out, quality=q, method=6)
        if out.stat().st_size < 245e3: break
    el = 60 - 62 * (np.arange(H) + .5) / H; w = np.cos(np.radians(el)) * (el > 0); f = a[::-1]; mean = (f * w[:, None, None]).sum((0, 1)) / w.sum() / W; S = sun_dir(k); az = np.degrees(-np.pi + 2 * np.pi * (np.arange(W) + .5) / W); band = (el > 0) & (el < 6); bar = f[band].mean((0, 2)); bar = np.convolve(np.r_[bar[-60:], bar, bar[:60]], np.ones(121) / 121, 'valid')
    sun = np.array([1., .82, .62]) * k.get('sun', 8.); r = lambda v, n=4: [round(float(x), n) for x in v]
    json.dump({'about': 'Made by machine/look/sea.py. A computed cloud field, not a photograph. Page axes: x down wind along the shaft, y to the side, z up.', 'picture': {'file': 'sky_storm.webp', 'width': W, 'height': H, 'u': 'atan2(y, x) / (2 pi) + 0.5, left to right', 'azimuth_left_deg': -180, 'azimuth_right_deg': 180, 'elevation_top_deg': 60, 'elevation_bottom_deg': -2, 'horizon_v_from_top': round(60 / 62, 5), 'tone': 'AgX, medium high contrast, as the other pictures; sRGB 8 bit'}, 'sun': {'azimuth_deg': k['sun_az'], 'elevation_deg': k['sun_el'], 'direction_to_sun': r(S), 'colour_linear': [1., .82, .62], 'irradiance_scene': r(sun, 3), 'kind': 'assumed: a winter midday sun at about 54 degrees north, through a hole behind the camera'}, 'sky_linear_scene': {'mean_radiance_0_to_60_deg': r(mean), 'sun_to_sky': round(float(sun.mean() / (math.pi * mean.mean())), 2), 'zenith': r(f[:H // 16].mean((0, 1))), 'horizon_at_the_break': r(f[band][:, np.abs(az - k['sky_az']) < 6].mean((0, 1))), 'horizon_away_from_it': r(f[band][:, np.abs(az + 135) < 20].mean((0, 1)))}, 'break_azimuth_deg': round(float(az[np.abs(az - 45) < 50][bar[np.abs(az - 45) < 50].argmax()]), 1)}, open(ROOT / 'renders/sky_storm.json', 'w'), indent=1); say('panorama', out.stat().st_size, 'bytes, quality', q)
def develop(src, dst, size=None):
    """the darkroom: a little glare round what is bright, darker corners, a lens that is not perfect at the edge, the grain of a small sensor, jpg"""
    from PIL import Image, ImageFilter
    im = Image.open(src).convert('RGB'); a = np.asarray(im, np.float32) / 255; h, w = a.shape[:2]; lin = a ** 2.2; soft = lambda r: np.stack([np.asarray(Image.fromarray(np.clip(lin[..., c] * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * w / 900)), np.float32) / 255 for c in range(3)], -1); lin = lin * .93 + soft(2.2) * .04 + soft(24) * .04
    y, x = np.mgrid[0:h, 0:w]; r2 = ((x - w / 2) ** 2 + (y - h / 2) ** 2) / (w * w / 4 + h * h / 4); lin *= (1 - .22 * r2 ** 1.3)[..., None]; g = np.random.default_rng(3); n = g.normal(0, 1, (h, w)).astype(np.float32); n = (n + np.roll(n, 1, 0) * .5 + np.roll(n, 1, 1) * .5) / 1.22; col = g.normal(0, 1, (h, w, 3)).astype(np.float32); b = np.clip(lin, 0, 1) ** (1 / 2.2); b = b + (n[..., None] * .008 + col * .004) * (1.15 - b); Image.fromarray((np.clip(b, 0, 1) * 255 + .5).astype(np.uint8)).save(dst, quality=93, subsampling=0); say('developed', dst)
if __name__ == '__main__' and sys.argv[1:2] == ['develop']: develop(*sys.argv[2:4])
if __name__ == '__main__' and sys.argv[1:2] == ['panorama']: panorama(sys.argv[2], {**VIEW, **VIEWS['page']})
if __name__ == '__main__' and '--' in sys.argv: a_ = sys.argv[sys.argv.index('--') + 1:]; tone(*a_[1:3]) if a_[:1] == ['tone'] else main()
