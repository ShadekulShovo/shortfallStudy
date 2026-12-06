"""Compare rebuilt neural network test predictions with the saved ones, using the rule fixed beforehand."""
import sys, glob
from pathlib import Path
import numpy as np, pandas as pd
ORIG = Path(sys.argv[1]); OUT = Path('results')
S = pd.read_parquet(ORIG / 'data_processed/preds_test_all.parquet')
R = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob('results/nn_cache/origin_*.parquet'))])
assert len(R) == len(S)
M = S.merge(R, on=['crop', 'm49', 'origin'], suffixes=('', '_r'), validate='1:1')
M.drop(columns=[c for c in M if c.startswith(('p_lgb', 'anom_lgb', 'p_b', 'anom_b', 'p_logit', 'anom_ridge'))]).to_parquet(OUT / 'rebuilt_nn_preds.parquet', index=False)
rows = []
for c in ['mlp', 'kan', 'mlpc', 'kanc', 'plant_kanc']:
    for kind, pre, y, metric in (('shortfall', 'p_', 'short_10', 'Brier'), ('anomaly', 'anom_', 'anom', 'RMSE')):
        for group, d in (('all', M), ('major', M[M.major == True])):
            col = pre + c
            f = (lambda v: np.mean((v - d[y]) ** 2)) if metric == 'Brier' else (lambda v: np.sqrt(np.mean((v - d[y]) ** 2)))
            a, b = f(d[col]), f(d[col + '_r']); gap = abs(a - b)
            rows.append(dict(model=c, target=kind, group=group, metric=metric, saved=a, rebuilt=b, gap=gap, mean_row_gap=(d[col] - d[col + '_r']).abs().mean(),
                             max_row_gap=(d[col] - d[col + '_r']).abs().max(), verdict='reproduced' if gap <= 0.002 else ('close' if gap <= 0.005 else 'not reproduced')))
T = pd.DataFrame(rows); T.to_csv(OUT / 'nn_reproduction.csv', index=False); print(T.round(5).to_string(index=False)); print(T.verdict.value_counts().to_dict())
