# What happened after the choices note (5 December 2026)

Written after the runs. It lists every place where more than one reading of a rule was tried, and every mismatch.

## Neural networks
All 20 pooled test metrics (MLP, KAN, compact MLP, compact KAN, planting time KAN) were reproduced. Largest metric gap 0.00014. Row level predictions are not identical: for the two MLPs the mean absolute probability gap is about 0.002 to 0.003 and single rows differ by up to 0.10. KAN rows match to about 0.0002 or better on average.

## Hazards
Flags matched in all 16522 rows. All 40 risk ratio point estimates and counts matched. The planting time hazard probabilities matched in all 14784 rows. Bootstrap intervals differ slightly.
One link sits on a boundary: maize drought in validation has a saved lower confidence limit of 0.996 and a rebuilt one of 1.023. Under the saved run it does not enter the planting window weights. Under the rebuilt resample it would. A post hoc run with it added changes the window result from a change in past exposure of minus 0.030 to minus 0.035 (validation) and from minus 0.031 to minus 0.035 (test).
The planting time hazard skill table (results/hazard_prob_skill.csv) is new. Its comparator is one constant per crop, so most of the skill is simply knowing which places are hazard prone.

## Planting window
Two tie rules were tried. Taking the nearest shift among equal candidates left 11 validation and 10 test series different. Taking the first candidate in shift order (the calendar date still wins a tie) matched all 218 rows in both splits. The second rule is used in the script. With the first rule the test change is minus 0.0307 instead of minus 0.0314.

## Fuzzy decision layer
Five validation rows first differed because floating point noise split exposures that are equal. Rounding exposure to 12 decimals before ranking fixed it. After that all 1135 validation and 982 test country years matched.

## Conformal intervals
The logged design does not fix the quantile definition. Six definitions were tried. Linear interpolation at level ceil((n+1)L)/n matched every row of both splits exactly. The strict order statistic gives nearly the same coverage (0.816 and 0.908 on test).

## KAN interpretation
How the original slopes were computed was not logged. 24 variants were tried on maize and the closest one was used for all crops. A further search for an exact match ran out of time and was dropped. All 60 rows have the same sign as the saved file, so the sign agreement figures are identical. Median absolute slope gap is 0.00008 (KAN) and 0.0003 (LightGBM).
The better KAN agreement (0.94 against 0.81) only appears after removing the four water balance inputs (season, early, mid, late). That removal was decided after seeing the results. With all 48 signed inputs it is 0.75 against 0.73. Removing only the season water balance gives 0.75 against 0.75.

## Things this rebuild could not settle
4 of the 36 crop and year LightGBM regression fits differ from the saved run (maize 2021, 2023, 2024 and wheat 2021). Cause unknown. See the earlier rebuild folder, AgroWindow/rebuild_2026_12.
