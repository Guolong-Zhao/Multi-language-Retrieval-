#!/usr/bin/env bash
set -euo pipefail
# Run at repository root. This intentionally refuses to overwrite work.
work="${1:?Provide a new V4 work directory}"
mkdir "$work"
mkdir "$work/frozen" "$work/pilot" "$work/weak" "$work/raw"
work=$(cd "$work" && pwd)
cp configs/frozen-v1-splits.json "$work/frozen/splits.json"
cp configs/frozen-v1-splits.json "$work/pilot/splits.json"
# Preserve the raw directory structure used in the V3 recipe.
mkdir -p "$work/raw/root"
mkdir "$work/raw/root/data"
cp -r data/raw "$work/raw/root/data/"
tar -xzf provenance/cs441_v2_data.tar.gz -C "$work/raw/root"
python scripts/build_dataset.py --raw data/raw --out "$work/frozen"
python scripts/build_dataset.py --raw "$work/raw/root/data/raw" --out "$work/pilot"
python provenance/verify_v2.py "$work/frozen" "$work/pilot"
tar -xzf data/weak_train_release.tar.gz -C "$work/weak"
python provenance/merge_v3.py "$work/pilot" "$work/weak" "$work/v3_data" | tee "$work/data_counts.json"
