# AgroWindow: national crop yield shortfall and anomaly prediction

Analysis code, result tables, figures and a working manuscript draft for a study of one year ahead prediction of national yield shortfalls and anomalies for maize, rice, soybean and wheat (FAOSTAT 1981 to 2024, 376 series, 146 countries). The test years are 2016 to 2024.

Status: working draft of 5 December 2026. Not submitted, not peer reviewed. Authors, affiliations and contributions are filled in. Funding, competing interests, repository links and the AI use statement in the manuscript are still placeholders.

## What the study found

* H1 is supported. LightGBM with observed season weather has a Brier score of 0.1403 for shortfall, against 0.1613 for persistence.
* H2 is not supported. The yield anomaly RMSE comparison among major producers gives p = 0.0535 against the pre set threshold, and it is fragile (one sided p ranged from 0.044 to 0.055 across bootstrap seeds on the saved predictions).
* The model with observed weather is a hindcast. It uses weather that is not known at planting. A planting time version is reported separately.

Read the manuscript for the full account and its limits.

## Please read before relying on any number

1. The saved test predictions of the original project are the results. Everything in `rebuild/` and `results/` is a reconstruction written after the test results were known, and it serves as a check, not as a replacement.
2. The rebuilt LightGBM yield anomaly does not match the saved predictions exactly (largest gap 0.040, maize and wheat only, 4 of 36 crop by year fits). By the pass rule fixed beforehand this part fails. The reason is not established.
3. The design notes in `docs/` were rewritten when the project was moved to a new computer. They say the decisions came before the test evaluation, but they are not an independent preregistration.
4. The test years were opened once.
5. Several references and data source entries are unverified. `docs/PROGRESS.md` lists them.
6. Kaggle and a GPU were not used. Everything ran on CPU.

