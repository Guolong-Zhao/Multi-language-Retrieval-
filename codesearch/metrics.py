"""Ranking metrics. All functions work on one query; aggregate with np.mean."""
from __future__ import annotations

import numpy as np


def first_rank(ranked: list[str], relevant: set[str]) -> int | None:
    """1-based rank of the first relevant item, or None."""
    for i, d in enumerate(ranked, 1):
        if d in relevant:
            return i
    return None


def hit_at_k(ranked, relevant, k):
    r = first_rank(ranked[:k], relevant)
    return float(r is not None)


def reciprocal_rank(ranked, relevant):
    r = first_rank(ranked, relevant)
    return 0.0 if r is None else 1.0 / r


def recall_at_k(ranked, relevant, k):
    if not relevant:
        return 0.0
    return len(set(ranked[:k]) & relevant) / len(relevant)


def per_query_metrics(ranked: list[str], relevant: set[str]) -> dict:
    return {
        "hit@1": hit_at_k(ranked, relevant, 1),
        "hit@5": hit_at_k(ranked, relevant, 5),
        "hit@10": hit_at_k(ranked, relevant, 10),
        "mrr": reciprocal_rank(ranked, relevant),
        "recall@5": recall_at_k(ranked, relevant, 5),
        "first_rank": first_rank(ranked, relevant),
    }


METRIC_NAMES = ("hit@1", "hit@5", "hit@10", "mrr", "recall@5")


def aggregate(rows: list[dict]) -> dict:
    return {m: float(np.mean([r[m] for r in rows])) if rows else float("nan")
            for m in METRIC_NAMES} | {"n": len(rows)}
