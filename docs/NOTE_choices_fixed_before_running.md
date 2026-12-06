# Choices fixed before running (written 5 December 2026, before any neural network or component rebuild)

## Which numbers are the results
The test period (2016 to 2024) was opened once in the original run, with a commitment to change no model or setting afterwards. So the saved test predictions and saved tables stay the primary results. Everything rebuilt in this folder is a reproduction check. Nothing rebuilt here replaces a saved number.

## Compute
The frozen test configuration says CPU, seeds 0, 1, 2. The rebuild runs on CPU with those seeds and torch 2.14.1 (same version as the original). The original machine was an Apple arm64 Mac with Python 3.11; this one is x86 Linux with Python 3.13, so bit identical neural network output is not expected.

## What counts as reproduced
Neural networks (full and compact MLP and KAN, and planting time KAN): compare pooled test Brier score and anomaly RMSE, all series and major producers, with the saved values. Absolute gap up to 0.002 = reproduced. Up to 0.005 = close. Above that = not reproduced. The mean absolute gap per row is reported as well.

Conformal intervals: reproduced if every interval end matches the stored file to within 0.000001.

Hazard flags, planting window choices, fuzzy scores: reproduced if row values match the stored files to within 0.000001. Bootstrap intervals may differ a little because the original resampling code is lost.

KAN interpretation: the way the original slopes were computed was not logged. My version is a reconstruction and will be labelled so.

## Rules
No hyperparameter or design changes. A mismatch is reported as a mismatch. I will not try many readings of a rule to force a match; if I have to try more than one, the note will say how many and why.

## Source of code
code/aw_nn.py and code/aw_models.py from the original project are used unchanged. Hazard, window, fuzzy, interval and interpretation analyses have no original code in the folder, so they are rewritten from the logged design in logs/.
