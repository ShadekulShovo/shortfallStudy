"""Rebuild of the hazard analysis from logs/hazard_definitions.json."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
ORIG = Path(sys.argv[1]); OUT = Path('results')
P = ORIG / 'data_processed'
HAZ = ['heat_flowering', 'drought_season', 'extreme_rain', 'frost_mid_late']
f = pd.read_parquet(P / 'features_country_crop_year.parquet')
h = pd.read_parquet(P / 'hazards_country_crop_year.parquet')
M = h.merge(f, on=['m49', 'crop', 'year'], how='left')
th = M.crop.map({'maize': 30, 'soybean': 30, 'wheat': 34, 'rice': 35})
hd = np.select([th == 30, th == 34, th == 35], [M.m_hd30, M.m_hd34, M.m_hd35])
new = {'heat_flowering': hd >= 3, 'drought_season': M.prcp / M.et0 < 0.5, 'extreme_rain': M.p50_d >= 1,
       'frost_mid_late': (M.m_frost_d + M.l_frost_d) >= 1}
flag = pd.DataFrame([{'hazard': k, 'rows': len(M), 'mismatches': int((np.asarray(v, float) != M[k]).sum())} for k, v in new.items()])
flag.to_csv(OUT / 'hazard_flags_check.csv', index=False); print(flag.to_string(index=False))

T = pd.read_parquet(P / 'targets_folds.parquet')
tg = T[(T.role == 'target') & T.anom.notna()][['crop', 'm49', 'origin', 'split', 'short_10']]
D = tg.merge(h.rename(columns={'year': 'origin'}), on=['crop', 'm49', 'origin'], how='left')
print('targets without hazard row', int(D[HAZ].isna().any(axis=1).sum()), 'of', len(D))

def rr(d, hz):
    a, b = d.short_10[d[hz] == 1], d.short_10[d[hz] == 0]
    return a.mean() / b.mean() if len(a) and len(b) and b.mean() > 0 else np.nan

def boot_rr(d, hz, B=2000, seed=42):
    g = d.assign(a=d[hz] * d.short_10, na=d[hz], b=(1 - d[hz]) * d.short_10, nb=1 - d[hz]).groupby(['crop', 'm49'])[['a', 'na', 'b', 'nb']].sum().values
    rng = np.random.default_rng(seed); n = len(g); out = np.empty(B)
    for i in range(B):
        s = g[rng.integers(0, n, n)].sum(0)
        out[i] = (s[0] / s[1]) / (s[2] / s[3]) if s[1] > 0 and s[3] > 0 and s[2] > 0 else np.nan
    return np.nanpercentile(out, [2.5, 97.5])

rows = []
for split in ('val', 'test'):
    S = D[(D.split == split)].dropna(subset=HAZ)
    for crop in ['maize', 'rice', 'soybean', 'wheat', 'ALL']:
        d = S if crop == 'ALL' else S[S.crop == crop]
        for hz in HAZ:
            n = int(d[hz].sum())
            if n < 10:
                rows.append(dict(split=split, crop=crop, hazard=hz, n_hazard=n)); continue
            lo, hi = boot_rr(d, hz)
            rows.append(dict(split=split, crop=crop, hazard=hz, n_rows=len(d), n_hazard=n, risk_ratio=rr(d, hz), ci_low=lo, ci_high=hi))
R = pd.DataFrame(rows); R.to_csv(OUT / 'hazard_risk_ratios.csv', index=False)
ref_v = pd.read_csv(ORIG / 'outputs/tables/step7_hazard_shortfall_rr_val.csv').assign(split='val')
ref_t = pd.read_csv(ORIG / 'outputs/tables/test_hazard_rr.csv').rename(columns={'ci_low': 'rr_ci_low', 'ci_high': 'rr_ci_high'}).assign(split='test')
C = pd.concat([ref_v, ref_t]).merge(R, on=['split', 'crop', 'hazard'], suffixes=('_saved', ''))
C['rr_gap'] = (C.risk_ratio - C.risk_ratio_saved).abs()
C['lo_gap'] = (C.ci_low - C.rr_ci_low).abs(); C['hi_gap'] = (C.ci_high - C.rr_ci_high).abs()
C['n_gap'] = (C.n_hazard - C.n_hazard_saved).abs()
C.to_csv(OUT / 'hazard_rr_check.csv', index=False)
print('rows compared', len(C), 'max RR gap', C.rr_gap.max(), 'max n gap', C.n_gap.max(), 'median CI gaps', C.lo_gap.median(), C.hi_gap.median())
print(C[['split', 'crop', 'hazard', 'n_hazard_saved', 'n_hazard', 'risk_ratio_saved', 'risk_ratio', 'rr_ci_low', 'ci_low', 'rr_ci_high', 'ci_high']].round(3).to_string(index=False))

# planting time hazard probability: share of earlier seasons of the same series
hl = h.sort_values(['crop', 'm49', 'year'])
rows = []
for hz in HAZ:
    x = hl[['crop', 'm49', 'year', hz]].copy()
    g = x.groupby(['crop', 'm49'])[hz]
    x['n_past'] = g.cumcount(); x['p_hat'] = (g.cumsum() - x[hz]) / x['n_past']
    x['hazard'] = hz; x = x.rename(columns={hz: 'obs', 'year': 'origin'}); rows.append(x)
Q = pd.concat(rows)
Q = D[['crop', 'm49', 'origin', 'split']].merge(Q, on=['crop', 'm49', 'origin'])
# constant comparator: pooled hazard frequency of the same crop in all earlier years
const = {}
for hz in HAZ:
    for crop in h.crop.unique():
        c = h[h.crop == crop]
        for o in range(2006, 2025):
            const[(hz, crop, o)] = c.loc[c.year < o, hz].mean()
Q['p_const'] = [const[(a, b, c)] for a, b, c in zip(Q.hazard, Q.crop, Q.origin)]
ref = pd.read_parquet(P / 'hazard_prob_val.parquet')
J = ref.merge(Q, on=['crop', 'm49', 'origin', 'hazard'], suffixes=('_saved', ''))
chk = {c: float((J[c] - J[c + '_saved']).abs().max()) for c in ('obs', 'p_hat', 'n_past', 'p_const')}
print('probability check rows', len(J), 'of', len(ref), 'max gaps', chk)
pd.DataFrame([dict(column=k, rows=len(J), saved_rows=len(ref), max_gap=v) for k, v in chk.items()]).to_csv(OUT / 'hazard_prob_check.csv', index=False)
S = []
for (split, hz), d in Q.groupby(['split', 'hazard']):
    bs, bc = np.mean((d.p_hat - d.obs) ** 2), np.mean((d.p_const - d.obs) ** 2)
    S.append(dict(split=split, hazard=hz, n=len(d), base_rate=d.obs.mean(), brier_series_history=bs, brier_crop_constant=bc, skill=1 - bs / bc))
S = pd.DataFrame(S); S.to_csv(OUT / 'hazard_prob_skill.csv', index=False); print(S.round(4).to_string(index=False))
