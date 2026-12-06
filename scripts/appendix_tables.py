"""Per crop results for all frozen models (listed for reporting before the test set was opened).
usage: python scripts/appendix_tables.py ORIG   (run from the study folder)
Recomputed from the saved test predictions; pooled values are checked against the original saved tables."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.metrics import average_precision_score as ap, roc_auc_score as roc
ORIG = Path(sys.argv[1]); TB = ORIG / 'outputs/tables'
T = pd.read_parquet(ORIG / 'data_processed/preds_test_all.parquet'); T['major'] = T.major.astype(bool)
names = ['b0', 'b1', 'logit_wxlag', 'lgb_u', 'lgb_w', 'mlp', 'kan', 'lgbc', 'mlpc', 'kanc', 'plant_lgb', 'plant_kanc']
rows = []
for scope, base in (('all', T), ('major', T[T.major])):
    for crop in ['pooled', 'maize', 'rice', 'soybean', 'wheat']:
        d = base if crop == 'pooled' else base[base.crop == crop]
        y = d.short_10.astype(float).values; ref = ((d.p_b0.values - y) ** 2).mean()
        for n in names:
            p = d['p_' + n].values; an = d['anom_' + ('ridge_wxlag' if n == 'logit_wxlag' else n)].values
            e = an - d.anom.values; a = d.area_ha.values; b = np.minimum((p * 10).astype(int), 9)
            ece = sum((b == k).sum() * abs(p[b == k].mean() - y[b == k].mean()) for k in range(10) if (b == k).any()) / len(d)
            rows.append(dict(scope=scope, crop=crop, model=n, n=len(d), events=int(y.sum()), Brier=((p - y) ** 2).mean(), BSS=1 - ((p - y) ** 2).mean() / ref,
                             PR_AUC=ap(y, p), ROC_AUC=roc(y, p), RMSE=np.sqrt((e ** 2).mean()), MAE=np.abs(e).mean(),
                             R2=1 - (e ** 2).sum() / ((d.anom.values - d.anom.values.mean()) ** 2).sum(), wMAE=(a * np.abs(e)).sum() / a.sum(), ECE=ece, mean_pred=p.mean(), observed=y.mean()))
R = pd.DataFrame(rows); R.to_csv('results/a_by_crop.csv', index=False)
# checks against the original saved tables
gaps = []
for scope, sh, an in (('all', 'test_short_all', 'test_anom_all'), ('major', 'test_short_major', 'test_anom_major')):
    q = R[(R.scope == scope) & (R.crop == 'pooled')].set_index('model')
    for _, r in pd.read_csv(TB / (sh + '.csv')).iterrows():
        k = r.model[2:]
        for mine, theirs in (('Brier', 'Brier'), ('BSS', 'BSS_vs_ref'), ('PR_AUC', 'PR_AUC'), ('ROC_AUC', 'ROC_AUC')): gaps.append((scope, k, mine, abs(q.loc[k, mine] - r[theirs])))
    for _, r in pd.read_csv(TB / (an + '.csv')).iterrows():
        k = r.model[5:]; k = 'logit_wxlag' if k == 'ridge_wxlag' else k
        for mine, theirs in (('RMSE', 'RMSE'), ('MAE', 'MAE'), ('R2', 'R2'), ('wMAE', 'wMAE_area')): gaps.append((scope, k, mine, abs(q.loc[k, mine] - r[theirs])))
worst = max(gaps, key=lambda g: g[3])
print('values checked against saved tables:', len(gaps), 'largest gap:', worst)
assert worst[3] < 1e-9
