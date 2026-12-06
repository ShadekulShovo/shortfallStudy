import numpy as np, pandas as pd, lightgbm as lgb, warnings
from pathlib import Path
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.preprocessing import StandardScaler
from aw_models import load_data, build
warnings.filterwarnings('ignore')
PROC=Path('data'); ORIG=range(2016,2025); K=['crop','m49','origin']

def baselines(g,o,lab):
    tr=g[g.role=='train'].sort_values(['crop','m49','year']).copy(); tg=g[(g.role=='target')&g.anom.notna()].copy()
    cr=tr.groupby('crop')[lab].mean().rename('cr')
    s=tr.groupby(['crop','m49'])[lab].agg(k='sum',n='count').reset_index().merge(cr,on='crop')
    s['p_b0']=(s.k+5*s.cr)/(s.n+5)
    tg=tg.merge(s[['crop','m49','p_b0']],on=['crop','m49'],how='left'); tg['p_b0']=tg.p_b0.fillna(tg.crop.map(cr)); tg['anom_b0']=0.
    tr['lag']=tr.groupby(['crop','m49'])['anom'].shift(1)
    ok=tr.groupby(['crop','m49'])['year'].shift(1)==tr.year-1
    pr=tr[ok&tr.lag.notna()&tr.anom.notna()]
    tg=tg.merge(tr[tr.year==o-1][['crop','m49','anom']].rename(columns={'anom':'lag'}),on=['crop','m49'],how='left')
    tg['anom_b1']=0.; tg['p_b1']=tg.p_b0
    for c,pc in pr.groupby('crop'):
        phi=(pc.lag*pc.anom).sum()/(pc.lag**2).sum(); m=(tg.crop==c)&tg.lag.notna()
        tg.loc[m,'anom_b1']=phi*tg.loc[m,'lag']
        tg.loc[m,'p_b1']=LogisticRegression().fit(pc[['lag']],pc[lab]).predict_proba(tg.loc[m,['lag']])[:,1]
    return tg[['crop','m49','p_b0','p_b1','anom_b0','anom_b1']].assign(origin=o)

def lgbm(nl,mc):
    return dict(num_leaves=nl,min_child_samples=mc,learning_rate=0.03,n_estimators=600,subsample=0.8,subsample_freq=1,
                colsample_bytree=0.7,reg_lambda=1.0,random_state=42,verbose=-1)

def run(V,F,lab='short_10',extra=False,plant=False,label=''):
    out=[]
    for o,g in V.groupby('origin'):
        g=g.copy(); g['short_10']=g[lab]
        B=baselines(g,o,'short_10')
        for crop,gc in g.groupby('crop'):
            d=build(gc,o,crop,F); tr,tg=d['tr'],d['tg']
            if not len(tg): continue
            res=tg[['crop','m49','year','origin','anom','short_10','area_ha','major','tier']].copy()
            X=np.hstack([d['Z_tr'],d['C_tr'],d['L_tr']]); Xt=np.hstack([d['Z_tg'],d['C_tg'],d['L_tg']])
            mr=lgb.LGBMRegressor(**lgbm(15,20)).fit(X,d['y_reg']); mc=lgb.LGBMClassifier(**lgbm(7,50)).fit(X,d['y_cls'])
            res['anom_lgb_u']=mr.predict(Xt,num_iteration=400); res['p_lgb_u']=mc.predict_proba(Xt,num_iteration=200)[:,1]
            if extra:
                A=np.hstack([d['Z_tr'],d['L_tr']]); At=np.hstack([d['Z_tg'],d['L_tg']]); sc=StandardScaler().fit(A); A,At=sc.transform(A),sc.transform(At)
                res['anom_ridge_wxlag']=Ridge(alpha=10).fit(A,d['y_reg']).predict(At)
                res['p_logit_wxlag']=LogisticRegression(C=0.1,max_iter=2000).fit(A,d['y_cls']).predict_proba(At)[:,1]
            if plant:
                rows=[]; idx=[]
                trm=tr.m49.values
                for i,m in enumerate(tg.m49.values):
                    s=np.where(trm==m)[0]
                    rows.append(np.hstack([d['Z_tr'][s],np.repeat(d['C_tg'][i:i+1],len(s),0),np.repeat(d['L_tg'][i:i+1],len(s),0)])); idx+= [i]*len(s)
                S=np.vstack(rows); a=mr.predict(S,num_iteration=400); p=mc.predict_proba(S,num_iteration=200)[:,1]
                q=pd.DataFrame({'i':idx,'a':a,'p':p}).groupby('i')
                res['n_scen']=q.size().values; res['anom_plant_lgb']=q.a.mean().values; res['p_plant_lgb']=q.p.mean().values
                res['anom_plant_lgb_q10']=q.a.quantile(.1).values; res['anom_plant_lgb_q90']=q.a.quantile(.9).values
            out.append(res.merge(B,on=K,how='left'))
    return pd.concat(out,ignore_index=True)

def boot(P,a,b,y,kind,seed=42,B=2000):
    s=pd.DataFrame({'c':P.crop+'_'+P.m49.astype(str),'a':(P[a]-P[y])**2,'b':(P[b]-P[y])**2}).groupby('c').agg(a=('a','sum'),b=('b','sum'),n=('a','size'))
    A,Bv,n=s.a.values,s.b.values,s.n.values;k=len(s)
    f=(lambda i:(A[i].sum()-Bv[i].sum())/n[i].sum()) if kind=='brier' else (lambda i:np.sqrt(A[i].sum()/n[i].sum())-np.sqrt(Bv[i].sum()/n[i].sum()))
    r=np.random.default_rng(seed);d=np.array([f(r.integers(0,k,k)) for _ in range(B)])
    lo,hi=np.percentile(d,[2.5,97.5]); return dict(n_rows=len(P),n_series=k,diff=f(np.arange(k)),ci_low=lo,ci_high=hi,p_one_sided=((d>=0).sum()+1)/(B+1))

def hyps(P,name,h2=True):
    r=[dict(analysis=name,hypothesis='H1 Brier all series',lgb=((P.p_lgb_u-P.short_10)**2).mean(),b1=((P.p_b1-P.short_10)**2).mean(),**boot(P,'p_lgb_u','p_b1','short_10','brier'))]
    if h2:
        M=P[P.major.astype(bool)]
        r.append(dict(analysis=name,hypothesis='H2 RMSE major producers',lgb=np.sqrt(((M.anom_lgb_u-M.anom)**2).mean()),b1=np.sqrt(((M.anom_b1-M.anom)**2).mean()),**boot(M,'anom_lgb_u','anom_b1','anom','rmse')))
    o=sorted(range(len(r)),key=lambda i:r[i]['p_one_sided']); ok=True
    for j,i in enumerate(o):
        ok=ok and r[i]['p_one_sided']<0.05/(len(r)-j); r[i]['supported_after_Holm']=ok
    return r
