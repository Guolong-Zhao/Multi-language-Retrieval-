#!/usr/bin/env bash
# Invoke at a fresh V4 Git checkout, after prepare.sh and mine.py.
set -euo pipefail
work=$(cd "${1:?work directory}" && pwd)
v1=$(cd "${2:?V1 checkpoint}" && pwd)
v3=$(cd "${3:?V3 epoch-1 checkpoint}" && pwd)
review="${4:-experiments/v4/review.tsv}"
: "${HF_HOME:?Reuse the V3 Hugging Face kernel cache}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false PYTHONUNBUFFERED=1
results="$work/results"
mkdir "$results"
trap 'printf "%s\n" "$?" > "$work/v4.exit"' EXIT
python - <<'PY' | tee "$results/environment.txt"
import platform, torch, transformers, numpy, scipy, pandas, sklearn
assert torch.cuda.is_available()
print(platform.python_version(), torch.__version__, torch.version.cuda, transformers.__version__)
print(torch.cuda.get_device_name(0), "memory bytes", torch.cuda.get_device_properties(0).total_memory)
print(numpy.__version__, scipy.__version__, pandas.__version__, sklearn.__version__)
PY
python tests/test_metrics.py
sha256sum "$v1/model.safetensors" "$v3/model.safetensors" | sed -E '1s@  .*$@  v1/model.safetensors@;2s@  .*$@  v3/model.safetensors@' > "$results/input_weights.sha256"
python experiments/v4/apply_review.py "$work" "$review"
cp "$work/"{approved_hard_negatives.jsonl,review_counts.json,data_counts.json} "$results/"
# Replaying a frozen control isolates archive/data discrepancies. Not used to pick exclusions.
python scripts/evaluate.py --models dense --model-name "$v3" --tag v3_replay --split val --data "$work/frozen" --out "$results" | tee "$results/v3_replay.log"
python - "$results/v3_replay_val" <<'PY'
import json, sys
from pathlib import Path
a = Path(sys.argv[1])
b = Path("results/unixcoder-ft-v3_val")
m = json.loads((a/"metrics.json").read_text())
assert m["split"] == "val" and m["pool_size"] == 126 and m["mixed"]["n"] == 21
for k in ("hit@1","hit@5","mrr"):
    assert abs(m["mixed"][k]-json.loads((b/"metrics.json").read_text())["mixed"][k]) < 1e-12
key=lambda p: [(r["query_id"],r["first_rank"]) for r in map(json.loads,(p/"per_query.jsonl").read_text().splitlines())]
assert key(a) == key(b)
PY
# Apply exactly the same frozen-validation adaptor that was used for V3.
python provenance/prepare_v2.py
cp "$work/frozen/splits.json" "$results/frozen_splits.json"
python scripts/train.py --model-name "$v1" --batch-size 8 --epochs 3 --patience 2 --lr 5e-6 --seed 441 --out-dir "$work/checkpoints/unixcoder-ft-v4" --data "$work/v4_data" --validation-data "$work/frozen" 2>&1 | tee "$results/train_console.log"
cp "$work/checkpoints/unixcoder-ft-v4/"{train_config.json,train_log.json} "$results/"
# Redact host-dependent path prefixes from publishable config and logs.
sed -i "s|$v1|checkpoints/recommended-v1/best|g; s|$work/checkpoints|checkpoints|g" "$results/train_config.json" "$results/train_console.log"
# Loads the serialized checkpoint and tokenizer in a fresh process, then actually searches.
python scripts/evaluate.py --models dense --model-name "$work/checkpoints/unixcoder-ft-v4/best" --tag v4 --split val --data "$work/frozen" --out "$results" | tee "$results/reload_search.log"
python experiments/v4/compare.py "$results"
python experiments/v4/package.py "$work"
