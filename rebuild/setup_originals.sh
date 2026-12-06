#!/bin/bash
# Run from the repository root after placing the original folders in original/ (see original/README.md).
# Makes rebuild/ able to import the original model code and see the processed data.
# usage: bash rebuild/setup_originals.sh [ORIG]
set -e
O="${1:-original}"
[ -f "$O/code/aw_models.py" ] || { echo "cannot find $O/code/aw_models.py"; exit 1; }
cp "$O/code/aw_models.py" "$O/code/aw_utils.py" rebuild/
ln -sfn "$(cd "$O/data_processed" && pwd)" rebuild/data
echo "ready: rebuild/aw_models.py, rebuild/aw_utils.py, rebuild/data"
