#!/usr/bin/env python3
"""Turns analysis/edge/capacity.json into the readable table capacity.csv, and works out the few capacities that need a sum. usage: python3 table.py"""
import json, csv, math, os
here=os.path.dirname(os.path.abspath(__file__)); c=json.load(open(here+'/../../edge/capacity.json')); rows=[]
def walk(p,v):
    if isinstance(v,dict) and ('value' in v or 'kind' in v):
        val=v.get('value'); val='; '.join(f'{k}={x}' for k,x in v.items() if k in('Rt','Rc','m','m1','m2','a1','a2','knee','tref_mm','k')) if val is None else val
        rows.append([p,json.dumps(val) if isinstance(val,(list,dict)) else val,v.get('unit',''),json.dumps(v.get('range',v.get('m_range',''))) if v.get('range') or v.get('m_range') else '',v.get('kind',''),v.get('from',v.get('why','')),v.get('settled_by','')])
    elif isinstance(v,dict):
        for k,x in v.items(): walk(p+'.'+k if p else k,x)
walk('',c); csv.writer(open(here+'/capacity.csv','w',newline='')).writerows([['name','value','unit','range','kind','source or reason','what would settle it']]+rows)
kinds={}
for r in rows: kinds[r[4]]=kinds.get(r[4],0)+1
print(len(rows),'capacities',kinds)
# sums by hand: the stud by IEC 61400-6 amendment 1 (final draft 2025), page 25
st=c['stud']; v=lambda k: st[k]['value']; d=v('thread'); ks=(30/d)**v('size_exponent'); r2=v('detail_category_MPa')*ks/v('gm'); kb=.5+.5*math.log(d/36)/math.log(150/36); N=7.5e7
print(f'M{d} stud: size factor {ks:.3f}, {r2:.1f} MPa range at 2 million cycles, {r2*(2e6/N)**.2:.1f} at 75 million; bending counted by {kb:.3f}; {v("pull_MPa_per_kN")+kb*v("bending_MPa_per_kN"):.4f} MPa per kN of blade pull')
print(f'main bearing needs C/P = {(7.5e7/1e6)**.3:.2f} for 75 million turns at basic L10')
print(f'pitch bearing ball 120 mm: 58 d^2 = {58*120**2/1e6:.3f} MN at 4200 MPa; ')
