"""Checks every decimal number in the manuscript prose against a named cell in a result file.
usage: python scripts/check_manuscript.py ORIG REBUILD   (run from the study folder)"""
import sys, re, subprocess
import pandas as pd, numpy as np
O = sys.argv[1] + '/outputs/tables/'; RB = sys.argv[2] + '/results/'
doc = 'manuscript/AgroWindow manuscript draft.docx'
txt = subprocess.run(['pandoc', doc, '-t', 'plain', '--wrap=none'], capture_output=True, text=True, check=True).stdout
head, tail = txt.split('\nReferences\n')
body = head + '\n' + tail[tail.index('Appendix A.'):]   # everything except the reference list
M = pd.read_csv('results/m_metrics.csv'); B = pd.read_csv('results/m_bootstrap.csv'); Y = pd.read_csv('results/m_by_year.csv')
misc = pd.read_csv('results/m_misc.csv').set_index('key').value; S = pd.read_csv('results/m_sample.csv').set_index('crop')
sec = pd.read_csv(O + 'test_secondary_bootstrap.csv'); prim = pd.read_csv(O + 'test_primary_hypotheses.csv')
rrt = pd.read_csv(O + 'test_hazard_rr.csv'); rrv = pd.read_csv(O + 'step7_hazard_shortfall_rr_val.csv')
W = pd.read_csv('results/window_summary.csv').set_index('analysis'); I = pd.read_csv('results/interval_summary.csv'); IY = pd.read_csv('results/interval_coverage_by_year.csv')
F = pd.read_csv('results/fuzzy_summary.csv'); GB = pd.read_csv(RB + 'component_B_tau.csv'); K = pd.read_csv('results/kan_agreement.csv')
R = pd.read_csv(RB + 'reproduction_H1_H2.csv'); NNr = pd.read_csv('results/nn_reproduction.csv')
def m(sub, mod, col): return M[(M.subset == sub) & (M.model == mod)][col].iloc[0]
def b(c, a, bb, col, kind='brier', cl='series'): return B[(B.comparison == c) & (B.A == a) & (B.B == bb) & (B.metric == kind) & (B.cluster == cl)][col].iloc[0]
def s(sub, a, bb, met, col): return sec[(sec.subset == sub) & (sec.A == a) & (sec.B == bb) & (sec.metric == met)][col].iloc[0]
def rr(t, crop, hz, col):
    d = rrt if t == 'test' else rrv
    if t == 'val' and col.startswith('ci'): col = 'rr_' + col
    return d[(d.crop == crop) & (d.hazard == hz)][col].iloc[0]
