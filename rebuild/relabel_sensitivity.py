"""Final tidy of results/sensitivity_H1_H2.csv after step2 and step5. Run from this folder, safe to run more than once.
The column supported_after_Holm written by core.py is stored as p_below_holm_threshold, because on the H2 rows it is NOT a new verdict.
Adds interval95_excludes_zero and a reading on every H2 row. The frozen H2 verdict stays 'not supported'."""
import pandas as pd
f = 'results/sensitivity_H1_H2.csv'; S = pd.read_csv(f)
if 'supported_after_Holm' in S:
    S['p_below_holm_threshold'] = S['p_below_holm_threshold'].where(S['p_below_holm_threshold'].notna(), S['supported_after_Holm'])
    S = S.drop(columns='supported_after_Holm')
S['interval95_excludes_zero'] = (S.ci_low > 0) | (S.ci_high < 0)
note = 'H2 frozen verdict stays NOT SUPPORTED; this row is a rebuild or reproduction check, not a new verdict'
S['reading'] = pd.Series(note, index=S.index).where(S.hypothesis.str.startswith('H2'))
cols = ['analysis', 'hypothesis', 'lgb', 'b1', 'n_rows', 'n_series', 'diff', 'ci_low', 'ci_high', 'p_one_sided', 'p_below_holm_threshold', 'prevalence', 'interval95_excludes_zero', 'reading']
S[cols].to_csv(f, index=False); print('rows', len(S))
