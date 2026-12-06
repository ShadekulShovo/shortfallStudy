"""Rebuild of the planting window analysis from logs/window_design.json and the stored shifted hazard table."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
ORIG = Path(sys.argv[1]); OUT = Path('results'); P = ORIG / 'data_processed'
des = json.load(open(ORIG / 'logs/window_design.json')); W = des['exposure_weights']
w = pd.read_parquet(P / 'window_hazards_country_crop_shift_year.parquet')
h = pd.read_parquet(P / 'hazards_country_crop_year.parquet')
J = w[w['shift'] == 0].merge(h, on=['m49', 'crop', 'year'], suffixes=('', '_h'))
c0 = {c: int((J[c] != J[c + '_h']).sum()) for c in ('heat_flowering', 'drought_season', 'extreme_rain')}
print('shift 0 versus main hazard table, mismatches:', c0, 'of', len(J))
T = pd.read_parquet(P / 'targets_folds.parquet'); T = T[(T.role == 'target') & T.anom.notna()]

def expo(d, weights):
    return sum(d[k] * v for k, v in weights.items())

def run(split, last_choose, ev, weights_by_crop, TIE='first'):
    rows = []
    for crop, weights in weights_by_crop.items():
        series = sorted(T[(T.split == split) & (T.crop == crop)].m49.unique())
        d = w[(w.crop == crop) & w.m49.isin(series)].copy(); d['E'] = expo(d, weights)
        past = d[d.year <= last_choose].groupby(['m49', 'shift']).E.mean().unstack()
        real = d[d.year.between(*ev)].groupby(['m49', 'shift']).E.mean().unstack()
        for m in past.index:
            p = past.loc[m]; lo = p.min()
            ties = [s for s in p.index if p[s] <= lo + 1e-12]
            # the log says ties go to the calendar; it does not cover ties that exclude the calendar.
            # TIE='first' (first in shift order) reproduces the saved files; TIE='near' (closest to calendar) was tried first and did not.
            best = 0 if 0 in ties else (sorted(ties)[0] if TIE == 'first' else sorted(ties, key=lambda s: (abs(s), s))[0])
            rows.append(dict(crop=crop, m49=m, best_shift=int(best), n_tied=len(ties), past_E0=p[0], past_Ebest=p[best],
                             real_E0=real.loc[m, 0], real_Ebest=real.loc[m, best]))
    R = pd.DataFrame(rows)
    R['real_diff'] = R.real_Ebest - R.real_E0; R['pred_diff'] = R.past_Ebest - R.past_E0
    return R

def boot(x, B=2000, seed=42):
    rng = np.random.default_rng(seed)
    m = np.array([x[rng.integers(0, len(x), len(x))].mean() for _ in range(B)])
    return np.percentile(m, [2.5, 97.5])

def summarise(R, label):
    lo, hi = boot(R.real_diff.values)
    mv = R[R.best_shift != 0]
    return dict(analysis=label, series=len(R), moved=len(mv), better=int((R.real_diff < -1e-12).sum()), worse=int((R.real_diff > 1e-12).sum()),
                mean_realised_change=R.real_diff.mean(), ci_low=lo, ci_high=hi, mean_predicted_change=R.pred_diff.mean(),
                mean_calendar_exposure=R.real_E0.mean())

val = run('val', 2005, (2006, 2015), W); test = run('test', 2015, (2016, 2024), W)
for name, R, ref in (('val', val, 'step8_window_validation.csv'), ('test', test, 'test_window.csv')):
    s = pd.read_csv(ORIG / 'outputs/tables' / ref)
    M = s.merge(R, on=['crop', 'm49'], suffixes=('_saved', ''))
    cols = [c for c in ('best_shift', 'past_E0', 'past_Ebest', 'real_E0', 'real_Ebest', 'real_diff', 'pred_diff') if c + '_saved' in M]
    gaps = {c: float((M[c] - M[c + '_saved']).abs().max()) for c in cols}
    print(name, 'saved rows', len(s), 'matched', len(M), 'max gaps', gaps)
    M['bad'] = (M[[c for c in cols]].values - M[[c + '_saved' for c in cols]].values).__abs__().max(1) > 1e-6
    print('  rows differing', int(M.bad.sum()))
    R.to_csv(OUT / f'window_rows_{name}.csv', index=False)
    pd.DataFrame([dict(split=name, saved_rows=len(s), matched=len(M), rows_differing=int(M.bad.sum()), **{f'gap_{k}': v for k, v in gaps.items()})]).to_csv(OUT / f'window_check_{name}.csv', index=False)

S = [summarise(val, 'validation, frozen weights'), summarise(test, 'test, frozen weights')]
for split, R in (('validation', val), ('test', test)):
    for crop in ('maize', 'wheat'):
        S.append(summarise(R[R.crop == crop], f'{split}, {crop} only'))
# sensitivity: the maize drought hazard sits on the significance boundary under resampling (see hazard_rr_check.csv)
rr = pd.read_csv(OUT / 'hazard_risk_ratios.csv')
md = float(rr[(rr.split == 'val') & (rr.crop == 'maize') & (rr.hazard == 'drought_season')].risk_ratio.iloc[0])
W2 = {'maize': dict(W['maize'], drought_season=float(np.log(md))), 'wheat': W['wheat']}
S.append(summarise(run('val', 2005, (2006, 2015), W2), 'validation, maize drought added (post hoc)'))
S.append(summarise(run('test', 2015, (2016, 2024), W2), 'test, maize drought added (post hoc)'))
S.append(summarise(run('val', 2005, (2006, 2015), W, 'near'), 'validation, ties to nearest shift'))
S.append(summarise(run('test', 2015, (2016, 2024), W, 'near'), 'test, ties to nearest shift'))
S = pd.DataFrame(S); S.to_csv(OUT / 'window_summary.csv', index=False); print(S.round(4).to_string(index=False))
