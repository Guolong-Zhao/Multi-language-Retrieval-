"""Interactive demo: type a description, get ranked functions in 3 languages.

    python scripts/search.py --model tfidf
    python scripts/search.py --model dense --model-name checkpoints/unixcoder/best
    python scripts/search.py --model dense -q "remove duplicates but keep order"
"""
import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codesearch.data import Dataset  # noqa: E402
from codesearch.models import build  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="tfidf")
ap.add_argument("--model-name", default="microsoft/unixcoder-base")
ap.add_argument("-q", "--query", default=None)
ap.add_argument("-k", type=int, default=5)
ap.add_argument("--lang", default=None, choices=[None, "python", "java", "javascript"])
a = ap.parse_args()

ds = Dataset()
pool = [f for f in ds.functions if a.lang is None or f.language == a.lang]
r = build(a.model, **({"model_name": a.model_name} if a.model.startswith("dense") else {}))
if a.model.startswith("tfidf"):
    r.fit(ds.functions, ds.queries_in("train"))


def show(q):
    s = r.score([q], pool)[0]
    for rank, i in enumerate(s.argsort()[::-1][: a.k], 1):
        f = pool[i]
        print(f"\n#{rank}  score={s[i]:.3f}  [{f.language}]  {f.doc_id}")
        print("    " + "\n    ".join(f.code.strip().splitlines()[:12]))


if a.query:
    show(a.query)
else:
    while True:
        try:
            q = input("\nquery> ").strip()
        except EOFError:
            break
        if q:
            show(q)