def iv(kind, L, grp, col): return I[(I.split == 'test') & (I.rule == 'linear') & (I.kind == kind) & (I.level == L) & (I.group == grp)][col].iloc[0]
def fz(split, meas, score, col='value'): return F[(F.split == split) & (F.measure == meas) & (F.score == score)][col].iloc[0]
def gb(obs, col='mean_tau'): return GB[(GB.mapset == 'RES05-YLX') & (GB.gaez_period == 'HP8100') & (GB.observed == obs)][col].iloc[0]
h1, h2 = prim.iloc[0], prim.iloc[1]
yr = lambda y, c: Y[Y.year == y][c].iloc[0]
C = []  # (text as printed, value from file)
def c(t, v): C.append((t, float(v)))
c('0.240', S.loc['all', 'test_shortfall']); c('0.1403', m('all', 'lgb_u', 'Brier')); c('0.1613', m('all', 'b1', 'Brier'))
c('0.0210', abs(h1['diff'])); c('0.0159', abs(h1.ci_high)); c('0.0262', abs(h1.ci_low)); assert h1.p_one_sided < 0.001 and 'p < 0.001' in body
c('0.1546', m('major', 'lgb_u', 'RMSE')); c('0.1631', m('major', 'b1', 'RMSE')); c('0.0085', abs(h2['diff'])); c('0.0203', abs(h2.ci_low)); c('0.0015', h2.ci_high); c('0.053', h2.p_one_sided)
c('0.041', R[(R.analysis == 'rebuilt') & R.hypothesis.str.startswith('H2')].p_one_sided.iloc[0]); c('0.043', misc.H2_p_seed_min); c('0.056', misc.H2_p_seed_max)
c('0.0212', abs(b('major', 'anom_lgb_u', 'anom_b1', 'ci_low', 'rmse', 'year'))); c('0.0052', b('major', 'anom_lgb_u', 'anom_b1', 'ci_high', 'rmse', 'year'))
c('0.1491', m('all', 'plant_lgb', 'Brier')); c('0.2169', m('all', 'b1', 'RMSE')); c('0.2190', m('all', 'lgb_u', 'RMSE')); c('0.1682', m('major', 'plant_lgb', 'RMSE'))
c('0.1491', m('major', 'lgb_w', 'RMSE')); c('0.0140', abs(s('MAJOR', 'lgb_w', 'b1', 'RMSE', 'diff'))); c('0.0040', abs(s('MAJOR', 'lgb_w', 'b1', 'RMSE', 'ci_high'))); c('0.0259', abs(s('MAJOR', 'lgb_w', 'b1', 'RMSE', 'ci_low')))
c('0.096', s('ALL', 'lgb_u', 'b1', 'PR_AUC', 'diff')); c('0.060', s('ALL', 'lgb_u', 'b1', 'PR_AUC', 'ci_low')); c('0.133', s('ALL', 'lgb_u', 'b1', 'PR_AUC', 'ci_high'))
c('0.1020', m('major', 'lgb_w', 'Brier')); c('0.1043', m('major', 'lgb_u', 'Brier')); c('0.1565', m('all', 'logit_wxlag', 'Brier'))
c('0.0121', abs(s('ALL', 'plant_lgb', 'b1', 'Brier', 'diff'))); c('0.0080', abs(s('ALL', 'plant_lgb', 'b1', 'Brier', 'ci_high'))); c('0.0163', abs(s('ALL', 'plant_lgb', 'b1', 'Brier', 'ci_low')))
c('0.1536', misc.combo_Brier); c('0.0077', m('all', 'b1', 'Brier') - misc.combo_Brier); c('0.0044', misc.combo_Brier - m('all', 'plant_lgb', 'Brier')); c('0.0088', m('all', 'plant_lgb', 'Brier') - m('all', 'lgb_u', 'Brier'))
share = (m('all', 'plant_lgb', 'Brier') - m('all', 'lgb_u', 'Brier')) / abs(h1['diff']); assert round(share * 100) == 42, share
c('0.1373', yr(2020, 'full')); c('0.1325', yr(2020, 'plant')); assert (Y.full < Y.b1).all()
c('0.020', misc.ECE10_lgb_u); c('0.029', misc.ECE10_plant_lgb); c('0.037', misc.ECE10_b1)
cal = pd.read_csv(RB + 'calibration_error_test.csv'); cal = cal[cal.bins == 'equal width'].set_index('model')
c('0.073', cal.ECE['p_lgb_w']); c('0.228', cal.mean_pred['p_lgb_u']); c('0.217', cal.mean_pred['p_plant_lgb']); c('0.219', cal.mean_pred['p_b1'])
c('81.6', 100 * iv('nrm', .8, 'all', 'coverage')); c('90.9', 100 * iv('nrm', .9, 'all', 'coverage')); c('0.33', iv('nrm', .8, 'all', 'median_width')); c('0.47', iv('nrm', .9, 'all', 'median_width'))
c('78.9', 100 * IY[IY.level == .8].coverage.min()); c('85.6', 100 * IY[IY.level == .8].coverage.max()); c('88.1', 100 * IY[IY.level == .9].coverage.min()); c('93.9', 100 * IY[IY.level == .9].coverage.max())
c('88.1', 100 * iv('nrm', .8, 'major', 'coverage')); c('95.7', 100 * iv('nrm', .9, 'major', 'coverage')); c('0.42', iv('abs', .8, 'all', 'median_width')); c('0.64', iv('abs', .9, 'all', 'median_width'))
for t, mod in (('0.1489', 'lgbc'), ('0.1540', 'mlpc'), ('0.1611', 'kanc'), ('0.1579', 'mlp'), ('0.1715', 'kan')): c(t, m('all', mod, 'Brier'))
for t, a, bb, col in (('0.0208', 'kanc', 'lgb_u', 'diff'), ('0.0152', 'kanc', 'lgb_u', 'ci_low'), ('0.0265', 'kanc', 'lgb_u', 'ci_high'), ('0.0071', 'kanc', 'mlpc', 'diff'), ('0.0037', 'kanc', 'mlpc', 'ci_low'), ('0.0103', 'kanc', 'mlpc', 'ci_high'), ('0.0104', 'kanc', 'kan', 'diff'), ('0.0049', 'kanc', 'kan', 'ci_high'), ('0.0161', 'kanc', 'kan', 'ci_low'), ('0.0010', 'plant_kanc', 'b1', 'diff'), ('0.0027', 'plant_kanc', 'b1', 'ci_low'), ('0.0008', 'plant_kanc', 'b1', 'ci_high')):
    c(t, abs(s('ALL', a, bb, 'Brier', col)))
