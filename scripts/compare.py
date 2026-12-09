"""Pairwise significance tests between systems evaluated on the same split.

    python scripts/compare.py results/tfidf_test results/unixcoder-zs_test results/unixcoder-ft_test

Prints a results table (mean + 95% bootstrap CI) and, for every pair, the
paired permutation p-value on MRR and the exact McNemar p-value on Hit@5.
Also writes results/summary_<split>.csv and results/significance_<split>.csv.
"""
import argparse, itertools, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codesearch.stats import bootstrap_ci, mcnemar_exact, permutation_test  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("runs", nargs="+")
ap.add_argument("--metrics", nargs="+", default=["hit@1", "hit@5", "mrr", "recall@5"])
ap.add_argument("--out", default="results")
a = ap.parse_args()

runs = {}
for r in a.runs:
    rows = [json.loads(l) for l in open(Path(r) / "per_query.jsonl")]
    runs[Path(r).name] = pd.DataFrame(rows).set_index("query_id")
names = list(runs)
common = sorted(set.intersection(*(set(df.index) for df in runs.values())))
print(f"{len(common)} common queries\n")

table = []
for n in names:
    row = {"system": n}
    for m in a.metrics:
        mean, lo, hi = bootstrap_ci(runs[n].loc[common, m].to_numpy())
        row[m] = f"{mean:.3f} [{lo:.3f}, {hi:.3f}]"
    table.append(row)
tab = pd.DataFrame(table)
print(tab.to_string(index=False))

sig = []
for x, y in itertools.combinations(names, 2):
    A, B = runs[x].loc[common], runs[y].loc[common]
    d_mrr, lo, hi = bootstrap_ci(A["mrr"].to_numpy() - B["mrr"].to_numpy())
    sig.append({"A": x, "B": y,
                "dMRR(A-B)": f"{d_mrr:+.3f} [{lo:+.3f}, {hi:+.3f}]",
                "p_perm_MRR": permutation_test(A["mrr"], B["mrr"]),
                "dHit@5": f"{(A['hit@5'] - B['hit@5']).mean():+.3f}",
                "p_mcnemar_Hit@5": mcnemar_exact(A["hit@5"], B["hit@5"])})
sig = pd.DataFrame(sig)
print("\n" + sig.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
print("\n(Holm-correct p-values if you make many comparisons; p<0.05 = significant.)")

split = names[0].rsplit("_", 1)[-1]
Path(a.out).mkdir(exist_ok=True)
tab.to_csv(Path(a.out) / f"summary_{split}.csv", index=False)
sig.to_csv(Path(a.out) / f"significance_{split}.csv", index=False)
