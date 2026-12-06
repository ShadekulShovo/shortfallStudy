import pandas as pd, numpy as np
S=pd.read_parquet('data/preds_test_all.parquet'); y=S.short_10.values
rows=[]
for c in [x for x in S.columns if x.startswith('p_')]:
    p=S[c].values
    for kind,b in [('equal width',np.minimum((p*10).astype(int),9)),('equal count',pd.qcut(p,10,labels=False,duplicates='drop'))]:
        g=pd.DataFrame({'b':b,'p':p,'y':y}).groupby('b').agg(p=('p','mean'),y=('y','mean'),n=('y','size'))
        rows.append(dict(model=c,bins=kind,ECE=float((g.n*(g.p-g.y).abs()).sum()/g.n.sum()),mean_pred=p.mean(),observed=y.mean()))
E=pd.DataFrame(rows); E.to_csv('results/calibration_error_test.csv',index=False); print(E[E.bins=='equal width'].round(4).to_string(index=False))
I=pd.read_parquet('data/intervals_test_planting.parquet'); rows=[]
for name,g in [('ALL',I),('major',I[I.major.astype(bool)])]+list(I.groupby('crop')):
    for l in (80,90):
        a=1-l/100; lo,hi,t=g[f'lo_{l}'],g[f'hi_{l}'],g.anom
        sc=(hi-lo)+(2/a)*np.maximum(lo-t,0)+(2/a)*np.maximum(t-hi,0)
        rows.append(dict(group=name,level=l,n=len(g),coverage=((t>=lo)&(t<=hi)).mean(),mean_width=(hi-lo).mean(),median_width=(hi-lo).median(),interval_score=sc.mean()))
R=pd.DataFrame(rows); R.to_csv('results/interval_scores_test.csv',index=False); print(R.round(4).to_string(index=False))