c('75.0', 100 * K.agreement_saved[0]); c('72.9', 100 * K.agreement_saved[1]); c('93.8', 100 * K.agreement_saved[2]); c('81.3', 100 * K.agreement_saved[3])
for t, sp, cr, hz, col in (('1.74', 'val', 'maize', 'heat_flowering', 'risk_ratio'), ('1.09', 'val', 'maize', 'heat_flowering', 'ci_low'), ('3.73', 'val', 'maize', 'heat_flowering', 'ci_high'), ('1.44', 'val', 'wheat', 'drought_season', 'risk_ratio'), ('1.01', 'val', 'wheat', 'drought_season', 'ci_low'), ('2.00', 'val', 'wheat', 'drought_season', 'ci_high'), ('1.85', 'val', 'wheat', 'extreme_rain', 'risk_ratio'), ('1.06', 'val', 'wheat', 'extreme_rain', 'ci_low'), ('2.48', 'val', 'wheat', 'extreme_rain', 'ci_high'),
                           ('1.68', 'test', 'maize', 'drought_season', 'risk_ratio'), ('1.19', 'test', 'maize', 'drought_season', 'ci_low'), ('2.34', 'test', 'maize', 'drought_season', 'ci_high'), ('1.43', 'test', 'ALL', 'drought_season', 'risk_ratio'), ('1.13', 'test', 'ALL', 'drought_season', 'ci_low'), ('1.80', 'test', 'ALL', 'drought_season', 'ci_high'), ('0.93', 'test', 'maize', 'heat_flowering', 'risk_ratio'), ('1.20', 'test', 'wheat', 'drought_season', 'risk_ratio'), ('1.47', 'test', 'wheat', 'extreme_rain', 'risk_ratio')):
    c(t, rr(sp, cr, hz, col))
