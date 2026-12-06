# Choices fixed before running (written 2026.12.05 01:16 UTC)
This code is a RECONSTRUCTION. Test results were already known, so everything chosen here is post hoc.

Reproduction pass rule for lgb_u: absolute gap in Brier (all series) and RMSE (major producers)
versus saved predictions below 0.001, and H1 and H2 verdicts unchanged.

Sensitivities report lgb_u against B1 only, compared with the rebuilt main run. Model settings stay frozen.
Thresholds 0.05 and 0.15: classifiers and B1 logistic refitted on the new label (H1 metric only).
OLS trend: anom_ols replaces anom in target, lag, winsorising, labels; trend_ols replaces trend_huber in context.
T1 only: two readings reported. (a) main predictions scored on T1 test rows. (b) models refitted using T1 rows only, trends unchanged.
Strict v2.6: keep only country crop series present in the strict panel, refit.
Wheat dominant season: for the 18 flagged countries keep only the season with the largest harvested area.
Rice GGCMI calendar: run only if window features already exist.
Calibration error: 10 equal width bins (main), 10 equal count bins (extra).
Interval score: Gneiting and Raftery interval score for 80 and 90 percent intervals.
Bootstrap: paired, clustered on country crop series, 2000 resamples, seed 42, Holm across H1 and H2.
