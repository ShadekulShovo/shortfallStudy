"""Rebuild of the frozen neural network test predictions, one cache file per origin and crop."""
import sys, time, json
from pathlib import Path
import numpy as np, pandas as pd, torch
torch.set_num_threads(1)
CODE = Path(sys.argv[1]); PROC = Path(sys.argv[2]); OUT = Path(sys.argv[3])
origins = [int(a) for a in sys.argv[4:]]
sys.path.insert(0, str(CODE))
from aw_models import load_data, build, compact_idx
from aw_nn import make_kan, make_mlp, train_predict
SEEDS = (0, 1, 2)
# name: (inputs, kind, task) -> settings taken from logs/frozen_test_config.json
CFG = {
    'anom_mlp':  ('full', 'reg', lambda d: make_mlp(d, [32], 0.1), 1e-4, 0.0),
    'p_mlp':     ('full', 'cls', lambda d: make_mlp(d, [32], 0.1), 1e-3, 0.0),
    'anom_kan':  ('full', 'reg', lambda d: make_kan(d, 8, 5), 1e-5, 1e-4),
    'p_kan':     ('full', 'cls', lambda d: make_kan(d, 8, 5), 1e-5, 1e-3),
    'anom_mlpc': ('comp', 'reg', lambda d: make_mlp(d, [32], 0.1), 1e-4, 0.0),
    'p_mlpc':    ('comp', 'cls', lambda d: make_mlp(d, [64, 32], 0.3), 1e-3, 0.0),
    'anom_kanc': ('comp', 'reg', lambda d: make_kan(d, 16, 3), 1e-5, 1e-3),
    'p_kanc':    ('comp', 'cls', lambda d: make_kan(d, 4, 5), 1e-5, 1e-3),
}
V, F = load_data(PROC, 'test')
for o in origins:
    for crop, gc in V[V['origin'] == o].groupby('crop'):
        path = OUT / f'origin_{o}_{crop}.parquet'
        if path.exists():
            continue
        t0 = time.time()
        d = build(gc, o, crop, F)
        tr, tg = d['tr'], d['tg']
        if tg.empty:
            continue
        idx = compact_idx(F, crop)
        X = {'full': (np.nan_to_num(np.hstack([d['Z_tr'], d['C_tr'], d['L_tr']])),
                      np.nan_to_num(np.hstack([d['Z_tg'], d['C_tg'], d['L_tg']]))),
             'comp': (np.nan_to_num(np.hstack([d['Z_tr'][:, idx], tr[['irr_share']].values, d['L_tr']])),
                      np.nan_to_num(np.hstack([d['Z_tg'][:, idx], tg[['irr_share']].values, d['L_tg']])))}
        # planting time scenarios for compact KAN: weather of every earlier season of the series
        scen, owner = [], []
        m_tr = tr['m49'].values
        for i, m in enumerate(tg['m49'].values):
            s = np.where(m_tr == m)[0]
            n = len(s)
            scen.append(np.hstack([d['Z_tr'][s][:, idx], np.repeat(tg[['irr_share']].values[i:i + 1], n, 0),
                                   np.repeat(d['L_tg'][i:i + 1], n, 0)]))
            owner.append(np.full(n, i))
        scen, owner = np.nan_to_num(np.vstack(scen)), np.concatenate(owner)
        res = tg[['crop', 'm49', 'origin']].copy().reset_index(drop=True)
        yrs = tr['year'].values
        has_pos = d['y_cls'][yrs < np.sort(np.unique(yrs))[-3]].sum() > 0
        ntg = len(tg)
        for name, (inp, task, mk, wd, rg) in CFG.items():
            Xtr, Xtg = X[inp]
            plant = name in ('anom_kanc', 'p_kanc')
            Xev = np.vstack([Xtg, scen]) if plant else Xtg
            y = d['y_reg'] if task == 'reg' else d['y_cls']
            if task == 'cls' and not has_pos:
                pred = np.full(len(Xev), d['y_cls'].mean())
            else:
                dim = Xtr.shape[1]
                pred = np.mean([train_predict(lambda: mk(dim), Xtr, y, yrs, Xev, task, wd, rg, s) for s in SEEDS], axis=0)
            res[name] = pred[:ntg]
            if plant:
                ps = np.bincount(owner, weights=pred[ntg:], minlength=ntg) / np.bincount(owner, minlength=ntg)
                res['anom_plant_kanc' if task == 'reg' else 'p_plant_kanc'] = ps
        res.to_parquet(path, index=False)
        print(f'origin {o} {crop}: {time.time() - t0:.0f} s', flush=True)
