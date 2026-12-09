"""Plots for the report.

    python scripts/plot.py results/tfidf_test results/unixcoder-zs_test results/unixcoder-ft_test
    python scripts/plot.py --curve checkpoints/unixcoder/train_log.json

Writes results/fig_*.png.
"""
import argparse, json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

LANGS = ("python", "java", "javascript")
ap = argparse.ArgumentParser()
ap.add_argument("runs", nargs="*")
ap.add_argument("--curve", nargs="*", default=[], help="train_log.json files")
ap.add_argument("--out", default="results")
a = ap.parse_args()
out = Path(a.out)

if a.runs:
    names = [Path(r).name.rsplit("_", 1)[0] for r in a.runs]
    S = [json.loads((Path(r) / "metrics.json").read_text()) for r in a.runs]
    P = [[json.loads(l) for l in open(Path(r) / "per_query.jsonl")] for r in a.runs]

    # 1) Hit@1 / Hit@5 / MRR per system (mixed-language pool)
    mets = ["hit@1", "hit@5", "mrr"]
    x = np.arange(len(mets)); w = 0.8 / len(names)
    fig, ax = plt.subplots(figsize=(7, 4))
    for i, (n, s) in enumerate(zip(names, S)):
        ax.bar(x + i * w, [s["mixed"][m] for m in mets], w, label=n)
    ax.axhline(0.85, ls="--", c="gray", lw=1); ax.text(x[-1] + 0.5, 0.86, "target Hit@5", fontsize=8, ha="right")
    ax.set_xticks(x + w * (len(names) - 1) / 2, ["Hit@1", "Hit@5", "MRR"])
    ax.set_ylim(0, 1); ax.legend(fontsize=8); ax.set_title("Mixed-language retrieval (test)")
    fig.tight_layout(); fig.savefig(out / "fig_overall.png", dpi=200)

    # 2) per-language MRR
    x = np.arange(len(LANGS))
    fig, ax = plt.subplots(figsize=(7, 4))
    for i, (n, s) in enumerate(zip(names, S)):
        ax.bar(x + i * w, [s[l]["mrr"] for l in LANGS], w, label=n)
    ax.set_xticks(x + w * (len(names) - 1) / 2, LANGS)
    ax.set_ylim(0, 1); ax.set_ylabel("MRR"); ax.legend(fontsize=8); ax.set_title("Per-language MRR")
    fig.tight_layout(); fig.savefig(out / "fig_per_language.png", dpi=200)

    # 3) Hit@k curve
    ks = range(1, 21)
    fig, ax = plt.subplots(figsize=(6, 4))
    for n, rows in zip(names, P):
        fr = [r["first_rank"] for r in rows]
        ax.plot(ks, [np.mean([f is not None and f <= k for f in fr]) for k in ks], marker=".", label=n)
    ax.axhline(0.85, ls="--", c="gray", lw=1)
    ax.set_xlabel("k"); ax.set_ylabel("Hit@k"); ax.set_ylim(0, 1); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(out / "fig_hit_at_k.png", dpi=200)

for c in a.curve:
    log = json.loads(Path(c).read_text())
    ep = [r["epoch"] for r in log]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(ep, [r["val_mrr"] for r in log], marker="o", label="val MRR")
    ax.plot(ep, [r["val_hit@5"] for r in log], marker="o", label="val Hit@5")
    ax2 = ax.twinx()
    ax2.plot(ep[1:], [r["loss"] for r in log[1:]], c="gray", ls="--", label="train loss")
    ax.set_xlabel("epoch"); ax.set_ylim(0, 1); ax.legend(loc="lower right", fontsize=8)
    name = Path(c).parent.name
    ax.set_title(f"Training curve: {name}")
    fig.tight_layout(); fig.savefig(out / f"fig_curve_{name}.png", dpi=200)
print("figures written to", out)
