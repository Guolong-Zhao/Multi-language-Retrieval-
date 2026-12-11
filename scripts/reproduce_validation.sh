#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
out="${1:-reproduced-validation-$(date +%Y%m%d-%H%M%S)}"
mkdir "$out"
out="$(cd "$out" && pwd)"
python -c 'import torch,transformers; assert torch.cuda.is_available(), "Select a CUDA GPU in ICRN"; print("PyTorch",torch.__version__,"CUDA",torch.version.cuda,"Transformers",transformers.__version__,torch.cuda.get_device_name(0))' | tee "$out/environment.txt"
mkdir "$out/data"
cp configs/frozen-v1-splits.json "$out/data/splits.json"
python scripts/build_dataset.py --out "$out/data" | tee "$out/dataset.txt"
grep -Fx '42 tasks, 126 functions, 126 queries' "$out/dataset.txt"
python tests/test_metrics.py
python scripts/evaluate.py --models tfidf bm25 --split val --data "$out/data" --out "$out/results"
python scripts/evaluate.py --models dense --model-name microsoft/unixcoder-base --tag unixcoder-zs --split val --data "$out/data" --out "$out/results"
python scripts/train.py --model-name microsoft/unixcoder-base --batch-size 8 --epochs 8 --patience 2 --seed 441 --data "$out/data" --out-dir "$out/checkpoints/original" 2>&1 | tee "$out/train.log"
python scripts/evaluate.py --models dense --model-name "$out/checkpoints/original/best" --tag unixcoder-ft --split val --data "$out/data" --out "$out/results"
(cd "$out" && python "$root/scripts/compare.py" results/{tfidf,bm25,unixcoder-zs,unixcoder-ft}_val)
