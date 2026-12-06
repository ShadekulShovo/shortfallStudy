"""KAN versus LightGBM input responses on the training rows of validation origin 2015.

Design is logged in logs/kan_interpretability_design.json. How the original response slopes were computed was not logged.
This reconstruction uses partial dependence over the 5th to 95th percentile of each input (21 points), a straight line fit,
and slope per standard deviation of that input. It was picked after trying 24 variants on maize against the saved file,
so it is close to the original but not identical. Treat the comparison below as a check of the sign conclusions only.
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd, torch, lightgbm as lgb
torch.set_num_threads(2)
ORIG = Path(sys.argv[1]); PROC = Path(sys.argv[2]); OUT = Path('results')
sys.path.insert(0, str(ORIG / 'code'))
from aw_models import load_data, build, compact_idx, COMPACT_WX, PRIMARY
from aw_nn import make_kan, train_predict
des = json.load(open(ORIG / 'logs/kan_interpretability_design.json')); sign = des['expected_signs']
V, F = load_data(PROC, 'val')
rows = []
for crop in ['maize', 'rice', 'soybean', 'wheat']:
    d = build(V[(V.origin == 2015) & (V.crop == crop)], 2015, crop, F); tr = d['tr']
    X = np.nan_to_num(np.hstack([d['Z_tr'][:, compact_idx(F, crop)], tr[['irr_share']].values, d['L_tr']]))
    names = [n.rstrip('0123456789') if n.startswith(('m_edd', 'l_edd')) else n for n in COMPACT_WX(PRIMARY[crop])] + ['irr_share', 'lag', 'lag_missing']
    ms = [train_predict(lambda: make_kan(X.shape[1], 16, 3), X, d['y_reg'], tr.year.values, X[:2], 'reg', 1e-5, 1e-3, s, return_model=True)[1:] for s in (0, 1, 2)]
    def kan(Z):
        with torch.no_grad():
            return np.mean([m(torch.tensor(sc.transform(Z), dtype=torch.float32)).squeeze(-1).numpy() for m, sc in ms], axis=0)
    g = lgb.LGBMRegressor(num_leaves=7, min_child_samples=20, learning_rate=0.03, n_estimators=400, subsample=0.8, subsample_freq=1,
                          colsample_bytree=0.7, reg_lambda=1.0, random_state=42, verbose=-1, n_jobs=1).fit(X, d['y_reg'])
    for j, n in enumerate(names):
        lo, hi = np.percentile(X[:, j], [5, 95])
        if hi <= lo:
            continue
        grid = np.linspace(lo, hi, 21)
        Z = np.repeat(X[None], 21, 0).copy(); Z[:, :, j] = grid[:, None]; Z = Z.reshape(-1, X.shape[1])
        row = dict(crop=crop, input=n, expected=sign[n])
        for mn, fun in (('kan', kan), ('lgb', g.predict)):
            c = fun(Z).reshape(21, -1).mean(1); p = np.polyfit(grid, c, 1)
            row[mn + '_slope_per_sd'] = p[0] * X[:, j].std(); row[mn + '_range'] = c.max() - c.min()
            row[mn + '_linear_R2'] = 1 - np.var(c - np.polyval(p, grid)) / np.var(c) if np.var(c) > 0 else np.nan
        rows.append(row)
    print(crop, 'done', flush=True)
R = pd.DataFrame(rows)
for m in ('kan', 'lgb'):
    R[m + '_agrees'] = np.where(R.expected != 0, (np.sign(R[m + '_slope_per_sd']) == R.expected).astype(float), np.nan)
R.to_csv(OUT / 'kan_interpretation.csv', index=False)
S = pd.read_csv(ORIG / 'outputs/tables/step10_kan_interpretability.csv')
M = S.merge(R, on=['crop', 'input'], suffixes=('_saved', ''))
rows = []
for label, d in (('all signed inputs (set in advance)', M[M.expected != 0]), ('without the four water balance inputs by stage and season (post hoc)', M[(M.expected != 0) & ~M.input.str.endswith('cwb')]),
                 ('without season water balance only (post hoc)', M[(M.expected != 0) & (M.input != 'cwb')])):
    for m in ('kan', 'lgb'):
        rows.append(dict(set=label, model=m, n=len(d), agreement_saved=d[m + '_agrees_saved'].mean(), agreement_rebuilt=d[m + '_agrees'].mean(),
                         sign_flips_vs_saved=int((np.sign(d[m + '_slope_per_sd']) != np.sign(d[m + '_slope_per_sd_saved'])).sum())))
A = pd.DataFrame(rows); A.to_csv(OUT / 'kan_agreement.csv', index=False)
print(A.to_string(index=False))
print('rows saved', len(S), 'matched', len(M), 'median abs slope gap kan', (M.kan_slope_per_sd - M.kan_slope_per_sd_saved).abs().median(), 'lgb', (M.lgb_slope_per_sd - M.lgb_slope_per_sd_saved).abs().median())
