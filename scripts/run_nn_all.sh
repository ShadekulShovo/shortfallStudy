#!/bin/bash
# usage: run_nn_all.sh CODE_DIR PROC_DIR OUT_DIR   (two single thread processes)
python -W ignore scripts/nn_test.py "$1" "$2" "$3" 2017 2019 2021 2023 > "$3/log_a.txt" 2>&1 &
python -W ignore scripts/nn_test.py "$1" "$2" "$3" 2018 2020 2022 2024 > "$3/log_b.txt" 2>&1 &
wait
echo done
