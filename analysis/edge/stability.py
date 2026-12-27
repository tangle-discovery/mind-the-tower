#!/usr/bin/env python3
"""Motion limits by a linear method: the blade's own shapes (team model) plus strip aerodynamics.
flutter: Theodorsen lift and moment, still air, straight blade, centrifugal stiffening and in plane softening, Coriolis and mean bending left out.
parked:  quasi steady lift and drag from the polars, blade feathered at 90 deg, wind from the side; damping of the first edge shape.
usage: python3 stability.py <beam.json> [out.json]"""
import json, sys, numpy as np
from scipy.special import hankel2
from scipy.linalg import eig
RHO=1.225
def load(p):
    b=json.load(open(p)); n,K=b['n'],b['K']
    for k in('ds','s','m','chord','twist','rthick','axis_from_le_m','freq'): b[k]=np.array(b[k])
    psi=np.array(b['psi']).reshape(n,K,3); ds=b['ds'][:,None]
    c=np.cumsum(psi*ds[:,:,None],0); mid=c-psi*ds[:,:,None]/2          # rotations at mid element about x, y, z
    sx,sy=mid[:,:,1],-mid[:,:,0]                                         # slopes of x and y displacement
    ux=np.cumsum(sx*ds,0)-sx*ds/2; uy=np.cumsum(sy*ds,0)-sy*ds/2
    if 'ex' in b: ux,uy=ux+mid[:,:,2]*np.array(b['ey'])[:,None],uy-mid[:,:,2]*np.array(b['ex'])[:,None]   # the section twists about its shear centre, the strips are read at the pitch axis
    b.update(ux=ux,uy=uy,th=mid[:,:,2],sx=sx,sy=sy); return b
def flutter(b,zeta=0.005,gj=1.0,mults=np.arange(0.6,4.01,0.05)):
    n,K=b['n'],b['K']; w0=2*np.pi*b['freq']; ds=b['ds']; bb=b['chord']/2; a=2*b['axis_from_le_m']/b['chord']-1; be=b['twist']; r=b['s']+b['hub_r']
    w=b['ux']*np.cos(be)[:,None]-b['uy']*np.sin(be)[:,None]; th=b['th']      # w along the lift, th nose up
    lift=b['rthick']<0.5; out=[]
    for mu in mults:
        Om=b['omega']*mu; U=Om*r; T=np.array([np.sum(b['m'][i:]*r[i:]) for i in range(n)])*Om**2
        Kg=(b['sx']*(T*ds)[:,None]).T@b['sx']+(b['sy']*(T*ds)[:,None]).T@b['sy']-Om**2*(b['uy']*b['m'][:,None]).T@b['uy']
        worst=(-9,0,None)
        for guess in np.arange(0.3,8.0,0.1)*2*np.pi*(240/b['D']):
            k=guess*bb/U; C=hankel2(1,k)/(hankel2(1,k)+1j*hankel2(0,k)); C=np.where(lift,C,0); L=lift*1.0
            M=np.eye(K,dtype=complex); D=np.diag(2*zeta*w0).astype(complex); S=np.diag(w0**2)+Kg.astype(complex)
            P=np.pi*RHO*bb**2*L*ds; Q=2*np.pi*RHO*U*bb*C*ds
            def add(A,co,l,rr): A-=(l*co[:,None]).T@rr
            # lift works on w
            add(M,-P,w,w); add(M,-P*bb*a,w,th); add(D,P*U,w,th); add(D,-Q,w,w); add(S,Q*U,w,th); add(D,Q*bb*(.5-a),w,th)
            # moment works on th
            add(M,-P*bb*a,th,w); add(D,-P*U*bb*(.5-a),th,th); add(M,-P*bb**2*(1/8+a*a),th,th); Qm=Q*bb*(a+.5)
            add(D,-Qm,th,w); add(S,Qm*U,th,th); add(D,Qm*bb*(.5-a),th,th)
            A=np.block([[np.zeros((K,K)),np.eye(K)],[-np.linalg.solve(M,S),-np.linalg.solve(M,D)]]); l,v=np.linalg.eig(A)
            j=np.where(np.abs(l.imag-guess)<0.05*2*np.pi*(240/b['D']))[0]
            for i in j:
                z=-l[i].real/abs(l[i])
                if worst[2] is None or z<worst[0]: worst=(z,abs(l[i].imag)/2/np.pi,np.abs(v[:K,i]))
        z,f,sh=worst; out.append((mu,z,f,None if sh is None else [int(x)+1 for x in np.argsort(-sh)[:3]]))
    fl=next((o for i,o in enumerate(out) if o[1]<0),None); return dict(speed_over_rated=None if fl is None else float(fl[0]),Hz=None if fl is None else float(fl[2]),shapes=None if fl is None else fl[3],curve=[[round(float(o[0]),2),round(float(o[1])*100,2)] for o in out[::4]])
