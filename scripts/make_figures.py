"""Figures for the manuscript, drawn from results/m_*.csv. usage: python scripts/make_figures.py"""
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R = 'results/'; F = 'figures/'
BLUE, ORANGE, GREY, INK, MUTED, GRID = '#257de0', '#f47230', '#7a7a7a', '#191919', '#666666', '#e4e4e4'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': '#bbbbbb', 'axes.labelcolor': INK, 'text.color': INK,
                     'xtick.color': MUTED, 'ytick.color': INK, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 220})
def grid(ax, axis='x'):
    ax.grid(True, axis=axis, color=GRID, lw=0.8); ax.set_axisbelow(True)

M = pd.read_csv(R + 'm_metrics.csv')
order = [('b0', 'Climatology (B0)', 'base'), ('b1', 'Persistence (B1)', 'base'),
         ('plant_lgb', 'LightGBM at planting', 'plant'), ('plant_kanc', 'Compact KAN at planting', 'plant'),
         ('lgb_u', 'LightGBM', 'obs'), ('lgb_w', 'LightGBM, area weighted', 'obs'), ('lgbc', 'Compact LightGBM', 'obs'),
         ('mlpc', 'Compact MLP', 'obs'), ('logit_wxlag', 'Logistic regression', 'obs'), ('mlp', 'MLP', 'obs'), ('kanc', 'Compact KAN', 'obs'), ('kan', 'KAN', 'obs')]
sty = {'base': (GREY, 's', 'No weather of the target season (baselines)'), 'plant': (ORANGE, 'D', 'Known at planting'), 'obs': (BLUE, 'o', 'Observed weather of the whole season')}
fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.9), sharey=True)
for ax, sub, title in zip(axes, ['all', 'major'], ['All series (3198 rows)', 'Major producers (698 rows)']):
    d = M[M.subset == sub].set_index('model'); seen = set()
    for i, (m, lab, g) in enumerate(order):
        c, mk, leg = sty[g]
        ax.plot(d.Brier[m], i, mk, color=c, ms=6.5, label=leg if g not in seen else None); seen.add(g)
        ax.annotate(f'{d.Brier[m]:.3f}', (d.Brier[m], i), xytext=(7, 0), textcoords='offset points', va='center', fontsize=7.5, color=MUTED)
    ax.axvline(d.Brier['b1'], color=GREY, lw=0.8, ls=':')
    ax.set_title(title, fontsize=9, loc='left'); ax.set_xlabel('Brier score (lower is better)'); grid(ax)
    lo, hi = d.Brier.loc[[o[0] for o in order]].agg(['min', 'max']); ax.set_xlim(lo - 0.006, hi + 0.016)
axes[0].set_yticks(range(len(order)), [o[1] for o in order]); axes[0].invert_yaxis()
fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncol=3, frameon=False, fontsize=7.5)
fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(F + 'fig1_brier_by_model.png'); plt.close(fig)

B = pd.read_csv(R + 'm_bootstrap.csv'); B = B[B.cluster == 'series']
rows = [('all', 'All series'), ('maize', 'Maize'), ('rice', 'Rice'), ('soybean', 'Soybean'), ('wheat', 'Wheat'), ('major', 'Major producers')]
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9), sharey=True, sharex=True)
for ax, (a, b, title, c, mk) in zip(axes, [('p_plant_lgb', 'p_b1', 'At planting, compared with persistence', ORANGE, 'D'),
                                           ('p_lgb_u', 'p_plant_lgb', 'Observed weather, compared with planting', BLUE, 'o')]):
    for i, (k, lab) in enumerate(rows):
        r = B[(B.comparison == k) & (B.A == a) & (B.B == b)].iloc[0]
        ax.plot([r.ci_low, r.ci_high], [i, i], color=c, lw=2, solid_capstyle='round'); ax.plot(r['diff'], i, mk, color=c, ms=6.5, mec='white', mew=1)
    ax.axvline(0, color=INK, lw=0.9); ax.set_title(title, fontsize=8.8, loc='left'); ax.set_xlabel('Change in Brier score'); grid(ax)
axes[0].set_yticks(range(len(rows)), [r[1] for r in rows]); axes[0].invert_yaxis()
fig.tight_layout(); fig.savefig(F + 'fig2_gain_by_crop.png'); plt.close(fig)

Y = pd.read_csv(R + 'm_by_year.csv')
fig, ax = plt.subplots(figsize=(7.0, 3.0))
for col, lab, c, mk in [('b1', 'Persistence (B1)', GREY, 's'), ('plant', 'LightGBM at planting', ORANGE, 'D'), ('full', 'LightGBM, observed weather', BLUE, 'o')]:
    ax.plot(Y.year, Y[col], color=c, marker=mk, lw=2, ms=5.5, mec='white', mew=0.8, label=lab)
ax.set_xticks(Y.year); ax.set_ylabel('Brier score (lower is better)'); ax.set_ylim(0.12, 0.20); grid(ax, 'y')
ax.legend(frameon=False, fontsize=8, ncol=3, loc='upper left'); fig.tight_layout(); fig.savefig(F + 'fig3_brier_by_year.png'); plt.close(fig)

L = pd.read_csv(R + 'm_reliability.csv')
fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.7), sharex=True, sharey=True)
for ax, (m, lab, c, mk) in zip(axes, [('b1', 'Persistence (B1)', GREY, 's'), ('plant_lgb', 'LightGBM at planting', ORANGE, 'D'), ('lgb_u', 'LightGBM, observed weather', BLUE, 'o')]):
    d = L[(L.model == m) & (L.n >= 20)].sort_values('bin')
    ax.plot([0, 1], [0, 1], color=INK, lw=0.8, ls=':'); ax.plot(d.mean_pred, d.observed, color=c, marker=mk, lw=2, ms=5.5, mec='white', mew=0.8)
    ax.set_title(lab, fontsize=8.8, loc='left'); ax.set_xlabel('Forecast probability'); grid(ax, 'both'); ax.set_aspect('equal'); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
axes[0].set_ylabel('Observed shortfall frequency')
fig.tight_layout(); fig.savefig(F + 'fig4_reliability.png'); plt.close(fig)
print(L[L.n < 20].to_string(index=False))
