#!/usr/bin/env bash
# Full experiment grid. Run from repo root on a machine with a GPU (Colab is fine).
# Each block is one row of the results table in the report.
set -euo pipefail
PY=${PY:-python}

$PY scripts/build_dataset.py

# --- Baselines (lexical) -----------------------------------------------------
$PY scripts/evaluate.py --models tfidf tfidf-raw bm25 --split val
$PY scripts/evaluate.py --models tfidf tfidf-raw bm25 --split test

# --- Zero-shot dense (no fine-tuning) ------------------------------------------
for M in microsoft/codebert-base microsoft/unixcoder-base; do
  T=$(basename $M | cut -d- -f1)-zs
  $PY scripts/evaluate.py --models dense --model-name $M --tag $T --split val
  $PY scripts/evaluate.py --models dense --model-name $M --tag $T --split test
done

# --- Fine-tuned (proposed) + ablations; choose using VAL, report on TEST ---------
$PY scripts/train.py --model-name microsoft/codebert-base  --out-dir checkpoints/codebert-ft
$PY scripts/train.py --model-name microsoft/unixcoder-base --out-dir checkpoints/unixcoder-ft
$PY scripts/train.py --model-name microsoft/unixcoder-base --no-hard-negatives --out-dir checkpoints/unixcoder-ft-nohn
$PY scripts/train.py --model-name microsoft/unixcoder-base --temperature 0.1 --out-dir checkpoints/unixcoder-ft-t0.1
$PY scripts/train.py --model-name microsoft/unixcoder-base --pooling cls --out-dir checkpoints/unixcoder-ft-cls

for C in codebert-ft unixcoder-ft unixcoder-ft-nohn unixcoder-ft-t0.1; do
  $PY scripts/evaluate.py --models dense --model-name checkpoints/$C/best --tag $C --split val
  $PY scripts/evaluate.py --models dense --model-name checkpoints/$C/best --tag $C --split test
done
$PY scripts/evaluate.py --models dense --pooling cls --model-name checkpoints/unixcoder-ft-cls/best --tag unixcoder-ft-cls --split val
$PY scripts/evaluate.py --models dense --pooling cls --model-name checkpoints/unixcoder-ft-cls/best --tag unixcoder-ft-cls --split test

# --- Tables, significance, figures ----------------------------------------------
$PY scripts/compare.py results/{tfidf,bm25,codebert-zs,unixcoder-zs,codebert-ft,unixcoder-ft}_test
$PY scripts/compare.py results/{unixcoder-ft,unixcoder-ft-nohn,unixcoder-ft-t0.1,unixcoder-ft-cls}_val
$PY scripts/plot.py results/{tfidf,unixcoder-zs,unixcoder-ft}_test --curve checkpoints/*/train_log.json
