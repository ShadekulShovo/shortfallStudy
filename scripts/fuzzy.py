"""Rebuild of the fuzzy decision layer from logs/fuzzy_design.json, validation and test."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
from scipy.stats import kendalltau
ORIG = Path(sys.argv[1]); OUT = Path('results'); P = ORIG / 'data_processed'
des = json.load(open(ORIG / 'logs/fuzzy_design.json')); rules = des['rules']
W = json.load(open(ORIG / 'logs/window_design.json'))['exposure_weights']
g = pd.read_parquet(P / 'gaez_v5_country.parquet'); g = g[(g.mapset == 'RES05-YLX') & (g.period == 'HP8100') & (g.value > 0)]
T = pd.read_parquet(P / 'targets_folds.parquet')
wh = pd.read_parquet(P / 'window_hazards_country_crop_shift_year.parquet'); wh = wh[wh['shift'] == 0]

def left(v, a, b): return np.clip((b - v) / (b - a), 0, 1)
def right(v, a, b): return np.clip((v - a) / (b - a), 0, 1)

def table(split):
    preds = pd.read_parquet(P / ('preds_val_planting.parquet' if split == 'val' else 'preds_test_all.parquet'))
    d = preds[['crop', 'm49', 'origin', 'year', 'yield_tha', 'short_10', 'p_plant_lgb']].copy()
    br = T[(T.split == split) & (T.role == 'train') & T.anom.notna()].groupby(['crop', 'origin']).short_10.mean().rename('base_rate').reset_index()
    d = d.merge(br, on=['crop', 'origin'])
    q = g[['crop', 'm49', 'value']].merge(d[['crop', 'm49']].drop_duplicates(), on=['crop', 'm49'])
    q['potential'] = q.groupby('crop').value.rank(pct=True)
    d = d.merge(q[['crop', 'm49', 'potential']], on=['crop', 'm49'])
    ex = []
    for crop, wt in W.items():
        s = wh[wh.crop == crop].copy(); s['E'] = sum(s[k] * v for k, v in wt.items())
        for o in sorted(d.origin.unique()):
            r = s[s.year < o].groupby('m49').E.mean().rename('exposure').reset_index(); r['crop'] = crop; r['origin'] = o; ex.append(r)
    d = d.merge(pd.concat(ex), on=['crop', 'm49', 'origin'], how='left')
    d['exposure'] = d.exposure.round(12)  # equal exposures must tie, not be split by floating point noise
    d['exp_pct'] = d.groupby(['crop', 'origin']).exposure.rank(pct=True)
    d['exp_high'] = right(d.exp_pct.fillna(0), 0.5, 1.0)
    d['y_pct'] = d.groupby(['crop', 'origin']).yield_tha.rank(pct=True)
    r = (d.p_plant_lgb / d.base_rate).values; p = d.potential.values
    PS = {'low': left(p, 0, 0.5), 'med': np.clip(1 - np.abs(p - 0.5) / 0.5, 0, 1), 'high': right(p, 0.5, 1)}
    RS = {'low': left(r, 0.75, 1.0), 'normal': np.where(r <= 1, right(r, 0.75, 1.0), left(r, 1.0, 1.5)), 'high': right(r, 1.0, 1.5)}
    num = sum(PS[k.split('|')[0]] * RS[k.split('|')[1]] * v for k, v in rules.items())
    den = sum(PS[k.split('|')[0]] * RS[k.split('|')[1]] for k in rules)
    d['s_fuzzy'] = num / den - 0.10 * d.exp_high
    d['s_wsum'] = 0.5 * d.potential + 0.5 * (1 - np.clip((r - 0.75) / 0.75, 0, 1)) - 0.10 * d.exp_high
    d['s_potential'] = d.potential; d['s_risk'] = -r
    return d

SC = ['s_fuzzy', 's_wsum', 's_potential', 's_risk']
def country_year(d):
    rows = []
    for (m, y), x in d.groupby(['m49', 'origin']):
        if len(x) < 2:
            continue
        row = dict(m49=m, year=y, n_crops=len(x), short_random=x.short_10.mean())
        for s in SC:
            row['tau_' + s] = kendalltau(x[s], x.y_pct)[0]
            row['top_' + s] = float(x.loc[x[s].idxmax(), 'short_10'])
        rows.append(row)
    return pd.DataFrame(rows)

def boot(v, B=2000, seed=42):
    rng = np.random.default_rng(seed)
    return np.percentile([v[rng.integers(0, len(v), len(v))].mean() for _ in range(B)], [2.5, 97.5])

summary, checks = [], []
for split, ref in (('val', 'step9_decision_layer_val.csv'), ('test', 'test_decision_layer.csv')):
    d = table(split); cy = country_year(d); cy.to_csv(OUT / f'fuzzy_country_year_{split}.csv', index=False)
    s = pd.read_csv(ORIG / 'outputs/tables' / ref).rename(columns=lambda c: c.replace('short_top_', 'top_'))
    M = s.merge(cy, on=['m49', 'year'], suffixes=('_saved', ''))
    gaps = {c: float((M[c] - M[c + '_saved']).abs().max()) for c in s.columns if c + '_saved' in M}
    bad = int(sum(((M[c] - M[c + '_saved']).abs() > 1e-6) for c in gaps).gt(0).sum())
    checks.append(dict(split=split, saved_rows=len(s), rebuilt_rows=len(cy), matched=len(M), rows_differing=bad, max_gap=max(gaps.values())))
    cm = cy.groupby('m49')[['short_random'] + [f'{k}_{s}' for k in ('tau', 'top') for s in SC]].mean()
    for s in SC:
        summary.append(dict(split=split, measure='top1 shortfall rate', score=s[2:], countries=len(cm), value=cm['top_' + s].mean()))
        summary.append(dict(split=split, measure='mean Kendall tau', score=s[2:], countries=len(cm), value=cm['tau_' + s].mean()))
    summary.append(dict(split=split, measure='top1 shortfall rate', score='random crop', countries=len(cm), value=cm.short_random.mean()))
    for other in ('potential', 'wsum', 'risk'):
        for k, name in (('top', 'top1 shortfall rate'), ('tau', 'mean Kendall tau')):
            diff = (cm[f'{k}_s_fuzzy'] - cm[f'{k}_s_{other}']).dropna().values
            lo, hi = boot(diff)
            summary.append(dict(split=split, measure=name, score=f'fuzzy minus {other}', countries=len(diff), value=diff.mean(), ci_low=lo, ci_high=hi))
C = pd.DataFrame(checks); C.to_csv(OUT / 'fuzzy_check.csv', index=False); print(C.to_string(index=False))
S = pd.DataFrame(summary); S.to_csv(OUT / 'fuzzy_summary.csv', index=False); print(S.round(4).to_string(index=False))