for t, a, col in (('0.030', 'validation, frozen weights', 'mean_realised_change'), ('0.020', 'validation, frozen weights', 'ci_high'), ('0.040', 'validation, frozen weights', 'ci_low'), ('0.031', 'test, frozen weights', 'mean_realised_change'), ('0.021', 'test, frozen weights', 'ci_high'), ('0.043', 'test, frozen weights', 'ci_low'), ('0.035', 'test, maize drought added (post hoc)', 'mean_realised_change')): c(t, abs(W.loc[a, col]))
assert (W.loc['test, frozen weights', ['moved', 'better', 'worse']].tolist() == [108, 53, 13])
c('0.191', gb('2006 to 2015')); c('0.287', gb('2016 to 2024'))
c('0.173', fz('test', 'top1 shortfall rate', 'fuzzy')); c('0.240', fz('test', 'top1 shortfall rate', 'potential')); c('0.067', abs(fz('test', 'top1 shortfall rate', 'fuzzy minus potential'))); c('0.032', abs(fz('test', 'top1 shortfall rate', 'fuzzy minus potential', 'ci_high'))); c('0.106', abs(fz('test', 'top1 shortfall rate', 'fuzzy minus potential', 'ci_low'))); c('0.258', fz('test', 'top1 shortfall rate', 'random crop')); c('0.169', fz('test', 'top1 shortfall rate', 'wsum')); c('0.168', fz('test', 'top1 shortfall rate', 'risk'))
c('0.1611', m('all', 'kanc', 'Brier'))
AB = pd.read_csv('results/a_by_crop.csv'); AB = AB[AB.crop == 'pooled'].set_index(['scope', 'model']).wMAE
for t, k in (('0.068', ('all', 'lgb_u')), ('0.065', ('all', 'b1')), ('0.065', ('major', 'lgb_u')), ('0.060', ('major', 'b1'))): c(t, AB[k])
for sub in ('ALL', 'MAJOR'): assert not sec[(sec.subset == sub) & (sec.A == 'lgb_u') & (sec.B == 'b1') & (sec.metric == 'wMAE')].sig_5pct.iloc[0]
for met in ('RMSE', 'MAE', 'wMAE'): assert s('ALL', 'plant_kanc', 'b1', met, 'sig_5pct') and not s('ALL', 'plant_kanc', 'b1', met, 'A_better')
HS = pd.read_csv('results/hazard_prob_skill.csv'); HS = HS[HS.split == 'test'].set_index('hazard').skill
assert HS.idxmin() == 'extreme_rain' and HS.idxmax() == 'frost_mid_late'
c('0.278', HS.min()); c('0.751', HS.max())
for t, sc in (('0.208', 'fuzzy'), ('0.188', 'potential'), ('0.213', 'wsum'), ('0.196', 'risk')): c(t, fz('test', 'mean Kendall tau', sc))
for sc in ('potential', 'wsum', 'risk'):
    lo, hi = fz('test', 'mean Kendall tau', f'fuzzy minus {sc}', 'ci_low'), fz('test', 'mean Kendall tau', f'fuzzy minus {sc}', 'ci_high'); assert lo < 0 < hi
assert round(NNr.gap.abs().max(), 5) <= 0.00014 and len(NNr) == 20, (NNr.gap.abs().max(), len(NNr))
assert round(NNr.max_row_gap[NNr.model == 'mlp'].max(), 2) == 0.10
bad = []
for t, v in C:
    d = len(t.split('.')[1]); scale = 1
    if abs(float(t) - v) > 0.5 * 10 ** -d + 1e-9: bad.append((t, v))
    if t not in body: bad.append((t, 'not found in text'))
print('claims checked', len(C), 'failed', bad)
# every decimal number in running prose must be one of the checked claims or a design constant
prose = [l for l in body.split('\n') if len(l) > 200]
design = {'1.35', '0.10', '0.05', '0.15', '33.7', '0.5', '0.1', '0.03', '0.02', '1.01', '0.00014', '0.8', '0.001', '0.2', '3.3'}
found = set(x for l in prose for x in re.findall(r'(?<![\w.])\d+\.\d+(?![\w])', l))
print('numbers in prose not covered:', sorted(found - {t for t, _ in C} - design))
# dash check on our own prose (published titles, dataset codes and DOIs are listed separately)
print('appendix included in scan:', 'Table A16' in body)
print('long dashes anywhere:', len(re.findall('[–—]', txt)))
print('hyphenated tokens before references:', sorted(set(re.findall(r'\b\w+(?:-\w+)+\b', body))))
