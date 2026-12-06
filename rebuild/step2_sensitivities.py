from core import *
V,F=load_data(PROC,'test'); main=pd.read_parquet('results/rebuilt_main_preds.parquet')
out=[]
out+=hyps(main,'main rebuilt')
# thresholds
for lab,nm in [('short_05','shortfall threshold 0.05'),('short_15','shortfall threshold 0.15')]:
    P=run(V,F,lab=lab); r=hyps(P,nm,h2=False); r[0]['prevalence']=P.short_10.mean(); out+=r
# OLS trend
W=V.copy(); W['anom']=W.anom_ols; W['trend_huber']=W.trend_ols; W['short_10']=np.where(W.anom.notna(),(W.anom<-0.10).astype(float),np.nan)
out+=hyps(run(W,F),'OLS trend')
# T1 only
out+=hyps(main[main.tier=='T1_official'],'T1 only (a) scored on official rows')
out+=hyps(run(V[V.tier=='T1_official'],F),'T1 only (b) refitted on official rows')
# strict panel
s=pd.read_parquet(PROC/'faostat_yield_clean_strict_v26.parquet'); s['m49']=pd.to_numeric(s['Area Code (M49)'].astype(str).str.replace("'",''),errors='coerce').astype(int)
keys=s[['crop','m49']].drop_duplicates()
out+=hyps(run(V.merge(keys,on=['crop','m49']),F),'strict panel')
# wheat dominant season: first prove aggregation can be regenerated
c=pd.read_parquet(PROC/'features_component_year.parquet'); cty=pd.read_parquet(PROC/'features_country_crop_year.parquet')
def agg(c):
    G=['m49','crop','year']; res={}
    for f in F:
        w=c.area_w*(c.wet_coverage if f.endswith('wet') else 1); ok=c[f].notna()
        t=pd.DataFrame({'m49':c.m49,'crop':c.crop,'year':c.year,'n':np.where(ok,c[f].fillna(0)*w,0),'d':np.where(ok,w,0)}).groupby(G).sum()
        res[f]=t.n/t.d.replace(0,np.nan)
    return pd.DataFrame(res).reset_index()
a=agg(c); m=cty.merge(a,on=['m49','crop','year'],suffixes=('','_n'))
gap={f:float(np.nanmax(np.abs(m[f]-m[f+'_n'])/(1+np.abs(m[f])))) for f in F}
print('regeneration rows',len(m),len(cty),'worst relative gap',max(gap.values()),max(gap,key=gap.get))
flag=[4,32,64,196,398,404,410,417,426,484,554,586,682,762,834,858,887,894]
wh=c[(c.crop=='wheat')&c.m49.isin(flag)]
print('wheat components',wh.component.unique())
ar=wh.groupby(['m49','component','year'])['area_w'].sum().groupby(['m49','component']).mean()
dom=ar.groupby('m49').idxmax()
keep=pd.DataFrame(list(dom.values),columns=['m49','component'])
print('countries with two seasons',int((ar.groupby('m49').size()>1).sum()),'of',len(keep))
new=agg(wh.merge(keep,on=['m49','component']))
V2=V.copy(); key=pd.MultiIndex.from_frame(V2[['m49','crop','year']]); nk=new.set_index(['m49','crop','year'])
mask=key.isin(nk.index)
V2.loc[mask,F]=nk.loc[key[mask],F].values
print('wheat rows replaced',int(mask.sum()))
P=run(V2,F); out+=hyps(P,'wheat dominant season')
R=pd.DataFrame(out); R.to_csv('results/sensitivity_H1_H2.csv',index=False)
print(R[['analysis','hypothesis','n_rows','n_series','b1','lgb','diff','ci_low','ci_high','p_one_sided','supported_after_Holm']].round(4).to_string(index=False))