def polar(b):
    af=sorted(b['airfoils'],key=lambda x:x['rthick']); g=np.arange(-180,181,2.0); t=np.array([x['rthick'] for x in af]); cl=np.array([np.interp(g,x['alpha_deg'],x['cl']) for x in af]); cd=np.array([np.interp(g,x['alpha_deg'],x['cd']) for x in af])
    def f(al,rt):
        i=min(max(np.searchsorted(t,rt)-1,0),len(t)-2); q=min(max((rt-t[i])/(t[i+1]-t[i]),0),1); al=(al+180)%360-180
        return (1-q)*np.interp(al,g,cl[i])+q*np.interp(al,g,cl[i+1]),(1-q)*np.interp(al,g,cd[i])+q*np.interp(al,g,cd[i+1])
    return f
def parked(b,V=50.0,yaws=range(-90,91,5),az=range(0,360,30),zeta=0.005,pitch=90.0):
    f=polar(b); w0=2*np.pi*b['freq']; e=1; rows=[]
    def force(vx,vy,i): # blade root frame turned with the pitch drive: chord direction and normal of this section
        be=b['twist'][i]; cx,cy=np.sin(be),np.cos(be); nx,ny=np.cos(be),-np.sin(be); uc=vx*cx+vy*cy; un=vx*nx+vy*ny; al=np.degrees(np.arctan2(un,uc)); W2=vx*vx+vy*vy; cl,cd=f(al,b['rthick'][i]); W=np.sqrt(W2); q=.5*RHO*W2*b['chord'][i]
        dx,dy=vx/W,vy/W; lx,ly=(nx-dx*(nx*dx+ny*dy)),(ny-dy*(nx*dx+ny*dy)); h=np.hypot(lx,ly)+1e-12; sg=1.0 if un>=0 or True else -1
        # lift direction: flow turned 90 deg towards the suction side
        lx,ly=dy,-dx
        if lx*nx+ly*ny<0 and abs(al)<90 or lx*nx+ly*ny>0 and abs(al)>90: lx,ly=-lx,-ly
        return q*(cl*lx+cd*dx),q*(cl*ly+cd*dy)
    for y in yaws:
        zs=[]
        for p in az:
            vx0=V*np.cos(np.radians(y)); vy0=V*np.sin(np.radians(y))*np.cos(np.radians(p)); c,s=np.cos(np.radians(pitch)),np.sin(np.radians(pitch)); vx=vx0*c-vy0*s; vy=vx0*s+vy0*c; Z=0
            for i in range(b['n']):
                h=0.5; F=lambda a,d:np.array(force(vx+a,vy+d,i)); J=np.stack([(F(h,0)-F(-h,0))/2/h,(F(0,h)-F(0,-h))/2/h],1); u=np.array([b['ux'][i,e],b['uy'][i,e]]); Z+=u@J@u*b['ds'][i]
            zs.append(Z/2/w0[e])
        rows.append((y,min(zs),float(np.mean(zs))))
    w=min(rows,key=lambda r:r[1]); return dict(structural_pct=zeta*100,worst_yaw=w[0],worst_aero_pct=w[1]*100,utilisation=-w[1]/zeta,mean_over_azimuth_at_worst=w[2]*100,by_yaw=[[r[0],round(r[1]*100,2),round(r[2]*100,2)] for r in rows])
if __name__=='__main__':
    b=load(sys.argv[1]); r=dict(D=b['D'],freq=[round(x,3) for x in b['freq'][:8]],flutter=flutter(b),parked=parked(b)); s=json.dumps(r,default=float)
    print(s) if len(sys.argv)<3 else open(sys.argv[2],'w').write(s)
