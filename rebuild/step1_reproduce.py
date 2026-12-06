from core import *
V,F=load_data(PROC,'test'); P=run(V,F,extra=True,plant=True); P.to_parquet('results/rebuilt_main_preds.parquet')
S=pd.read_parquet(PROC/'preds_test_all.parquet')
M=S.merge(P,on=K,suffixes=('_s','_r'),how='outer',indicator=True)
print('rows saved',len(S),'rebuilt',len(P),M._merge.value_counts().to_dict())
for c in ['anom','short_10','major','p_b0','p_b1','anom_b1','anom_ridge_wxlag','p_logit_wxlag','anom_lgb_u','p_lgb_u','n_scen','anom_plant_lgb','p_plant_lgb','anom_plant_lgb_q10','anom_plant_lgb_q90']:
    a=M[c+'_s'].astype(float);b=M[c+'_r'].astype(float)
    print(f'{c:20s} maxdiff {np.abs(a-b).max():.2e} meandiff {np.abs(a-b).mean():.2e} corr {np.corrcoef(a,b)[0,1] if a.std()>0 else 1:.6f}')
S['major']=S.major.astype(bool)
r=pd.DataFrame(hyps(S,'saved')+hyps(P,'rebuilt')); print(r.round(5).to_string(index=False)); r.to_csv('results/reproduction_H1_H2.csv',index=False)
for c,y in [('p_plant_lgb','short_10'),('anom_plant_lgb','anom')]:
    print(c,'saved',((S[c]-S[y])**2).mean(),'rebuilt',((P[c]-P[y])**2).mean())
