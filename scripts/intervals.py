"""Rebuild of the planting time prediction intervals (rolling split conformal) from logs/frozen_amendment4.json.

The quantile interpolation rule was not logged. Six common definitions were compared against the stored files;
only linear interpolation at level ceil((n+1)L)/n matches every row. The strict order statistic version is also reported.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
ORIG = Path(sys.argv[1]); OUT = Path('results'); P = ORIG / 'data_processed'
cols = ['crop', 'm49', 'origin', 'anom', 'anom_plant_lgb', 'anom_plant_lgb_q10', 'anom_plant_lgb_q90']
c = pd.read_parquet(P / 'preds_cal_planting.parquet'); v = pd.read_parquet(P / 'preds_val_planting.parquet'); t = pd.read_parquet(P / 'preds_test_all.parquet')
A = pd.concat([x[cols] for x in (c, v, t)])
A['res'] = A.anom - A.anom_plant_lgb; A['spread'] = A.anom_plant_lgb_q90 - A.anom_plant_lgb_q10 + 0.02

def run(years, level, kind='nrm', rule='linear'):
    out = []
    for o in years:
        cal = A[A.origin.between(o - 10, o - 1)].dropna(subset=['res'])
        for crop, g in A[A.origin == o].groupby('crop'):
            k = cal[cal.crop == crop]
            if len(k) < 100:
                k = cal
            s = (k.res.abs() / (k.spread if kind == 'nrm' else 1)).values; n = len(s)
            if rule == 'linear':
                q = np.quantile(s, min(np.ceil((n + 1) * level) / n, 1))
            else:
                q = np.sort(s)[min(int(np.ceil((n + 1) * level)), n) - 1]
            r = g[['crop', 'm49', 'origin', 'anom']].copy(); w = q * (g.spread if kind == 'nrm' else 1)
            r['lo'] = g.anom_plant_lgb - w; r['hi'] = g.anom_plant_lgb + w; out.append(r)
    return pd.concat(out)

checks = []
vs = pd.read_parquet(P / 'intervals_val_planting.parquet'); ts = pd.read_parquet(P / 'intervals_test_planting.parquet')
for split, ref, years, variants in (('val', vs, range(2006, 2016), [('nrm', '_nrm'), ('abs', '_abs')]), ('test', ts, range(2016, 2025), [('nrm', '')])):
    for kind, suf in variants:
        for L in (0.8, 0.9):
            M = ref.merge(run(years, L, kind), on=['crop', 'm49', 'origin']); k = int(L * 100)
            gap = np.maximum((M[f'lo{suf}_{k}'] - M.lo).abs(), (M[f'hi{suf}_{k}'] - M.hi).abs())
            checks.append(dict(split=split, kind=kind, level=L, rows=len(M), rows_differing=int((gap > 1e-6).sum()), max_gap=gap.max()))
C = pd.DataFrame(checks); C.to_csv(OUT / 'interval_check.csv', index=False); print(C.to_string(index=False))

major = t[['crop', 'm49', 'origin', 'major']]
rows = []
for split, years in (('val', range(2006, 2016)), ('test', range(2016, 2025))):
    maj = (v if split == 'val' else t)[['crop', 'm49', 'origin', 'major']]
    for rule in ('linear', 'order statistic'):
        for kind in ('nrm', 'abs'):
            for L in (0.8, 0.9):
                r = run(years, L, kind, 'linear' if rule == 'linear' else 'ceil').merge(maj, on=['crop', 'm49', 'origin']).dropna(subset=['anom'])
                a = 1 - L; width = r.hi - r.lo
                score = width + 2 / a * np.maximum(r.lo - r.anom, 0) + 2 / a * np.maximum(r.anom - r.hi, 0)
                cover = (r.anom >= r.lo) & (r.anom <= r.hi)
                for group, mask in [('all', np.ones(len(r), bool)), ('major', r.major.values == True)] + [(cr, r.crop.values == cr) for cr in ('maize', 'rice', 'soybean', 'wheat')]:
                    rows.append(dict(split=split, rule=rule, kind=kind, level=L, group=group, n=int(mask.sum()), coverage=cover[mask].mean(),
                                     median_width=width[mask].median(), mean_width=width[mask].mean(), interval_score=score[mask].mean()))
S = pd.DataFrame(rows); S.to_csv(OUT / 'interval_summary.csv', index=False)
print(S[(S.split == 'test') & S.group.isin(['all', 'major'])].round(4).to_string(index=False))
yr = []
for L in (0.8, 0.9):
    r = run(range(2016, 2025), L); r['cover'] = (r.anom >= r.lo) & (r.anom <= r.hi)
    for o, g in r.groupby('origin'):
        yr.append(dict(level=L, year=o, n=len(g), coverage=g.cover.mean()))
Y = pd.DataFrame(yr); Y.to_csv(OUT / 'interval_coverage_by_year.csv', index=False); print(Y.pivot(index='year', columns='level', values='coverage').round(3).to_string())
