# Aggregates the blocks/ output of rice_windows.py to country by year features (ri1_features_country_year.parquet).
# Set AW_ORIG to the original AgroWindow folder (used only to cross check against the original window features when present).
import os, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; W = Path(os.environ.get('AW_ORIG', H))
win = pd.read_parquet(H / 'ri1_windows.parquet'); link = win[['wid', 'old_wid']].dropna()
mp = pd.read_parquet(H / 'ri1_mapping.parquet').groupby(['wid', 'm49', 'crop'], as_index=False).w.sum()
acc = None; gap = 0.0; rows = 0
for f in sorted((H / 'blocks').glob('b*.parquet')):
    new = pd.read_parquet(f); F = [c for c in new.columns if c not in ('wid', 'year')]
    sf = W / 'data_interim/features/windows' / ('feat_' + f.name)
    if sf.exists():
        old = pd.read_parquet(sf).rename(columns={'wid': 'old_wid'})
        k = new.merge(link, on='wid').merge(old, on=['old_wid', 'year'], suffixes=('', '_o'))
        if len(k):
            rows += len(k)
            d = np.abs(k[F].to_numpy(float) - k[[c + '_o' for c in F]].to_numpy(float)) / (1 + np.abs(k[[c + '_o' for c in F]].to_numpy(float)))
            gap = max(gap, float(np.nanmax(d)))
    x = new.merge(mp, on='wid')
    if not len(x): continue
    v = x[F].to_numpy('float64'); w = x.w.to_numpy('float64')[:, None]; ok = np.isfinite(v)
    a = pd.concat([x[['m49', 'crop', 'year']].reset_index(drop=True), pd.DataFrame(np.where(ok, v, 0) * w, columns=['n_' + c for c in F]),
                   pd.DataFrame(ok * w, columns=['d_' + c for c in F])], axis=1).groupby(['m49', 'crop', 'year']).sum()
    acc = a if acc is None else pd.concat([acc, a]).groupby(level=[0, 1, 2]).sum()
print('engine check rows', rows, 'worst relative gap against stored windows', gap)
out = pd.DataFrame({c: acc['n_' + c] / acc['d_' + c].replace(0, np.nan) for c in F}, index=acc.index).reset_index()
out.to_parquet(H / 'ri1_features_country_year.parquet', index=False); print('rows', len(out), 'countries', out.m49.nunique())
