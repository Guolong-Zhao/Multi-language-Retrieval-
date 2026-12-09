"""Evaluate one or more retrievers and save per-query results.

    python scripts/evaluate.py --models tfidf tfidf-raw bm25
    python scripts/evaluate.py --models dense --model-name microsoft/codebert-base --tag codebert-zs
    python scripts/evaluate.py --models dense --model-name checkpoints/unixcoder/best --tag unixcoder-ft
"""
import argparse, sys, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codesearch.data import Dataset  # noqa: E402
from codesearch.evaluate import evaluate, format_summary, save  # noqa: E402
from codesearch.models import build  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--models", nargs="+", default=["tfidf"])
ap.add_argument("--split", default="test", choices=["train", "val", "test"])
ap.add_argument("--pool", default="all", choices=["all", "split"])
ap.add_argument("--model-name", default="microsoft/unixcoder-base", help="HF id or checkpoint dir (dense)")
ap.add_argument("--pooling", default="mean", choices=["mean", "cls"])
ap.add_argument("--tag", default=None, help="name for results/<tag>/ (default: model name)")
ap.add_argument("--data", default="data/processed")
ap.add_argument("--out", default="results")
a = ap.parse_args()

ds = Dataset(a.data)
for name in a.models:
    kw = {"model_name": a.model_name, "pooling": a.pooling} if name.startswith("dense") else {}
    r = build(name, **kw)
    if name.startswith("tfidf"):  # fit IDF on the corpus + training queries only
        r.fit(ds.functions, ds.queries_in("train"))
    res = evaluate(r, ds, a.split, a.pool)
    tag = a.tag if (a.tag and len(a.models) == 1) else name
    save(res, Path(a.out) / f"{tag}_{a.split}")
    print(format_summary(tag, res["summary"]))
