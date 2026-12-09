"""Fine-tune a bi-encoder with contrastive learning.

    python scripts/train.py --model-name microsoft/unixcoder-base --out-dir checkpoints/unixcoder
    python scripts/train.py --model-name microsoft/codebert-base  --out-dir checkpoints/codebert
    python scripts/train.py --no-hard-negatives --out-dir checkpoints/unixcoder-nohn   # ablation
"""
import argparse, sys
from dataclasses import fields
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codesearch.train import TrainConfig, train  # noqa: E402

ap = argparse.ArgumentParser()
for f in fields(TrainConfig):
    flag = "--" + f.name.replace("_", "-")
    if f.type in (bool, "bool"):
        ap.add_argument(flag, dest=f.name, action="store_true", default=f.default)
        ap.add_argument("--no-" + f.name.replace("_", "-"), dest=f.name, action="store_false")
    else:
        typ = {"int": int, "float": float, "str": str}.get(str(f.type), type(f.default))
        ap.add_argument(flag, dest=f.name, type=typ, default=f.default)
ap.add_argument("--data", default="data/processed")
a = vars(ap.parse_args())
data = a.pop("data")
train(TrainConfig(**a), data)
