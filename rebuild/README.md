# Rebuild of the missing test code (5 December 2026)

This is a RECONSTRUCTION written after the test results were known. It is not the original code.
Everything was written into this folder. A check for files modified in the previous 6 hours found none outside it.

## Reproduction against saved test predictions (3198 rows)
* Rows, labels, B0, B1, ridge, logistic: match to rounding error.
* LightGBM shortfall probability (observed weather and planting time): match to rounding error.
* LightGBM yield anomaly: NOT exact (largest gap 0.040, mean 0.0006; maize and wheat only; single thread runs gave the same gap).
  Major producer RMSE 0.15421 rebuilt against 0.15463 saved. The pass rule fixed beforehand required unchanged verdicts, and H2 flips, so this part FAILS.
  The gap sits entirely in 4 of 36 crop by year fits (maize 2021, 2023, 2024; wheat 2021). The other 32 match. Why those 4 differ is not established.
* H2 is fragile: on the SAVED predictions, one sided p ranged 0.044 to 0.055 over 20 bootstrap seeds. The recorded verdict (not supported) should stand.
  The rebuilt 95% interval still includes zero.

## Results (results folder)
* sensitivity_H1_H2.csv: H1 holds in every variation. H2 is mixed when judged by whether the 95% interval excludes zero.
  The column p_below_holm_threshold on H2 rows is NOT a new verdict. The frozen verdict remains not supported.
* rebuilt_main_preds.parquet: predictions from the rebuilt main run.
* See NOTE_addendum.md for choices made after the first note.
* calibration_error_test.csv, interval_scores_test.csv
* component_B_tau.csv: validation values match the logged ones; test main tau 0.287.

## Files and run order
NOTE_choices_fixed_before_running.md, core.py, step1_reproduce.py, attempt2.py, step2_sensitivities.py, step3_metrics.py,
step4_componentB.py, step5_rice.py, check_rice_and_B.py (search used to match component B), relabel_sensitivity.py (final tidy of sensitivity_H1_H2.csv after step5), rice_calendar/rice_windows.py then rice_calendar/rice_aggregate.py.
Run the scripts from this folder. They expect a link called data pointing to the original data_processed folder, and copies of the original aw_models.py and aw_utils.py beside them. From the repository root, `bash rebuild/setup_originals.sh` creates all three (see the main README).
step4_componentB.py takes the original project folder as an optional argument and then also prints the logged component B result. step5_rice.py reads rice_calendar/ri1_features_country_year.parquet.
Versions: Python 3.13, numpy 2.4.6, pandas 3.0.6, scikit-learn 1.9.1, lightgbm 4.7.0 (rice weather step: Python 3.10, pandas 2.3.3).
rice_calendar/blocks is temporary (about 207 MB), is not part of the repository and can be deleted. rice_windows.py and rice_aggregate.py need the raw weather blocks of the original project (environment variables AW_ORIG and AW_NOTEBOOK, see the top of the script) and do not need to be rerun, since the three small ri1_*.parquet outputs are included.

## Still not rebuilt
Neural network and KAN training, hazard analysis, planting window, fuzzy layer, KAN interpretation, interval construction, figures.
