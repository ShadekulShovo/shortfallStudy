# Reconstruction: weather features for the GGCMI ri1 rice calendar (promised sensitivity).
# Feature engine is executed straight from notebook cell 5.1. Reads originals, writes only here.
# Needs the ORIGINAL project, including raw MERRA-2 weather blocks that are not in this repository.
# Set AW_ORIG to the original AgroWindow folder. Set AW_NOTEBOOK to the original project notebook (.ipynb) that holds the feature code.
# Output (blocks/) is temporary and about 207 MB. The three small ri1_*.parquet files in this folder are what the later steps need.
import json, os, sys, time, numpy as np, pandas as pd
from pathlib import Path
if 'AW_ORIG' not in os.environ or 'AW_NOTEBOOK' not in os.environ: sys.exit('set AW_ORIG and AW_NOTEBOOK first (see comments at the top of this file)')
W = Path(os.environ['AW_ORIG']).resolve(); PROC = W / 'data_processed'; OUT = Path(__file__).resolve().parent / 'blocks'; OUT.mkdir(exist_ok=True)
nb = json.load(open(os.environ['AW_NOTEBOOK']))
src = ''.join(nb['cells'][53]['source'])
code = src[src.index('def load_block'):]
code = code[:code.index('\n# ----------')]
ns = dict(np=np, pd=pd, WX=W / 'data_raw' / 'merra2_blocks', HEAT=[30, 32, 34, 35],
          STAGES={'e': (0.0, 0.4), 'm': (0.4, 0.7), 'l': (0.7, 1.0)}, YEARS=np.arange(1981, 2025))
exec(code, ns)
c = pd.read_parquet(PROC / 'faostat_yield_clean.parquet'); c['m49'] = pd.to_numeric(c['Area Code (M49)'].astype(str).str.replace("'", ''), errors='coerce').astype(int)
s = pd.read_parquet(PROC / 'season_components_v1_ggcmi_rice.parquet'); s = s[s.crop == 'rice'].merge(c[['crop', 'm49']].drop_duplicates())
s['pd'] = np.rint(s.planting_day).astype(int); s['gl'] = np.rint(s.gsl).astype(int)
m = s.merge(pd.read_parquet(PROC / 'remap_cell05_to_merra2.parquet'), on='cell'); m['w'] = m.area_ha * m.frac
old = pd.read_parquet(PROC / 'feature_windows.parquet')
win = m[['mj', 'mi', 'pd', 'gl']].drop_duplicates().reset_index(drop=True)
win = win.merge(old[['mj', 'mi', 'pd', 'gl', 'wid']].rename(columns={'wid': 'old_wid'}), how='left')
win['wid'] = np.arange(len(win)); win['bj'] = win.mj // 15; win['bi'] = win.mi // 15
mp = m.merge(win[['mj', 'mi', 'pd', 'gl', 'wid']]).groupby(['m49', 'crop', 'component', 'system', 'wid'], dropna=False).w.sum().reset_index()
win.to_parquet(OUT.parent / 'ri1_windows.parquet', index=False); mp.to_parquet(OUT.parent / 'ri1_mapping.parquet', index=False)
blocks = list(win.groupby(['bj', 'bi'])); t0 = time.time(); done = 0
for (bj, bi), wb in blocks:
    f = OUT / f'b{bj:02d}_{bi:02d}.parquet'
    if f.exists(): done += 1; continue
    if time.time() - t0 > 150: break
    r = ns['compute_block'](bj, bi, wb)
    if isinstance(r, list):
        r = pd.concat([pd.DataFrame(x) for x in r], ignore_index=True)
    r.to_parquet(f, index=False); done += 1
print('blocks done', done, 'of', len(blocks), 'windows', len(win), 'seconds', round(time.time() - t0))
