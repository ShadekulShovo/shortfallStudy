import pandas as pd, numpy as np
from scipy.stats import kendalltau
P='data/'
c=pd.read_parquet(P+'faostat_yield_clean.parquet'); c['m49']=pd.to_numeric(c['Area Code (M49)'].astype(str).str.replace("'",''),errors='coerce').astype(int)
rm=pd.read_parquet(P+'remap_cell05_to_merra2.parquet'); win=pd.read_parquet(P+'feature_windows.parquet')
s=pd.read_parquet(P+'season_components_v1_ggcmi_rice.parquet'); s=s[s.crop=='rice'].merge(c[['crop','m49']].drop_duplicates())
print(s.component.value_counts().to_dict())
s=s[s.component.str.contains('1')] if s.component.str.contains('1').any() else s
s['pd']=np.rint(s.planting_day).astype(int); s['gl']=np.rint(s.gsl).astype(int)
m=s.merge(rm,on='cell'); m['w']=m.area_ha*m.frac
m=m.merge(win[['mj','mi','pd','gl','wid']],on=['mj','mi','pd','gl'],how='left')
print('rice ri1 area share with existing weather windows',round(m.w[m.wid.notna()].sum()/m.w.sum(),3),'missing unique windows',m[m.wid.isna()][['mj','mi','pd','gl']].drop_duplicates().shape[0],'blocks',m[m.wid.isna()].assign(bj=lambda d:d.mj//15,bi=lambda d:d.mi//15)[['bj','bi']].drop_duplicates().shape[0])
# component B: try readings until the logged validation value is matched
g=pd.read_parquet(P+'gaez_v5_country.parquet'); panel=c[['crop','m49']].drop_duplicates()
def tau(ms,per,a,b,minn,rank,use_panel,pos):
    o=c[c.Year.between(a,b)].groupby(['crop','m49'])['yield_tha'].agg(['mean','size']).reset_index(); o=o[o['size']>=minn]
    q=g[(g.mapset==ms)&(g.period==per)].dropna(subset=['value'])
    if pos: q=q[q.value>0]
    if use_panel: q=q.merge(panel)
    if rank=='before': q=q.assign(pg=q.groupby('crop').value.rank(pct=True)); o=o.assign(po=o.groupby('crop')['mean'].rank(pct=True))
    m=q.merge(o,on=['crop','m49'])
    if rank=='after': m['pg']=m.groupby('crop').value.rank(pct=True); m['po']=m.groupby('crop')['mean'].rank(pct=True)
    t=np.array([kendalltau(x.pg,x.po)[0] for _,x in m.groupby('m49') if len(x)>=2]); t=t[np.isfinite(t)]
    r=np.random.default_rng(42); bs=[t[r.integers(0,len(t),len(t))].mean() for _ in range(2000)]
    return len(t),t.mean(),np.percentile(bs,[2.5,97.5])
hits=[]
for minn in (1,3,5,7,8,10):
  for rank in ('before','after'):
    for up in (False,True):
      for pos in (False,True):
        n,t,ci=tau('RES05-YLX','HP8100',2006,2015,minn,rank,up,pos)
        hits.append((abs(t-0.19122908780892292),minn,rank,up,pos,n,t))
hits.sort()
for h in hits[:6]: print('gap %.5f minyears %d rank %s panel %s positive %s countries %d tau %.5f'%h)
