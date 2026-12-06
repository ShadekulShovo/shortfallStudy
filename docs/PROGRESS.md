# Progress

* 5 Dec 2026: rebuild of baselines, linear models, LightGBM and sensitivities finished (rebuild/).
* 5 Dec 2026: neural networks, hazards, planting window, fuzzy layer, intervals and KAN interpretation rebuilt (scripts/ and results/).
* 5 Dec 2026: reference checks done, four figures made, manuscript draft written (manuscript/).
* 5 Dec 2026: decimal numbers in the manuscript prose checked against result files (scripts/check_manuscript.py). Tables are generated from files by scripts/make_manuscript.js.
* 5 Dec 2026: draft reviewed by a second model. Gaps closed: Appendix A added with the results listed for reporting before the test set was opened (per crop, calibration, intervals, hazards, crop ranking, crop choice rules). 160 recomputed pooled values match the original saved tables. Titles and authors of the cited papers and reports confirmed; dataset identifiers taken from the project data source table.
* 5 Dec 2026: second review fixes: post hoc labels narrowed, two kinds of Kendall tau explained, appendix now included in the number check, all saved secondary comparisons added as Table A16.
* Kaggle and the GPU were not used.
* To confirm before submission: release year of the SPAM 2020 files on the Dataverse page; creators of the two GGCMI datasets; the FAOSTAT, NASA POWER and Natural Earth entries (taken from project records only).
* No saved counterpart exists for the test hazard skill values, the unscaled test intervals or the interval scores.
* Open: author names, affiliations, funding, competing interests, contributions, repositories and AI use wording. Published names such as MERRA-2 and scikit-learn are written without hyphens in the body text and should be restored before submission.
