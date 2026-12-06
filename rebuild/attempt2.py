from core import *
import core
S=pd.read_parquet('data/preds_test_all.parquet'); V,F=load_data(PROC,'test')
P=pd.read_parquet('results/rebuilt_main_preds.parquet')
M=S.merge(P,on=K,suffixes=('_s','_r')); M['d']=(M.anom_lgb_u_s-M.anom_lgb_u_r).abs()
print(M.groupby(['crop_s' if 'crop_s' in M else 'crop'])['d'].agg(['mean','max',lambda x:(x>1e-9).mean()]))
base=core.lgbm
res=[]
for name,extra in [('single thread deterministic row wise',dict(n_jobs=1,deterministic=True,force_row_wise=True)),('single thread deterministic col wise',dict(n_jobs=1,deterministic=True,force_col_wise=True))]:
    core.lgbm=lambda a,b:{**base(a,b),**extra}
    Q=run(V,F); m=S.merge(Q,on=K,suffixes=('_s','_r'))
    h=hyps(Q,name)[1]
    print(name,'max',np.abs(m.anom_lgb_u_s-m.anom_lgb_u_r).max(),'mean',np.abs(m.anom_lgb_u_s-m.anom_lgb_u_r).mean(),'p max',np.abs(m.p_lgb_u_s-m.p_lgb_u_r).max(),{k:h[k] for k in ['lgb','diff','ci_low','ci_high','p_one_sided','supported_after_Holm']})
# how much the H2 verdict depends on the bootstrap seed
for nm,D in [('saved',S),('rebuilt',P)]:
    D=D[D.major.astype(bool)]
    ps=[boot(D,'anom_lgb_u','anom_b1','anom','rmse',seed=s,B=4000)['p_one_sided'] for s in range(20)]
    print(nm,'H2 p over 20 seeds: min %.4f median %.4f max %.4f share below 0.05: %.2f'%(min(ps),np.median(ps),max(ps),np.mean(np.array(ps)<0.05)))
