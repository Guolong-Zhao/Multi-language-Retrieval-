#!/usr/bin/env bash
# Run in a private new workspace with source bundle unpacked.
set -euo pipefail
ROOT="$PWD"
trap 'printf "%s\n" "$?" > "$ROOT/v3.exit"' EXIT
[[ -n "${WEAK_DATA:-}" && -n "${V1_CHECKPOINT:-}" ]]
export OMP_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false PYTHONUNBUFFERED=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
# On ICRN, pass HF_HOME pointing at the pinned cache used for V1/V2.
# The CUDA host requires the already-cached official activation kernel.
if [[ -n "${HF_HOME:-}" ]]; then test -d "$HF_HOME" || { echo "HF_HOME directory not found" >&2; exit 3; }; fi
mkdir -p results
python - <<'PY' | tee results/v3_environment.txt
import platform, torch, transformers, numpy, scipy, pandas, sklearn
assert torch.cuda.is_available(), "ICRN session has no CUDA GPU."
print(platform.python_version(),torch.__version__,torch.version.cuda,transformers.__version__)
print(torch.cuda.get_device_name(0), "memory bytes",torch.cuda.get_device_properties(0).total_memory)
print(numpy.__version__,scipy.__version__,pandas.__version__,sklearn.__version__)
PY
python tests/test_metrics.py
test -f "$V1_CHECKPOINT/config.json"
cp -a data/processed data/frozen-v1
mkdir data/processed-v2
cp configs/frozen-v1-splits.json data/processed-v2/splits.json
python -m tarfile -e provenance/cs441_v2_data.tar.gz .
python scripts/build_dataset.py --out data/processed-v2
python provenance/verify_v2.py data/frozen-v1 data/processed-v2
python provenance/merge_v3.py data/processed-v2 "$WEAK_DATA" data/processed-v3 | tee results/v3_data.json
python provenance/prepare_v2.py
python scripts/train.py --model-name "$V1_CHECKPOINT" --batch-size 8 --epochs 3 --patience 2 --lr 5e-6 --seed 441 --out-dir checkpoints/unixcoder-ft-v3 --data data/processed-v3 --validation-data data/frozen-v1 2>&1 | tee results/train_v3_console.log
python scripts/evaluate.py --models dense --model-name checkpoints/unixcoder-ft-v3/best --tag unixcoder-ft-v3 --split val --data data/frozen-v1 --out results
python - <<'PY'
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
p=Path("cs441-v3-weights-and-evidence.zip")
with ZipFile(p.with_suffix(".partial"), "w", ZIP_DEFLATED,compresslevel=1) as z:
    for base in (Path("checkpoints/unixcoder-ft-v3"), Path("results"), Path("data/processed-v3")):
        for file in sorted(base.rglob("*")):
            if file.is_file(): z.write(file,file.as_posix())
with ZipFile(p.with_suffix(".partial")) as z:
    assert z.testzip() is None
    assert any(n.endswith(".safetensors") for n in z.namelist())
p.with_suffix(".partial").rename(p)
print("VERIFIED",p,p.stat().st_size)
PY
