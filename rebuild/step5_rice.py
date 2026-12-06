from core import *
V,F=load_data(PROC,'test')
n=pd.read_parquet('rice_calendar/ri1_features_country_year.parquet').set_index(['m49','crop','year'])
key=pd.MultiIndex.from_frame(V[['m49','crop','year']]); mask=key.isin(n.index); rice=(V.crop=='rice').values
print('rice rows',rice.sum(),'replaced',mask.sum(),'rice countries main',V[rice].m49.nunique(),'with ri1',V[rice&mask].m49.nunique())
miss=sorted(set(F)-set(n.columns)); print('missing feature cols',miss)
# unreplaced rice rows: any year other than 1981 is dropped. The 18 unreplaced rows are all 1981 training rows (2 countries)
# and are KEPT with the main calendar weather.
V2=V.copy(); V2.loc[mask,F]=n.loc[key[mask],F].values; V2=V2[~(rice&~mask)|V2.year.eq(1981)]
P=run(V2,F); main=pd.read_parquet('results/rebuilt_main_preds.parquet')
r=hyps(P,'rice GGCMI ri1 calendar'); R=pd.DataFrame(r)
S=pd.read_csv('results/sensitivity_H1_H2.csv'); S=pd.concat([S[S.analysis!='rice GGCMI ri1 calendar'],R]); S.to_csv('results/sensitivity_H1_H2.csv',index=False)
print(R[['hypothesis','n_rows','n_series','b1','lgb','diff','ci_low','ci_high','p_one_sided','supported_after_Holm']].round(4).to_string(index=False))
for nm,Q in [('main',main),('ri1',P)]:
    q=Q[Q.crop=='rice']; print(nm,'rice only n',len(q),'Brier lgb',((q.p_lgb_u-q.short_10)**2).mean(),'b1',((q.p_b1-q.short_10)**2).mean())
