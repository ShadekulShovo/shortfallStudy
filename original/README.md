# original

Put the original AgroWindow project folders here. They are not part of this repository and git ignores everything in this folder except this file.

Expected layout:

    original/code/              aw_models.py, aw_nn.py, aw_utils.py
    original/logs/              design logs (json)
    original/outputs/tables/    saved result tables (csv)
    original/data_processed/    processed parquet files

The simplest way to place them:

    cp -r /path/to/AgroWindow/{code,logs,outputs,data_processed} original/

or make symbolic links with the same names.

Then check that every file is the one the study used:

    python scripts/verify_originals.py

`data_manifest.csv` in the repository root lists the size and sha256 of each expected file.
