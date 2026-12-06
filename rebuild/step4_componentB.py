import pandas as pd, numpy as np, json
from scipy.stats import kendalltau
P='data/'
c=pd.read_parquet(P+'faostat_yield_clean.parquet'); g=pd.read_parquet(P+'gaez_v5_country.parquet')
c['m49']=pd.to_numeric(c['Area Code (M49)'].astype(str).str.replace("'",''),errors='coerce').astype(int)
def tau(ms,per,a,b,minn):
    o=c[c.Year.between(a,b)].groupby(['crop','m49'])['yield_tha'].agg(['mean','size']).reset_index(); o=o[o['size']>=minn]
    q=g[(g.mapset==ms)&(g.period==per)].dropna(subset=['value']); q=q[q.value>0]
    m=q.merge(o,on=['crop','m49']); m['pg']=m.groupby('crop').value.rank(pct=True); m['po']=m.groupby('crop')['mean'].rank(pct=True)
    t=np.array([kendalltau(x.pg,x.po)[0] for _,x in m.groupby('m49') if len(x)>=2]); t=t[np.isfinite(t)]
    r=np.random.default_rng(42); bs=[t[r.integers(0,len(t),len(t))].mean() for _ in range(2000)]
    lo,hi=np.percentile(bs,[2.5,97.5]); return dict(mapset=ms,gaez_period=per,observed=f'{a} to {b}',countries=len(t),mean_tau=t.mean(),ci_low=lo,ci_high=hi)
R=pd.DataFrame([tau(ms,per,a,b,mn) for a,b,mn in [(2006,2015,1),(2016,2024,5)] for ms in ('RES05-YLX','RES05-SXX') for per in ('HP8100','HP0120')])
R.to_csv('results/component_B_tau.csv',index=False); print(R.round(5).to_string(index=False)); import sys, os
# optional: pass the original project folder to print its logged component B result next to the rebuilt values
if len(sys.argv) > 1: print(open(os.path.join(sys.argv[1], 'logs', 'component_B_result.json')).read())
