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

## What is in this repository

    README.md, CITATION.cff, requirements.txt, package.json, data_manifest.csv
    scripts/        analysis, figures and manuscript builder (run from the repository root)
    results/        result tables from the rebuild of neural networks and secondary components
    figures/        four manuscript figures (png)
    manuscript/     working draft (.docx), built from the files above
    rebuild/        reconstruction of the baselines, linear models, LightGBM and sensitivity runs
    rebuild/results/ its outputs, including the rebuilt main predictions
    rebuild/rice_calendar/  rice planting calendar sensitivity (scripts and small result files)
    docs/           progress log and the notes on choices fixed before running
    original/       empty on purpose, see below

## What is not in this repository

The original project (code, design logs, saved tables and the processed data, about 61 MB) is not included. It is not redistributed here, and the raw sources have their own terms (FAOSTAT, MERRA-2 reanalysis, GAEZ, SPAM, GGCMI). `data_manifest.csv` lists the size and sha256 of the 65 original files the scripts read.

Also left out: the temporary rice weather blocks (about 207 MB), which can be regenerated from the raw weather files.

## Setup

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt

For the manuscript you also need Node.js, the `docx` package (`npm install`) and pandoc.

Put the original folders in `original/` (see `original/README.md`), then:

    python scripts/verify_originals.py
    bash rebuild/setup_originals.sh

## Rebuild the manuscript from existing result files

Run from the repository root.

    python scripts/manuscript_numbers.py original rebuild
    python scripts/make_figures.py
    python scripts/appendix_tables.py original
    node scripts/make_manuscript.js original rebuild
    python scripts/check_manuscript.py original rebuild

`check_manuscript.py` compares every decimal number in the prose and the appendix with a named cell in a result file.

## Rerun the analyses

Run from the repository root. CPU only.

    bash scripts/run_nn_all.sh original/code original/data_processed results/nn_cache
    python scripts/nn_compare.py original
    python scripts/hazards.py original
    python scripts/window.py original
    python scripts/fuzzy.py original
    python scripts/intervals.py original
    python scripts/kan_interpretation.py original original/data_processed

The baseline, linear, LightGBM and sensitivity rebuild runs from inside `rebuild/` (after `setup_originals.sh`):

    cd rebuild
    python step1_reproduce.py
    python attempt2.py
    python step2_sensitivities.py
    python step3_metrics.py
    python step4_componentB.py ../original
    python step5_rice.py
    python relabel_sensitivity.py

The rice weather step (`rice_calendar/rice_windows.py`, then `rice_aggregate.py`) needs the raw MERRA-2 blocks of the original project and was run once on Python 3.10 with pandas 2.3.3. Its three small outputs are already in `rebuild/rice_calendar/`, so you do not need to rerun it. See `rebuild/README.md`.

## Software versions used

Python 3.13, numpy 2.4.6, pandas 3.0.6, scikit-learn 1.9.1, lightgbm 4.7.0, torch 2.14.1 (CPU), docx 9.8.1.

## Licence and citation

No licence has been chosen yet, so by default all rights are reserved. Choose one before making the repository public (MIT or Apache 2.0 for the code, CC BY 4.0 for the manuscript and figures are common choices). `CITATION.cff` carries the working title and the author list, so update it if either changes.

## Use of AI tools

An AI system (Claude, Anthropic) rebuilt analyses, checked results against saved outputs, searched for references and drafted the manuscript text. The authors are responsible for checking all of it.
