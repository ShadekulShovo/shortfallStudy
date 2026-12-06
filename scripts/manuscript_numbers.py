"""Every number used in the manuscript that is not copied straight from an original saved table.

usage: python scripts/manuscript_numbers.py ORIG REBUILD
ORIG is the original AgroWindow folder, REBUILD is rebuild_2026_12.
Saved test predictions are the primary results. Checks marked post hoc were chosen after the test results were seen.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score as ap, roc_auc_score as roc
ORIG = Path(sys.argv[1]); RB = Path(sys.argv[2]); OUT = Path('results')
P = ORIG / 'data_processed'; TB = ORIG / 'outputs/tables'
T = pd.read_parquet(P / 'preds_test_all.parquet'); V = pd.read_parquet(P / 'preds_val_planting.parquet')
T['major'] = T.major.astype(bool)
N = []
def add(key, value, source): N.append(dict(key=key, value=value, source=source))

# sample
panel = pd.read_parquet(P / 'model_panel_v1.parquet')
add('panel_rows', len(panel), 'model_panel_v1'); add('panel_series', len(panel[['crop', 'm49']].drop_duplicates()), 'model_panel_v1')
add('panel_countries', panel.m49.nunique(), 'model_panel_v1'); add('panel_year_min', panel.year.min(), 'model_panel_v1'); add('panel_year_max', panel.year.max(), 'model_panel_v1')
S = []
for crop in ['maize', 'rice', 'soybean', 'wheat', 'all']:
    p = panel if crop == 'all' else panel[panel.crop == crop]; t = T if crop == 'all' else T[T.crop == crop]; v = V if crop == 'all' else V[V.crop == crop]
    S.append(dict(crop=crop, series=len(p[['crop', 'm49']].drop_duplicates()), countries=p.m49.nunique(), panel_rows=len(p), val_rows=len(v), val_shortfall=v.short_10.mean(),
                  test_rows=len(t), test_shortfall=t.short_10.mean(), major_series=len(t[t.major][['crop', 'm49']].drop_duplicates()), major_test_rows=int(t.major.sum())))
pd.DataFrame(S).to_csv(OUT / 'm_sample.csv', index=False)
for k in ['T1_official', 'T2_estimated']:
    add('test_rows_' + k, int((T.tier == k).sum()), 'preds_test_all')
add('plant_scen_median', T.n_scen.median(), 'preds_test_all'); add('plant_scen_min', T.n_scen.min(), 'preds_test_all'); add('plant_scen_max', T.n_scen.max(), 'preds_test_all')

# shortfall and anomaly metrics for every frozen model, recomputed from saved predictions
names = ['b0', 'b1', 'logit_wxlag', 'lgb_u', 'lgb_w', 'mlp', 'kan', 'lgbc', 'mlpc', 'kanc', 'plant_lgb', 'plant_kanc']
M = []
for sub, d in (('all', T), ('major', T[T.major])):
    y = d.short_10.astype(float).values
    ref = ((d.p_b0 - y) ** 2).mean()
    for n in names:
        p = d['p_' + n].values
        an = 'anom_' + ('ridge_wxlag' if n == 'logit_wxlag' else n)
        e = d[an] - d.anom
        M.append(dict(subset=sub, model=n, n=len(d), prevalence=y.mean(), Brier=((p - y) ** 2).mean(), BSS=1 - ((p - y) ** 2).mean() / ref, PR_AUC=ap(y, p), ROC_AUC=roc(y, p),
                      RMSE=np.sqrt((e ** 2).mean()), MAE=e.abs().mean(), R2=1 - (e ** 2).sum() / ((d.anom - d.anom.mean()) ** 2).sum()))
M = pd.DataFrame(M); M.to_csv(OUT / 'm_metrics.csv', index=False)
chk = []
for sub, f, g in (('all', 'test_short_all', 'test_anom_all'), ('major', 'test_short_major', 'test_anom_major')):
    for file, col, pre in ((f, 'Brier', 'p_'), (g, 'RMSE', 'anom_')):
        s = pd.read_csv(TB / (file + '.csv'))
        for _, r in s.iterrows():
            n = r.model[len(pre):]; n = 'logit_wxlag' if n == 'ridge_wxlag' else n
            q = M[(M.subset == sub) & (M.model == n)]
            if len(q): chk.append(abs(q[col].iloc[0] - r[col]))
add('saved_table_check_count', len(chk), 'recompute vs saved tables'); add('saved_table_check_maxgap', max(chk), 'recompute vs saved tables')

# paired bootstrap over clusters
def boot(d, a, b, y, kind, cluster='series', B=2000, seed=42):
    c = (d.crop + '_' + d.m49.astype(str)) if cluster == 'series' else d.year.astype(str)
    s = pd.DataFrame({'c': c.values, 'a': ((d[a] - d[y].astype(float)) ** 2).values, 'b': ((d[b] - d[y].astype(float)) ** 2).values}).groupby('c').agg(a=('a', 'sum'), b=('b', 'sum'), n=('a', 'size'))
    A, Bv, n = s.a.values, s.b.values, s.n.values; k = len(s)
    f = (lambda i: (A[i].sum() - Bv[i].sum()) / n[i].sum()) if kind == 'brier' else (lambda i: np.sqrt(A[i].sum() / n[i].sum()) - np.sqrt(Bv[i].sum() / n[i].sum()))
    r = np.random.default_rng(seed); x = np.array([f(r.integers(0, k, k)) for _ in range(B)])
    return dict(rows=len(d), clusters=k, diff=f(np.arange(k)), ci_low=np.percentile(x, 2.5), ci_high=np.percentile(x, 97.5), p_one_sided=((x >= 0).sum() + 1) / (B + 1))

# post hoc: simple combination of the two baselines, fitted on validation years only
lg = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
crops = ['maize', 'rice', 'soybean', 'wheat']
X = lambda d: np.column_stack([lg(d.p_b0), lg(d.p_b1)] + [(d.crop == c).astype(float) for c in crops])
comb = LogisticRegression(C=1e6, max_iter=5000).fit(X(V), V.short_10.astype(int))
T['p_combo'] = comb.predict_proba(X(T))[:, 1]
y = T.short_10.astype(float)
add('combo_Brier', ((T.p_combo - y) ** 2).mean(), 'post hoc'); add('combo_PR_AUC', ap(y, T.p_combo), 'post hoc')

R = []
def row(label, d, a, b, y_, kind, cluster, status):
    R.append(dict(comparison=label, A=a, B=b, metric=kind, cluster=cluster, status=status, **boot(d, a, b, y_, kind, cluster)))
for sub, d in [('all', T)] + [(c, T[T.crop == c]) for c in crops] + [('major', T[T.major])]:
    row(sub, d, 'p_lgb_u', 'p_b1', 'short_10', 'brier', 'series', 'primary H1 (re-bootstrapped)' if sub == 'all' else 'post hoc')
    row(sub, d, 'p_plant_lgb', 'p_b1', 'short_10', 'brier', 'series', 'post hoc rerun')
    row(sub, d, 'p_lgb_u', 'p_plant_lgb', 'short_10', 'brier', 'series', 'post hoc')
    row(sub, d, 'p_lgb_u', 'p_combo', 'short_10', 'brier', 'series', 'post hoc')
    row(sub, d, 'p_plant_lgb', 'p_combo', 'short_10', 'brier', 'series', 'post hoc')
row('all', T, 'p_lgb_u', 'p_b1', 'short_10', 'brier', 'year', 'post hoc')
row('major', T[T.major], 'anom_lgb_u', 'anom_b1', 'anom', 'rmse', 'year', 'post hoc')
row('all', T, 'p_lgb_u', 'p_plant_lgb', 'short_10', 'brier', 'year', 'post hoc')
row('all', T, 'p_plant_lgb', 'p_b1', 'short_10', 'brier', 'year', 'post hoc')
pd.DataFrame(R).to_csv(OUT / 'm_bootstrap.csv', index=False)

# seed sensitivity of the H2 p value on the saved predictions
ps = [boot(T[T.major], 'anom_lgb_u', 'anom_b1', 'anom', 'rmse', seed=s)['p_one_sided'] for s in range(20)]
add('H2_p_seed_min', min(ps), 'saved predictions, 20 seeds'); add('H2_p_seed_max', max(ps), 'saved predictions, 20 seeds')

# by year
Yr = T.assign(b1=(T.p_b1 - y) ** 2, plant=(T.p_plant_lgb - y) ** 2, full=(T.p_lgb_u - y) ** 2, event=y).groupby('year')[['event', 'b1', 'plant', 'full']].mean()
Yr['n'] = T.groupby('year').size(); Yr.reset_index().to_csv(OUT / 'm_by_year.csv', index=False)

# reliability bins for the figure
rel = []
for n in ['b1', 'plant_lgb', 'lgb_u']:
    p = T['p_' + n]; b = np.minimum((p * 10).astype(int), 9)
    for k, g in T.groupby(b):
        rel.append(dict(model=n, bin=k, n=len(g), mean_pred=p[g.index].mean(), observed=g.short_10.mean()))
    add('ECE10_' + n, sum(len(g) * abs(p[g.index].mean() - g.short_10.mean()) for _, g in T.groupby(b)) / len(T), 'equal width, 10 bins')
pd.DataFrame(rel).to_csv(OUT / 'm_reliability.csv', index=False)
pd.DataFrame(N).to_csv(OUT / 'm_misc.csv', index=False)
print(pd.DataFrame(S).to_string(index=False)); print(M.round(4).to_string(index=False)); print(pd.DataFrame(R).round(5).to_string(index=False)); print(pd.DataFrame(N).to_string(index=False)); print(Yr.round(4))
