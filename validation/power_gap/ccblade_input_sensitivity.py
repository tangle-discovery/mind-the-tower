import os,numpy as np
here=os.path.dirname(os.path.abspath(__file__)); os.environ['IEA15_AIRFOILS']='/none'
src=open(here+'/ccblade_terms.py').read().split('rows = []')[0]; ns={'__file__':here+'/ccblade_terms.py'}; exec(compile(src,'t','exec'),ns)
from scipy.interpolate import PchipInterpolator
AF=ns['AF'];B=ns['B'];ip=ns['ip'];AOA=ns['AOA']
def pol(n):
    th=[f['rthick'] for f in AF];o=[]
    G={k:PchipInterpolator(th,np.array([np.interp(AOA,f['alpha_deg'],f[k]) for f in AF])) for k in('cl','cd')}
    for e in np.linspace(0,1,n): t=float(ip(B['rthick'],e)); o.append((AOA,G['cl'](t),G['cd'](t)))
    return o
R=120.97*np.cos(np.radians(4));V=25.;om=7.5175*np.pi/30;q=.5*1.225*np.pi*R*R*V*V
for name,k in (('n50 linear',{}),('n60 linear',dict(n=60)),('n50 pchip polars',dict(pol=pol(50))),('n60 pchip polars',dict(n=60,pol=pol(60))),('n60 pchip no shear',dict(n=60,pol=pol(60),shear=0.)),('n60 pchip shear .11',dict(n=60,pol=pol(60),shear=.11)),('n60 pchip 8 sectors',dict(n=60,pol=pol(60),sect=8))):
    a=dict(tilt=6.,shear=.12,sect=4);a.update(k);cp,ct=ns['run'](U=V,tsr=om*R/V,pitch=22.829,**a);print(name,round(cp*q*V/1e6,3),round(ct*q/1e6,4),flush=True)
